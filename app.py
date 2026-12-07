"""Streamlit article on Pokémon weight and base Speed across direct evolutions."""

from html import escape
from inspect import getsource
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from maidr.widget.streamlit import render_maidr
from matplotlib.figure import Figure
from matplotlib.ticker import MultipleLocator

from evolution_visuals import TYPE_COLORS, family_tree, stat_profile


AUTHORS = ("Haibo Jin", "Weijun Zhang", "Falcon")
PROJECT_TEAM = "Haibo Jin, Weijun Zhang, and Falcon"
APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "data" / "pokemon_tidy.csv"
EVOLUTION_FILE = APP_DIR / "data" / "evolution_pairs.csv"
LICENSE_FILE = APP_DIR / "data" / "LICENSE-PokeAPI.md"
SNAPSHOT = "https://github.com/PokeAPI/pokeapi/tree/de6760be38b60a3024f1d9054330ff265f0dc619/data/v2/csv"
ARTWORK = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/{}.png"
BANDS = ("Under 10 kg", "10 to under 30 kg", "30 to under 100 kg", "100 kg and up")
BAND_LABELS = ("<10", "10–<30", "30–<100", "100+")
BREAKS = (0, 10, 30, 100, float("inf"))
BAND_COLORS = ("#137C79", "#3265AA", "#BA532D", "#76539A")
ENDPOINT_COLORS = ("#006D77", "#A7441A")
PAPER = "#FBF6EC"
INK = "#29243B"
MUTED = "#595363"
GRID = "#DAD1C5"
MIN_TYPE_LINKS = 10


def credit_chart(plot):
    link = f"[View chart code](?chart_source={plot.__name__})"
    st.caption(f"Project figure · [PokéAPI data]({SNAPSHOT}) · {link}")


def artwork(pokemon_id, name, size="md"):
    # Decorative: every image sits next to the Pokémon's name in text.
    return (f'<img class="sprite sprite-{size}" src="{ARTWORK.format(int(pokemon_id))}" '
            f'alt="" data-name="{escape(name)}" loading="lazy">')


def hero():
    authors = "".join(f'<span class="author">{escape(name)}</span>' for name in AUTHORS)
    return f"""
<header class="hero">
  <div class="hero-kicker">IS 445 Final Project · PokéAPI data</div>
  <h1 class="hero-title">When Pokémon evolve and get heavier, do they slow down?</h1>
  <p class="hero-sub">We compared every Pokémon with the species it evolves into. Mostly, they get faster.</p>
  <div class="hero-team"><span class="team-label">By</span>{authors}</div>
</header>"""


def stat_row(items):
    cards = "".join(
        f'<div class="stat {tone}"><div class="num">{number}</div><div class="lbl">{label}</div></div>'
        for number, label, tone in items
    )
    return f'<div class="stats">{cards}</div>'


def matchup_card(link, ids, tag):
    before, after = link.parent_name.title(), link.child_name.title()
    tone = "up" if link.speed_change > 0 else "down"
    return (
        f'<div class="matchup {tone}"><span class="tag">{tag}</span>'
        f'<div class="pair">{artwork(ids[link.parent_id], before)}<span class="arrow" aria-hidden="true">➜</span>'
        f'{artwork(ids[link.child_id], after)}</div>'
        f'<div class="pair-name">{before} → {after}</div>'
        f'<div class="chips"><span class="chip">{link.weight_change_kg:+g} kg</span>'
        f'<span class="chip speed">{link.speed_change:+g} Speed</span></div></div>'
    )


def fighter_card(specimen, tag, tone):
    name = specimen.identifier.title()
    return (
        f'<div class="matchup {tone}"><span class="tag">{tag}</span>'
        f'<div class="pair">{artwork(specimen.id, name)}</div>'
        f'<div class="pair-name">{name}</div>'
        f'<div class="big-speed">{specimen.speed:g}<small> Speed</small></div>'
        f'<div class="chips"><span class="chip">{specimen.weight_kg:g} kg</span></div></div>'
    )


def ranking(links, ids, title, tone):
    rows = "".join(
        f'<div class="rank-row"><span class="rank-no">{place}</span>'
        f'{artwork(ids[link.parent_id], link.parent_name.title(), "xs")}<span class="arrow" aria-hidden="true">➜</span>'
        f'{artwork(ids[link.child_id], link.child_name.title(), "xs")}'
        f'<span class="rank-name">{link.parent_name.title()} → {link.child_name.title()}</span>'
        f'<span class="chip speed">{link.speed_change:+g}</span></div>'
        for place, link in enumerate(links.itertuples(), start=1)
    )
    return f'<div class="ranking matchup {tone}"><span class="tag">{title}</span>{rows}</div>'


