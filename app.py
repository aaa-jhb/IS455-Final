"""Streamlit article on Pokémon weight and base Speed across direct evolutions."""

from inspect import getsource
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from maidr.widget.streamlit import render_maidr
from matplotlib.figure import Figure
from matplotlib.ticker import MultipleLocator

from evolution_visuals import family_tree, stat_profile


PROJECT_TEAM = "Haibo Jin, Weijun Zhang, and Falcon"
APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "data" / "pokemon_tidy.csv"
EVOLUTION_FILE = APP_DIR / "data" / "evolution_pairs.csv"
LICENSE_FILE = APP_DIR / "data" / "LICENSE-PokeAPI.md"
SNAPSHOT = "https://github.com/PokeAPI/pokeapi/tree/de6760be38b60a3024f1d9054330ff265f0dc619/data/v2/csv"
BANDS = ("Under 10 kg", "10 to under 30 kg", "30 to under 100 kg", "100 kg and up")
BAND_LABELS = ("<10", "10–<30", "30–<100", "100+")
BREAKS = (0, 10, 30, 100, float("inf"))
BAND_COLORS = ("#137C79", "#3265AA", "#BA532D", "#76539A")
ENDPOINT_COLORS = ("#006D77", "#A7441A")
PAPER = "#FBF6EC"
INK = "#29243B"
MUTED = "#595363"
GRID = "#DAD1C5"


def credit_chart(plot):
    link = f"[View chart code](?chart_source={plot.__name__})"
    st.caption(f"Project figure · [PokéAPI data]({SNAPSHOT}) · {link}")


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
    st.header(f"{faster / len(heavier):.1%} of weight-gaining evolutions also gain Speed")
    st.write(
        "Eevee can evolve into several different species. If you follow one branch of its family tree, "
        "does the heavier species usually move more slowly? We asked that question across every family "
        "in the data, comparing each Pokémon with its immediate evolution."
    )
    st.write(
        f"In **{len(heavier):,} of {len(pairs):,}** direct links, the evolved species is heavier. "
        f"Among those {len(heavier):,} links, the evolved species is faster in **{faster:,}**, "
        f"keeps the same base Speed in **{equal:,}** and is slower in **{slower:,}**. "
        "Base Speed is a game stat that helps determine turn order in battle."
    )
    steelix = pairs.loc[pairs["child_name"] == "steelix"].iloc[0]
    st.write(
        f"**{steelix.parent_name.title()} → {steelix.child_name.title()}** goes the other way. "
        f"Weight rises from **{steelix.parent_weight_kg:g} to {steelix.child_weight_kg:g} kg**, while base Speed "
        f"falls from **{steelix.parent_speed:g} to {steelix.child_speed:g} points**. "
        "To try it, open **Explore → Evolution families** and click **Vaporeon** in Eevee’s tree. "
        "The numbers below the tree update to show how that branch changes."
    )

    summary = pokemon.groupby("band", observed=False)["speed"].agg(["size", "median", "min", "max"])
    summary.columns = ["Species", "Median Speed", "Minimum Speed", "Maximum Speed"]
    summary.index.name = "Weight band"
    medians = summary["Median Speed"]
    fastest_band = medians.idxmax()

    st.header(f"Across species, the {fastest_band} group leads")
    st.write(
        f"Grouping all {len(pokemon):,} species by weight asks a different question. "
        f"The lightest group has a median base Speed of **{medians.iloc[0]:g}** "
        f"points. The median rises to **{medians.max():g}** in the {fastest_band} group, then falls to "
        f"**{medians.iloc[-1]:g}** among species weighing 100 kg or more."
    )
    with st.container(key="story_plot", horizontal_alignment="center"):
        render_maidr(story_chart(summary), use_cdn=False, width=596, height="content", tab_index=0)
    st.caption(
        "The median is the middle of a group’s ordered scores, "
        "halfway between the middle two when the count is even. Each color marks one weight band; "
        "the bar’s height and printed value show its Speed."
    )
    credit_chart(story_chart)
    with st.expander("Read the values behind the chart"):
        st.table(summary.reset_index().style.hide(axis="index").format({"Median Speed": "{:g}"}))

    heavy = pokemon.loc[pokemon["band"] == BANDS[-1]]
    slow = heavy.loc[heavy["speed"].idxmin()]
    fast = heavy.loc[heavy["speed"].idxmax()]
    st.header(f"Two heavyweights, {fast.speed - slow.speed:g} Speed points apart")
    low, high = heavy["speed"].quantile([0.25, 0.75])
    st.write(
        f"Among the {len(heavy)} species weighing at least 100 kg, the middle half has a base Speed "
        f"between **{low:g} and {high:g}** points. These two species sit at opposite ends of the full range."
    )
    slow_col, fast_col = st.columns(2)
    for column, specimen in ((slow_col, slow), (fast_col, fast)):
        column.metric(f"{specimen.identifier.title()} · {specimen.weight_kg:g} kg",
                      f"{specimen.speed:g} Speed", border=True)
    st.caption(
        "The pattern describes the species in these games. Changing the weight cutoffs or the mix of species "
        "can change the medians."
    )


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
    cloud = base.mark_circle(color="#657888", size=33, opacity=0.55).properties(data=rows[columns])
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
            height=395, background=PAPER, padding=10,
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
    st.write("Choose a pair and see how their base Speeds compare with the species that match your filters.")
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
            st.write(
                f"Among the **{len(rows):,}** matching species, the middle half all have a base Speed of "
                f"**{median:g}**. The median line marks that value."
            )
        else:
            st.write(
                f"Among the **{len(rows):,}** matching species, the middle half falls between "
                f"**{low:g} and {high:g}** Speed points (shaded band). The dashed line marks their "
                f"median of **{median:g}**."
            )
    st.altair_chart(comparison_chart(rows, selected, pokemon, quartiles), width="stretch", theme=None)
    symbols = f"The teal diamond marks {selections[0].title()}"
    if len(selections) == 2:
        symbols += f" and the orange triangle marks {selections[1].title()}"
        if selected["weight_kg"].nunique() == 1 and selected["speed"].nunique() == 1:
            symbols += ". Both symbols share the same position"
    st.caption(
        f"{symbols}. Each blue-grey dot is one matching species. Equal distances along the weight axis "
        "represent equal ratios. Species with the same weight and Speed can overlap."
    )
    credit_chart(comparison_chart)
    with st.expander("Read matching species as a table"):
        view = rows.sort_values(["speed", "identifier"], ascending=[False, True])
        st.dataframe(view[["identifier", "generation", "type_1", "weight_kg", "speed"]], hide_index=True,
                     column_config={"identifier": "Species", "generation": "Generation", "type_1": "Primary type",
                                    "weight_kg": "Weight (kg)", "speed": "Base Speed"})