def quadrant_chart(pairs):
    data = pairs.assign(
        ratio=pairs["child_weight_kg"] / pairs["parent_weight_kg"],
        link=pairs["parent_name"].str.title() + " → " + pairs["child_name"].str.title(),
        outcome=pd.cut(pairs["speed_change"], [-1000, -0.5, 0.5, 1000], labels=["Slower", "Same Speed", "Faster"]),
    )[["link", "ratio", "speed_change", "outcome", "parent_weight_kg", "child_weight_kg"]]
    x = alt.X("ratio:Q", title="Weight after ÷ weight before (log scale)",
              scale=alt.Scale(type="log", domain=[0.05, 20000]), axis=alt.Axis(values=[0.1, 1, 10, 100, 1000, 10000], format="~g"))
    y = alt.Y("speed_change:Q", title="Speed change (points)", scale=alt.Scale(domain=[-50, 130]))
    outcomes = ["Faster", "Same Speed", "Slower"]
    outcome_legend = alt.Legend(title=None, orient="top", symbolSize=90)
    # Shape repeats the color, so the groups do not depend on telling red from green.
    dots = alt.Chart(data).mark_point(size=60, filled=True, opacity=1, stroke=PAPER, strokeWidth=0.6).encode(
        x=x, y=y,
        color=alt.Color("outcome:N", scale=alt.Scale(domain=outcomes, range=["#0E7A52", "#6B6576", "#C0182F"]),
                        legend=outcome_legend),
        shape=alt.Shape("outcome:N", scale=alt.Scale(domain=outcomes,
                                                      range=["triangle-up", "circle", "triangle-down"]),
                        legend=outcome_legend),
        tooltip=[alt.Tooltip("link:N", title="Evolution"),
                 alt.Tooltip("parent_weight_kg:Q", title="Weight before (kg)"),
                 alt.Tooltip("child_weight_kg:Q", title="Weight after (kg)"),
                 alt.Tooltip("speed_change:Q", title="Speed change")],
    )
    guides = alt.Chart(alt.Data(values=[{"ratio": 1, "speed_change": 0}]))
    vertical = guides.mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x="ratio:Q")
    horizontal = guides.mark_rule(color=MUTED, strokeDash=[4, 4]).encode(y="speed_change:Q")
    def note(align, values):
        return alt.Chart(alt.Data(values=values)).mark_text(
            fontSize=12, fontWeight="bold", color=MUTED, align=align,
        ).encode(x="ratio:Q", y="speed_change:Q", text="text:N")

    notes = note("right", [{"ratio": 9000, "speed_change": 122, "text": "Heavier & faster"},
                           {"ratio": 9000, "speed_change": -44, "text": "Heavier & slower"}])
    lighter = note("left", [{"ratio": 0.07, "speed_change": 122, "text": "Lighter & faster"}])
    return (
        alt.layer(vertical, horizontal, dots, notes, lighter)
        .properties(height=430, background=PAPER, padding={"left": 10, "top": 10, "right": 14, "bottom": 10},
                    title=alt.Title("Every evolution: weight change vs. Speed change", anchor="start",
                                    color=INK, fontSize=15),
                    description="Scatterplot of all direct evolutions by weight ratio and Speed change.")
        .configure_axis(labelColor=INK, titleColor=MUTED, gridColor=GRID, domainColor=MUTED, tickColor=GRID)
        .configure_legend(labelColor=INK, labelFontSize=12)
        .configure_view(stroke=None)
    )


def type_summary(pokemon, pairs):
    types = pairs.merge(pokemon[["species_id", "type_1"]], left_on="child_id", right_on="species_id")
    summary = types.groupby("type_1")["speed_change"].agg(mean_change="mean", links="size").reset_index()
    summary = summary.rename(columns={"type_1": "type"})
    summary = summary.loc[summary["links"] >= MIN_TYPE_LINKS]
    return summary.sort_values("mean_change", ascending=False).reset_index(drop=True)


def type_chart(types):
    ordered = types.sort_values("mean_change")
    names = ordered["type"].str.title()
    figure = Figure(figsize=(6.0, 5.6), layout="constrained", facecolor=PAPER)
    figure.set_layout_engine("constrained", w_pad=0.11, h_pad=0.11)
    ax = figure.subplots()
    ax.set_facecolor(PAPER)
    # Pastel type colors are too light against the page, so a dark outline keeps every bar visible.
    bars = ax.barh(names, ordered["mean_change"], height=0.68, zorder=2,
                   color=ordered["type"].map(TYPE_COLORS), edgecolor=INK, linewidth=0.9)
    ax.bar_label(bars, labels=[f"{change:+.1f}" for change in ordered["mean_change"]], padding=4,
                 color=INK, fontsize=10, fontweight="bold")
    ax.set_title("Average Speed change at evolution, by type", loc="center", color=INK,
                 fontfamily="DejaVu Serif", fontsize=14, pad=10)
    ax.set_xlabel("Average Speed change (points)", color=MUTED, fontsize=10, labelpad=7)
    ax.set_ylabel("Evolved form's primary type", color=MUTED, fontsize=10, labelpad=6)
    ax.set_xlim(0, ordered["mean_change"].max() * 1.15)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.tick_params(axis="both", colors=INK, labelsize=10, length=0, pad=5)
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.spines["left"].set_color(MUTED)
    return figure


def type_badges(types):
    badges = "".join(
        f'<li class="type-badge" style="background:{TYPE_COLORS[row.type]}" '
        f'aria-label="{row.type.title()}: average Speed change {row.mean_change:+.1f} points">'
        f'{row.type.title()} <b>{row.mean_change:+.0f}</b></li>'
        for row in types.itertuples()
    )
    return f'<ul class="type-badges" aria-label="Average Speed change by type, highest first">{badges}</ul>'


def story_chart(summary):
    medians = summary["Median Speed"]
    figure = Figure(figsize=(6.0, 3.3), layout="constrained", facecolor=PAPER)
    figure.set_layout_engine("constrained", w_pad=0.11, h_pad=0.11)
    ax = figure.subplots()
    ax.set_facecolor(PAPER)
    bars = ax.bar(BAND_LABELS, medians, width=0.60, color=BAND_COLORS, zorder=2)
    ax.bar_label(
        bars, labels=[f"{speed:g}" for speed in medians], padding=5,
        color=INK, fontsize=13, fontweight="bold",
    )
    ax.set_title("Median base Speed by weight band", loc="center", color=INK,
                 fontfamily="DejaVu Serif", fontsize=15, pad=12)
    ax.set_xlabel("Weight band (kg)", color=MUTED, fontsize=10, labelpad=7)
    ax.set_ylabel("Median base Speed (points)", color=MUTED, fontsize=10, labelpad=6)
    ax.set_ylim(0, medians.max() * 1.2)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_locator(MultipleLocator(20))
    ax.tick_params(axis="both", colors=INK, labelsize=10, length=0, pad=5)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.spines[["top", "left", "right"]].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    return figure