def show_family(pokemon, pairs):
    st.header("Follow an evolution family")
    st.write("Pick a family, then click an evolved species in its tree or choose a direct evolution below.")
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
    st.caption(
        "Each line connects two adjacent stages. Branches from the same species are separate options. "
        "The number beside each evolved species is its Speed change from the preceding stage. "
        "A branch takes its color from the evolved species’ primary type. Hover over a node for its type, "
        "weight and Speed. The highlighted route ends at the ring around the selected species."
    )
    credit_chart(family_tree)
    edge = by_child.loc[child_id]
    st.subheader(choices[child_id])
    weight_col, speed_col = st.columns(2)
    weight_col.metric("Weight · before → after", f"{edge.parent_weight_kg:g} → {edge.child_weight_kg:g} kg",
                      f"{edge.weight_change_kg:+g} kg", delta_arrow="off", delta_color="off", border=True)
    speed_col.metric("Base Speed · before → after", f"{edge.parent_speed:g} → {edge.child_speed:g} points",
                     f"{edge.speed_change:+g} points", delta_arrow="off", delta_color="off", border=True)
    st.subheader("How the six base stats change")
    specimens = pokemon.set_index("species_id")
    parent, child = specimens.loc[edge.parent_id], specimens.loc[child_id]
    with st.container(horizontal_alignment="center"):
        st.altair_chart(stat_profile(parent, child), width="content", theme=None)
    st.caption(
        "Read each spoke outward in steps of 50 points. The earlier species has a dashed teal line "
        "with diamond markers. The evolved species has a solid orange line with triangle markers. "
        "The two numbers beside each spoke give their scores in that order."
    )
    credit_chart(stat_profile)
    with st.expander("Read the six base stats as a table"):
        fields = ["hp", "attack", "defense", "special-attack", "special-defense", "speed"]
        stats = pd.DataFrame({
            "Base stat": ["HP", "Attack", "Defense", "Special Attack", "Special Defense", "Speed"],
            parent.identifier.title(): parent[fields].to_list(),
            child.identifier.title(): child[fields].to_list(),
            "Change (points)": (child[fields] - parent[fields]).to_list(),
        })
        st.table(stats, hide_index=True)
    with st.expander("Read every direct link in this family"):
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
    st.write(
        f"The CSV contains {len(pokemon):,} species in National Pokédex order. "
        "Explore filters apply only to the Explore tab."
    )
    st.dataframe(pokemon.drop(columns="band"), hide_index=True)
    st.download_button("Download all species (CSV)", DATA_FILE.read_bytes(), file_name=DATA_FILE.name,
                       mime="text/csv", type="primary")
    st.download_button(
        "Download the PokéAPI license", LICENSE_FILE.read_bytes(), file_name=LICENSE_FILE.name, mime="text/markdown"
    )
    st.markdown("""
**Reading the columns**

- `species_id` identifies the species. `id` and `identifier` are the PokéAPI ID and name for its default form.
- `generation` is the numbered generation in which the species appeared. `type_1` and `type_2` are its primary and secondary types. A blank `type_2` means it has one type.
- `hp`, `attack`, `defense`, `special-attack`, `special-defense` and `speed` are base stat points. `total` adds the six stats.
- `height_m` is height in metres. `weight_kg` is weight in kilograms.
""")
    st.header("The direct evolution table")
    st.write(
        f"Each of the **{len(pairs):,} rows** connects an earlier species to its immediate evolution. "
        f"The table covers **{pairs['chain_id'].nunique():,} families** with at least one link. "
        "Parents appear once per branch. Expand the table to inspect every link."
    )
    with st.expander("View all direct evolutions"):
        st.dataframe(pairs, hide_index=True)
    st.download_button("Download direct evolutions (CSV)", EVOLUTION_FILE.read_bytes(),
                       file_name=EVOLUTION_FILE.name, mime="text/csv")
    st.write(
        "`chain_id` identifies the family. `parent_id` and `child_id` match `species_id` in the species table. "
        "Each endpoint has a name, generation of introduction, weight in kg and base Speed in points. "
        "`weight_change_kg` and `speed_change` are the child’s value minus the parent’s."
    )