def show_story(pokemon, pairs):
    heavier = pairs.loc[pairs["weight_change_kg"] > 0]
    faster = (heavier["speed_change"] > 0).sum()
    equal = (heavier["speed_change"] == 0).sum()
    slower = (heavier["speed_change"] < 0).sum()
    st.html(stat_row([
        (f"{faster / len(heavier):.1%}", "of evolutions that gain weight also gain Speed", "gold"),
        (f"{faster:,}", "heavier and faster", "green"),
        (f"{equal:,}", "heavier, same Speed", "blue"),
        (f"{slower:,}", "heavier and slower", "red"),
    ]))
    ids = pokemon.set_index("species_id")["id"]
    jolteon = pairs.loc[pairs["child_name"] == "jolteon"].iloc[0]
    steelix = pairs.loc[pairs["child_name"] == "steelix"].iloc[0]
    text_col, chart_col = st.columns([5, 6], gap="large")
    with text_col:
        st.header(f"{faster / len(heavier):.1%} of weight-gaining evolutions also gain Speed")
        st.write(
            f"We paired each Pokémon with its immediate evolution. In **{len(heavier):,} of {len(pairs):,}** "
            f"pairs the evolved form is heavier. **{faster:,}** of those get faster, **{equal:,}** stay the same "
            f"and only **{slower:,}** slow down."
        )
        st.html(f'<div class="matchups">{matchup_card(jolteon, ids, "The usual story")}'
                f'{matchup_card(steelix, ids, "The exception")}</div>')
        st.write("Try it yourself: **Explore → Evolution families**, then click **Vaporeon** in Eevee’s tree.")
    with chart_col:
        st.altair_chart(quadrant_chart(pairs), width="stretch", theme=None)
        st.caption("Each mark is one evolution. Right of the line = heavier, above = faster. "
                   "▲ faster, ● same, ▼ slower. Hover for names.")
        credit_chart(quadrant_chart)
        with st.expander("Values behind the chart"):
            weight = np.select([pairs["weight_change_kg"] > 0, pairs["weight_change_kg"] < 0],
                               ["Heavier", "Lighter"], "Same weight")
            speed = np.select([pairs["speed_change"] > 0, pairs["speed_change"] < 0], ["Faster", "Slower"], "Same Speed")
            counts = pd.crosstab(pd.Series(weight, name="Weight"), pd.Series(speed, name="Speed"))
            st.table(counts.reset_index().rename_axis(columns=None), hide_index=True)
            st.caption("Every evolution, with names and values, is in the Data tab.")

    st.html('<div class="section-break"></div>')
    st.header("Biggest glow-ups and biggest slowdowns")
    gain_col, loss_col = st.columns(2, gap="large")
    top = pairs.sort_values(["speed_change", "child_id"], ascending=[False, True]).head(5)
    bottom = pairs.sort_values(["speed_change", "child_id"]).head(5)
    gain_col.html(ranking(top, ids, "Top 5 Speed gains", "up"))
    loss_col.html(ranking(bottom, ids, "Top 5 Speed losses", "down"))

    st.html('<div class="section-break"></div>')
    summary = pokemon.groupby("band", observed=False)["speed"].agg(["size", "median", "min", "max"])
    summary.columns = ["Species", "Median Speed", "Minimum Speed", "Maximum Speed"]
    summary.index.name = "Weight band"
    medians = summary["Median Speed"]
    fastest_band = medians.idxmax()

    band_text, band_chart = st.columns([5, 6], gap="large")
    with band_text:
        st.header(f"Across species, the {fastest_band} group leads")
        st.write(
            f"Across all {len(pokemon):,} species, median Speed climbs from **{medians.iloc[0]:g}** "
            f"to **{medians.max():g}**, then drops to **{medians.iloc[-1]:g}** at 100 kg and up."
        )
        heavy = pokemon.loc[pokemon["band"] == BANDS[-1]]
        slow = heavy.loc[heavy["speed"].idxmin()]
        fast = heavy.loc[heavy["speed"].idxmax()]
        low, high = heavy["speed"].quantile([0.25, 0.75])
        st.subheader(f"Two heavyweights, {fast.speed - slow.speed:g} Speed points apart")
        st.write(
            f"Among the {len(heavy)} species weighing at least 100 kg, the middle half sits between **{low:g} and {high:g}** "
            "Speed. Weight alone doesn’t decide it."
        )
        st.html(f'<div class="matchups">{fighter_card(slow, "Slowest", "down")}'
                f'{fighter_card(fast, "Fastest", "up")}</div>')
    with band_chart:
        with st.container(key="story_plot", horizontal_alignment="center"):
            render_maidr(story_chart(summary), use_cdn=False, width=596, height="content", tab_index=0)
        credit_chart(story_chart)
        with st.expander("Values behind the chart"):
            st.table(summary.reset_index().style.hide(axis="index").format({"Median Speed": "{:g}"}))

    st.html('<div class="section-break"></div>')
    types = type_summary(pokemon, pairs)
    type_text, type_chart_col = st.columns([5, 6], gap="large")
    with type_text:
        st.header(f"{types.iloc[-1].type.title()} and {types.iloc[-2].type.title()} gain the least")
        top_type, low_type = types.iloc[0], types.iloc[-1]
        st.write(
            f"Grouped by the evolved form’s primary type, **{top_type.type.title()}** evolutions gain the most "
            f"Speed on average (**{top_type.mean_change:+.1f}**), **{low_type.type.title()}** the least "
            f"(**{low_type.mean_change:+.1f}**). Even the slowest types still speed up on average."
        )
        st.html(type_badges(types))
    with type_chart_col:
        with st.container(key="type_plot", horizontal_alignment="center"):
            render_maidr(type_chart(types), use_cdn=False, width=596, height="content", tab_index=0)
        st.caption(f"Types with at least {MIN_TYPE_LINKS} evolutions. Each bar is labelled with its value. "
                   "Select the chart and use the arrow keys to hear each bar.")
        credit_chart(type_chart)
        with st.expander("Values behind the type chart"):
            st.table(pd.DataFrame({
                "Primary type": types["type"].str.title(),
                "Average Speed change": types["mean_change"].round(1),
                "Evolutions": types["links"],
            }), hide_index=True)


def comparison_chart(rows, selected, population, quartiles):
    name = alt.Tooltip("identifier:N", title="PokéAPI name")
    weight_limits = [population["weight_kg"].min() / 1.2, population["weight_kg"].max() * 1.2]
    speed_scale = alt.Scale(domain=[0, population["speed"].max() * 1.05])
    columns = ["identifier", "weight_kg", "speed", "band"]
    base = alt.Chart().encode(
        x=alt.X("weight_kg:Q", title="Weight (kg, logarithmic scale)",
                axis=alt.Axis(values=[0.1, 1, 10, 100, 1000], format="~g"),
                scale=alt.Scale(type="log", domain=weight_limits)),
        y=alt.Y("speed:Q", title="Base Speed (points)", scale=speed_scale),
        tooltip=[name, alt.Tooltip("weight_kg:Q", title="Weight (kg)"),
                 alt.Tooltip("band:N", title="Weight band"), alt.Tooltip("speed:Q", title="Base Speed")],
    )
    cloud = base.mark_circle(color="#56677A", size=33, opacity=0.75).properties(data=rows[columns])
    focus = selected.reset_index()[columns].copy()
    focus["name"] = focus["identifier"].str.title()
    names = focus["name"].tolist()
    focus["description"] = [
        f"{row.name}, {symbol}, {row.weight_kg:g} kg, base Speed {row.speed:g} points"
        for row, symbol in zip(focus.itertuples(), ("teal diamond", "orange triangle"))
    ]
    overlap = len(focus) == 2 and focus.duplicated(["weight_kg", "speed"]).any()
    # At identical coordinates the wider diamond remains visible behind the triangle.
    focus["area"] = ([880, 145] if overlap else [290, 245])[:len(focus)]
    legend = alt.Legend(
        title=None, orient="bottom", columns=1, symbolSize=140, symbolStrokeWidth=1,
        labelLimit=235, rowPadding=2, offset=10,
    )
    highlighted = base.mark_point(filled=True, stroke=PAPER, strokeWidth=1.8, opacity=1).encode(
        color=alt.Color("name:N", scale=alt.Scale(domain=names, range=list(ENDPOINT_COLORS[:len(names)])),
                        legend=legend),
        shape=alt.Shape("name:N", scale=alt.Scale(domain=names, range=["diamond", "triangle-up"][:len(names)]),
                        legend=legend),
        size=alt.Size("area:Q", scale=None, legend=None),
        order=alt.Order("area:Q", sort="descending"),
        description=alt.Description("description:N"),
    ).properties(data=focus)

    low, median, high = quartiles
    layers = [cloud]
    if len(rows) > 1:
        reference = alt.Chart(alt.Data(values=[{}]))
        shade = reference.mark_rect(color="#EAE6DF", x=0, x2="width").encode(
            y=alt.YDatum(low, scale=speed_scale, title="Base Speed (points)"), y2=alt.Y2Datum(high),
        )
        median_line = reference.mark_rule(color="#51515B", strokeDash=[6, 4], strokeWidth=1.7).encode(
            y=alt.YDatum(median, scale=speed_scale, title="Base Speed (points)"),
        )
        layers = [shade, cloud, median_line]
    return (
        alt.layer(*layers, highlighted)
        .properties(
            height=395, background=PAPER, padding={"left": 10, "top": 10, "right": 10, "bottom": 10},
            description="Scatterplot of the weight and base Speed of the matching Pokémon species.",
        )
        .configure_axis(labelColor=INK, titleColor=MUTED, gridColor=GRID, domainColor=MUTED,
                        tickColor=GRID, labelFontSize=11, titleFontSize=12, titlePadding=11)
        .configure_axisX(grid=False)
        .configure_legend(labelColor=INK, titleColor=INK, labelFontSize=11, titleFontSize=12)
        .configure_view(stroke=None)
    )


def choose_species(rows):
    names = sorted(rows["identifier"])
    if len(names) == 1:
        return names

    by_speed = rows.sort_values(["speed", "identifier"])
    focus_col, compare_col = st.columns(2)
    if st.session_state.get("species_focus") not in names:
        st.session_state["species_focus"] = (
            "electrode" if "electrode" in names and "runerigus" in names else by_speed["identifier"].iloc[0]
        )
    first = focus_col.selectbox("Species to highlight", names, key="species_focus", format_func=str.title,
                                persist_state="page")
    others = [name for name in names if name != first]
    if st.session_state.get("species_compare") not in others:
        by_speed = by_speed.loc[by_speed["identifier"] != first]
        st.session_state["species_compare"] = (
            "runerigus" if first == "electrode" and "runerigus" in others else by_speed["identifier"].iloc[-1]
        )
    second = compare_col.selectbox("Compare with", others, key="species_compare", format_func=str.title,
                                   persist_state="page")
    return [first, second]