def show_about(pokemon, pairs):
    heavier = pairs.loc[pairs["child_weight_kg"] > pairs["parent_weight_kg"]]
    faster = (heavier["child_speed"] > heavier["parent_speed"]).sum()
    st.header("What the data show")
    st.write(
        f"Of **{len(heavier)}** direct evolutions that gain weight, **{faster}** also gain base Speed "
        f"(**{faster / len(heavier):.1%}**). Each branch counts once. These game statistics describe "
        "default forms. Regional forms can have different stats, and weight alone cannot predict Speed."
    )
    st.subheader("How we checked")
    stats = pokemon.set_index("identifier")["speed"]
    before, after = stats.loc["eevee"], stats.loc["jolteon"]
    st.write(
        "We counted the links again from the parent and child measurements in `evolution_pairs.csv`. "
        f"For a spot check, `pokemon_tidy.csv` gives Eevee **{before:g}** Speed and Jolteon **{after:g}** "
        f"(**{after - before:+g}**). In Explore, select Eevee → Jolteon to see those same values, or "
        "download both CSVs from Data."
    )
    st.subheader("Where the measurements come from")
    st.markdown(
        "PokéAPI supplies the game values and identifies each species’ immediate predecessor. "
        "The charts use Part 1’s exports. [Live PokéAPI CSV directory]"
        "(https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv) · "
        f"[Source snapshot for the bundled exports]({SNAPSHOT}) · "
        "[PokéAPI field definitions](https://pokeapi.co/docs/v2#pokemon)"
    )
    st.caption(
        "PokéAPI, © 2013–2023 Paul Hallett and PokéAPI contributors, BSD 3-Clause. Pokémon and Pokémon "
        "character names are trademarks of Nintendo. The Data tab includes the license. The project’s "
        "AI-use disclosure is in the repository file LLM_USAGE.md."
    )


st.set_page_config(page_title="Do heavier evolutions slow down?", layout="centered")
st.html(APP_DIR / "style.css")
with st.container(key="project_heading"):
    st.title("When Pokémon evolve and get heavier, do they slow down?")
    st.caption(f"By {PROJECT_TEAM}")

chart_source = st.query_params.get("chart_source")
if chart_source:
    visualizations = {
        "story_chart": ("Median base Speed by weight band", story_chart),
        "family_tree": ("The evolution family tree", family_tree),
        "stat_profile": ("The six base stats before and after evolution", stat_profile),
        "comparison_chart": ("Weight and Speed across species", comparison_chart),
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
story, explore, data, about = st.tabs(["The Story", "Explore", "Data", "About"], key="project_tabs")
with story:
    show_story(pokemon, evolution_pairs)
with explore:
    show_explore(pokemon, evolution_pairs)
with data:
    show_data(pokemon, evolution_pairs)
with about:
    show_about(pokemon, evolution_pairs)