def describe_pair(first, second):
    first_name = first.name.title()
    second_name = second.name.title()
    weight_gap = first.weight_kg - second.weight_kg
    speed_gap = first.speed - second.speed
    if weight_gap == 0:
        weight = f"Both weigh **{first.weight_kg:g} kg**."
    else:
        weight = (
            f"{first_name} weighs **{abs(weight_gap):g} kg {'more' if weight_gap > 0 else 'less'}** "
            f"than {second_name}."
        )
    if speed_gap == 0:
        return f"{weight} They have the same base Speed of **{first.speed:g} points**."
    unit = "point" if abs(speed_gap) == 1 else "points"
    return (
        f"{weight} {first_name}’s base Speed is **{abs(speed_gap):g} {unit} "
        f"{'higher' if speed_gap > 0 else 'lower'}** than {second_name}’s."
    )


def show_species(pokemon):
    st.header("Compare two species")
    st.write("Pick any two Pokémon and see where they land.")
    gen_col, type_col, band_col = st.columns(3)
    generation = gen_col.selectbox("Generation of introduction", ["All", *sorted(pokemon["generation"].unique())],
                                   key="generation_filter", persist_state="page")
    primary = type_col.selectbox("Primary type", ["All", *sorted(pokemon["type_1"].unique())], format_func=str.title,
                                 key="type_filter", persist_state="page")
    band = band_col.selectbox("Weight band", ["All", *BANDS], key="band_filter", persist_state="page")
    rows = pokemon
    if generation != "All":
        rows = rows.loc[rows["generation"] == generation]
    if primary != "All":
        rows = rows.loc[rows["type_1"] == primary]
    if band != "All":
        rows = rows.loc[rows["band"] == band]
    if rows.empty:
        st.info("No species match these filters. Set a filter back to All to widen the selection.")
        return

    selections = choose_species(rows)
    selected = rows.set_index("identifier").loc[selections]
    st.html('<div class="duo">' + '<span class="arrow" aria-hidden="true">vs</span>'.join(
        artwork(specimen.id, identifier.title(), "sm") for identifier, specimen in selected.iterrows()
    ) + "</div>")
    quartiles = rows["speed"].quantile([0.25, 0.5, 0.75]).tolist()
    low, median, high = quartiles
    if len(rows) == 1:
        specimen = selected.iloc[0]
        st.write(
            f"**{specimen.name.title()}** is the only match. It weighs **{specimen.weight_kg:g} kg** "
            f"and has a base Speed of **{specimen.speed:g} points**. Widen a filter to compare two species."
        )
    else:
        st.write(describe_pair(selected.iloc[0], selected.iloc[1]))
        for column, (identifier, specimen) in zip(st.columns(2), selected.iterrows()):
            difference = specimen.speed - median
            unit = "point" if abs(difference) == 1 else "points"
            column.metric(
                f"{identifier.title()} · {specimen.weight_kg:g} kg", f"{specimen.speed:g} Speed",
                f"{difference:+g} {unit} vs. median" if difference else "At the group median",
                delta_arrow="off", delta_color="off", border=True,
            )
        if low == high:
            st.write(f"The middle half of the **{len(rows):,}** matches sits at **{median:g}** Speed.")
        else:
            st.write(
                f"**{len(rows):,}** matches. Middle half: **{low:g} and {high:g}** Speed (shaded). "
                f"Median: **{median:g}** (dashed)."
            )
    st.altair_chart(comparison_chart(rows, selected, pokemon, quartiles), width="stretch", theme=None)
    symbols = f"Teal diamond: {selections[0].title()}"
    if len(selections) == 2:
        symbols += f". Orange triangle: {selections[1].title()}"
        if selected["weight_kg"].nunique() == 1 and selected["speed"].nunique() == 1:
            symbols += ". Both symbols share the same position"
    st.caption(f"{symbols}. Grey dots are the other matches.")
    credit_chart(comparison_chart)
    with st.expander("Matching species as a table"):
        view = rows.sort_values(["speed", "identifier"], ascending=[False, True])
        st.dataframe(view[["identifier", "generation", "type_1", "weight_kg", "speed"]], hide_index=True,
                     column_config={"identifier": "Species", "generation": "Generation", "type_1": "Primary type",
                                    "weight_kg": "Weight (kg)", "speed": "Base Speed"})


def show_family(pokemon, pairs):
    st.header("Follow an evolution family")
    st.write("Pick a family, then click a Pokémon in the tree.")
    roots = pairs.loc[~pairs["parent_id"].isin(pairs["child_id"]), ["parent_name", "chain_id"]].drop_duplicates()
    chains = roots.set_index("parent_name")["chain_id"]
    families = sorted(chains.index)
    family_col, link_col = st.columns(2)
    family = family_col.selectbox("Evolution family", families, index=families.index("eevee"),
                                  format_func=str.title, key="evolution_family", persist_state="page")
    chain_id = int(chains[family])
    links = pairs.loc[pairs["chain_id"] == chain_id]
    by_child = links.set_index("child_id", drop=False)
    choices = (by_child["parent_name"].str.title() + " → " + by_child["child_name"].str.title()).to_dict()
    if st.session_state.get("evolution_child") not in choices:
        fastest_gain = links.loc[links["speed_change"].idxmax()]
        st.session_state["evolution_child"] = int(fastest_gain.child_id)
    child_id = link_col.selectbox("Direct evolution", list(choices), format_func=choices.get,
                                  key="evolution_child", persist_state="page")
    chart_key = f"evolution_tree_{chain_id}"

    def select_tree_edge():
        picked = st.session_state[chart_key]["selection"]["edge_pick"]
        if picked:
            clicked = picked[0].get("child_id")
            if clicked in choices:
                st.session_state["evolution_child"] = clicked

    st.altair_chart(family_tree(links, child_id, pokemon), width="stretch", theme=None,
                    key=chart_key, on_select=select_tree_edge, selection_mode="edge_pick")
    st.caption("Numbers show the Speed change at each step. Colors follow primary type. Hover for details.")
    credit_chart(family_tree)
    edge = by_child.loc[child_id]
    specimens = pokemon.set_index("species_id")
    parent, child = specimens.loc[edge.parent_id], specimens.loc[child_id]
    detail_col, radar_col = st.columns([5, 6], gap="large")
    with detail_col:
        st.subheader(choices[child_id])
        st.html(f'<div class="duo">{artwork(parent.id, parent.identifier.title())}'
                f'<span class="arrow" aria-hidden="true">➜</span>{artwork(child.id, child.identifier.title())}</div>')
        st.metric("Weight · before → after", f"{edge.parent_weight_kg:g} → {edge.child_weight_kg:g} kg",
                  f"{edge.weight_change_kg:+g} kg", delta_arrow="off", delta_color="off", border=True)
        st.metric("Base Speed · before → after", f"{edge.parent_speed:g} → {edge.child_speed:g} points",
                  f"{edge.speed_change:+g} points", delta_arrow="off", delta_color="off", border=True)
    with radar_col:
        st.subheader("All six base stats")
        with st.container(horizontal_alignment="center"):
            st.altair_chart(stat_profile(parent, child), width="content", theme=None)
        st.caption("Before: dashed teal line. After: solid orange line. Rings every 50 points.")
        credit_chart(stat_profile)
    with st.expander("Six base stats as a table"):
        fields = ["hp", "attack", "defense", "special-attack", "special-defense", "speed"]
        stats = pd.DataFrame({
            "Base stat": ["HP", "Attack", "Defense", "Special Attack", "Special Defense", "Speed"],
            parent.identifier.title(): parent[fields].to_list(),
            child.identifier.title(): child[fields].to_list(),
            "Change (points)": (child[fields] - parent[fields]).to_list(),
        })
        st.table(stats, hide_index=True)
    with st.expander("Every direct link in this family"):
        family_table = pd.DataFrame({
            "Direct evolution": choices.values(),
            "Before (kg)": links["parent_weight_kg"], "After (kg)": links["child_weight_kg"],
            "Change (kg)": links["weight_change_kg"],
            "Speed before": links["parent_speed"], "Speed after": links["child_speed"],
            "Change (points)": links["speed_change"],
        })
        st.table(family_table.style.format({name: "{:g}" for name in family_table.columns[1:]}), hide_index=True)


@st.fragment
def show_explore(pokemon, pairs):
    mode = st.radio("Exploration mode", ["Evolution families", "Species comparison"], horizontal=True,
                    key="explore_mode")
    if mode == "Evolution families":
        show_family(pokemon, pairs)
    else:
        show_species(pokemon)


def show_data(pokemon, pairs):
    st.header("The species table")
    st.write(f"{len(pokemon):,} species in National Pokédex order.")
    st.dataframe(pokemon.drop(columns="band"), hide_index=True)
    st.download_button("Download all species (CSV)", DATA_FILE.read_bytes(), file_name=DATA_FILE.name,
                       mime="text/csv", type="primary")
    st.download_button(
        "Download the PokéAPI license", LICENSE_FILE.read_bytes(), file_name=LICENSE_FILE.name, mime="text/markdown"
    )
    with st.expander("What the columns mean"):
        st.markdown("""
- `species_id`, `id`, `identifier`: species ID, plus the PokéAPI ID and name of its default form
- `generation`: the generation that introduced it
- `type_1`, `type_2`: primary and secondary type (blank = single type)
- `hp` … `speed`: base stats; `total` is their sum
- `height_m`, `weight_kg`: height in metres, weight in kilograms
""")
    st.header("The direct evolution table")
    st.write(f"**{len(pairs):,}** parent → child links across **{pairs['chain_id'].nunique():,}** families.")
    with st.expander("View all direct evolutions"):
        st.dataframe(pairs, hide_index=True)
    st.download_button("Download direct evolutions (CSV)", EVOLUTION_FILE.read_bytes(),
                       file_name=EVOLUTION_FILE.name, mime="text/csv")
    st.caption("`weight_change_kg` and `speed_change` = child minus parent. IDs match `species_id`.")


def show_about(pokemon, pairs):
    heavier = pairs.loc[pairs["child_weight_kg"] > pairs["parent_weight_kg"]]
    faster = (heavier["child_speed"] > heavier["parent_speed"]).sum()
    st.header("What the data show")
    st.write(
        f"Of **{len(heavier)}** direct evolutions that gain weight, **{faster}** also gain base Speed "
        f"(**{faster / len(heavier):.1%}**). Each branch counts once. Stats are for default forms only."
    )
    st.subheader("How we checked")
    stats = pokemon.set_index("identifier")["speed"]
    before, after = stats.loc["eevee"], stats.loc["jolteon"]
    st.write(
        "We recounted every link from `evolution_pairs.csv`. Spot check from `pokemon_tidy.csv`: "
        f"Eevee **{before:g}** Speed and Jolteon **{after:g}** (**{after - before:+g}**)."
    )
    st.subheader("Sources")
    st.markdown(
        "[PokéAPI CSV directory](https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv) · "
        f"[Snapshot used here]({SNAPSHOT}) · "
        "[Field definitions](https://pokeapi.co/docs/v2#pokemon) · "
        "[Artwork](https://github.com/PokeAPI/sprites)"
    )
    st.caption(
        "PokéAPI, © 2013–2023 Paul Hallett and PokéAPI contributors, BSD 3-Clause. Pokémon names and artwork "
        "are trademarks of Nintendo. AI-use disclosure: LLM_USAGE.md in the repository."
    )


st.set_page_config(page_title="Do heavier evolutions slow down?", page_icon="⚡", layout="wide")
st.html(APP_DIR / "style.css")
st.html(hero())

chart_source = st.query_params.get("chart_source")
if chart_source:
    visualizations = {
        "story_chart": ("Median base Speed by weight band", story_chart),
        "family_tree": ("The evolution family tree", family_tree),
        "stat_profile": ("The six base stats before and after evolution", stat_profile),
        "comparison_chart": ("Weight and Speed across species", comparison_chart),
        "quadrant_chart": ("Every evolution: weight change vs. Speed change", quadrant_chart),
        "type_chart": ("Average Speed change by type", type_chart),
    }
    if chart_source in visualizations:
        title, plot = visualizations[chart_source]
        source_file = Path(plot.__code__.co_filename)
        st.header(title)
        st.write(f"This project figure is drawn by `{plot.__name__}` in `{source_file.name}`. "
                 f"[PokéAPI data used for the figure]({SNAPSHOT}).")
        st.code(getsource(plot), language="python", line_numbers=True)
        st.download_button("Download the complete Python source", source_file.read_bytes(),
                           file_name=source_file.name, mime="text/x-python")
    else:
        st.info("Choose a chart in the article and open its code.")
    if st.button("Return to the article"):
        del st.query_params["chart_source"]
        st.rerun()
    st.stop()

for source in (DATA_FILE, EVOLUTION_FILE):
    if not source.is_file():
        st.error(f"The bundled table {source.name} is missing. Restore it from the Part 1 export.")
        st.stop()
pokemon = pd.read_csv(DATA_FILE)
evolution_pairs = pd.read_csv(EVOLUTION_FILE)
pokemon["band"] = pd.cut(pokemon["weight_kg"], bins=BREAKS, labels=BANDS, right=False)
story, explore, data, about = st.tabs(["Findings", "Explore", "Data", "About"], key="project_tabs")
with story:
    show_story(pokemon, evolution_pairs)
with explore:
    show_explore(pokemon, evolution_pairs)
with data:
    show_data(pokemon, evolution_pairs)
with about:
    show_about(pokemon, evolution_pairs)
