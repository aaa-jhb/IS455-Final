"""Charts for the family explorer. Input rows are direct links between default-form species."""

from collections import defaultdict
from math import ceil, cos, pi, sin

import altair as alt


NIGHT = "#172938"
LIGHT = "#F4F1DB"
TYPE_COLORS = {
    "normal": "#D6C8A9", "fire": "#FB9975", "water": "#73C8F4", "electric": "#F8D561",
    "grass": "#AED879", "ice": "#87DAD1", "fighting": "#E89E82", "poison": "#D5A0E1",
    "ground": "#D5AE78", "flying": "#ADBAF2", "psychic": "#F09BBF", "bug": "#BDD46C",
    "rock": "#C8BC87", "ghost": "#B6A9EC", "dragon": "#9CAFFD", "dark": "#C0ADBB",
    "steel": "#B1CAD5", "fairy": "#F2B8D9",
}
STAT_AXES = (("hp", "HP"), ("attack", "Attack"), ("defense", "Defense"),
             ("speed", "Speed"), ("special-defense", "Sp. Def."), ("special-attack", "Sp. Atk."))


def family_tree(links, selected_child_id, pokemon):
    """Lay out a rooted family by generation depth and number of descendant leaves."""
    children = defaultdict(list)
    parent_of = {}
    speed_change = {}
    for link in links.sort_values("child_id").itertuples(index=False):
        children[link.parent_id].append(link.child_id)
        parent_of[link.child_id] = link.parent_id
        speed_change[link.child_id] = link.speed_change
    root, = set(children) - set(parent_of)
    positions = {}
    leaves = []

    def place(species_id, depth):
        branches = children.get(species_id, [])
        if branches:
            child_positions = [place(child, depth + 1) for child in branches]
            row = (child_positions[0] + child_positions[-1]) / 2
        else:
            row = len(leaves)
            leaves.append(species_id)
        positions[species_id] = depth, row
        return row

    place(root, 0)
    last_row = len(leaves) - 1
    max_depth = max(depth for depth, _ in positions.values())
    ancestry = set()
    cursor = int(selected_child_id)
    while cursor in parent_of:
        ancestry.add(cursor)
        cursor = parent_of[cursor]

    species = pokemon.set_index("species_id")
    nodes, paths = [], []
    for species_id, (depth, row) in positions.items():
        record = species.loc[species_id]
        color = TYPE_COLORS[record.type_1]
        name = record.identifier.title()
        # A default-form suffix can make a three-stage label span several columns.
        short_name = name if len(name) <= 14 else record.identifier.split("-")[0].title()
        delta = speed_change.get(species_id)
        nodes.append({
            "child_id": int(species_id), "x": depth, "y": row, "label": short_name, "name": name,
            "type": record.type_1.title(), "tint": color, "weight": float(record.weight_kg),
            "speed": int(record.speed), "speed_delta": "Family root" if delta is None else f"{delta:+d} points",
            "change_label": f"{delta:+d}" if delta else "0",
            "root": species_id == root, "selected": species_id == selected_child_id,
        })
        if species_id in parent_of:
            px, py = positions[parent_of[species_id]]
            # Separate curves at their source while keeping their endpoints on the nodes.
            for order, (x, y) in enumerate(((px, py), (px + 0.24, py), (depth - 0.24, row), (depth, row))):
                paths.append({"id": species_id, "x": x, "y": y, "order": order, "tint": color,
                              "on_path": species_id in ancestry})

    x = alt.X("x:Q", scale=alt.Scale(domain=[-0.31, max_depth + 0.48], nice=False, zero=False), axis=None)
    y = alt.Y("y:Q", scale=alt.Scale(domain=[last_row + 0.62, -0.63], nice=False, zero=False), axis=None)
    tree = alt.Chart(alt.Data(values=nodes)).encode(x=x, y=y)
    branches = alt.Chart(alt.Data(values=paths)).mark_line(interpolate="monotone").encode(
        x=x, y=y, detail="id:N", order="order:Q", color=alt.Color("tint:N", scale=None, legend=None),
        opacity=alt.condition("datum.on_path", alt.value(1), alt.value(0.48)),
        strokeWidth=alt.condition("datum.on_path", alt.value(3.4), alt.value(1.6)),
    )
    tips = [alt.Tooltip("name:N", title="Default form"), alt.Tooltip("type:N", title="Primary type"),
            alt.Tooltip("weight:Q", title="Weight (kg)"), alt.Tooltip("speed:Q", title="Base Speed"),
            alt.Tooltip("speed_delta:N", title="Change from parent")]
    selected = tree.transform_filter("datum.selected")
    halo = selected.mark_circle(size=650, color=LIGHT, opacity=0.16)
    ring = selected.mark_point(shape="circle", size=390, filled=False, stroke=LIGHT, strokeWidth=1.5)
    dots = tree.mark_circle(stroke=NIGHT, strokeWidth=1.5, size=180, opacity=1).encode(
        color=alt.Color("tint:N", scale=None, legend=None), tooltip=tips)
    labels = tree.mark_text(dy=17, fontSize=11, fontWeight="bold", color=LIGHT).encode(text="label:N", tooltip=tips)
    changes = tree.transform_filter("!datum.root").mark_text(
        dx=13, dy=-6, align="left", fontSize=11, fontWeight="bold",
    ).encode(text="change_label:N", color=alt.Color("tint:N", scale=None, legend=None), tooltip=tips)
    nodes_hit = tree.transform_filter("!datum.root").mark_circle(
        size=820, opacity=0, cursor="pointer"
    ).encode(tooltip=tips).properties(name="child_nodes")
    label_targets = tree.transform_filter("!datum.root").mark_text(
        dy=17, fontSize=11, fontWeight="bold", opacity=0, cursor="pointer",
    ).encode(text="label:N", tooltip=tips).properties(name="child_labels")
    pick = alt.selection_point(name="edge_pick", fields=["child_id"], toggle=False, clear=False,
                               on="@child_nodes_marks:click, @child_labels_marks:click")
    # Both node and label clicks carry the child's ID into the same Vega selection.
    title = alt.Title(f"{species.loc[root, 'identifier'].title()} evolution family",
                      subtitle="Base Speed change at each step (points)", anchor="start", color=LIGHT,
                      subtitleColor="#C7D5DB", font="Georgia", fontSize=16, offset=8)
    return (alt.layer(branches, halo, ring, dots, labels, changes, label_targets, nodes_hit).add_params(pick)
            .properties(height=max(155, 43 * len(leaves) + 72), background=NIGHT, padding={"left": 14, "top": 14, "right": 14, "bottom": 14}, title=title,
                        description="Direct evolution paths. Each line joins a parent to its immediate child. "
                                    "Node colors indicate primary type. The outlined child is selected.")
            .configure_view(stroke=None))


def stat_profile(parent_series, child_series):
    """Six base stats on a shared radial scale, with the plotted scores on each spoke."""
    first, second = parent_series.identifier.title(), child_series.identifier.title()
    maximum = max(int(s[key]) for key, _ in STAT_AXES for s in (parent_series, child_series))
    limit = max(100, 50 * ceil(maximum / 50))
    axes, grid, profiles = [], [], []
    for index, (key, label) in enumerate(STAT_AXES):
        angle = pi / 2 - index * pi / 3
        dx, dy = cos(angle), sin(angle)
        old, new = int(parent_series[key]), int(child_series[key])
        axes.append({"x": 1.18 * dx, "y": 1.23 * dy, "end_x": dx, "end_y": dy, "stat": label,
                     "scores": f"{old} → {new}", "zero": 0})
        for tick in range(50, limit + 1, 50):
            grid.append({"x": (tick / limit) * dx, "y": (tick / limit) * dy,
                         "ring": tick, "order": index})
        for name, score in ((first, old), (second, new)):
            profiles.append({"x": dx * score / limit, "y": dy * score / limit, "order": index,
                             "species": name, "stat": label, "score": score})

    def coord(channel, field):
        return channel(field + ":Q", axis=None, scale=alt.Scale(domain=[-1.48, 1.48], nice=False))

    x = coord(alt.X, "x")
    y = coord(alt.Y, "y")
    rings = alt.Chart(alt.Data(values=grid)).mark_line(
        interpolate="linear-closed", color="#C6D4D2", strokeWidth=1,
    ).encode(x=x, y=y, detail="ring:N", order="order:Q")
    axis = alt.Chart(alt.Data(values=axes))
    spokes = axis.mark_rule(color="#D1DCD9").encode(
        x=coord(alt.X, "zero"), y=coord(alt.Y, "zero"), x2="end_x:Q", y2="end_y:Q")
    names = [first, second]
    colors = alt.Scale(domain=names, range=["#006D77", "#A7441A"])
    scores = alt.Chart(alt.Data(values=profiles)).encode(x=x, y=y)
    legend = alt.Legend(title=None, orient="bottom", columns=1, symbolSize=110)
    shared = dict(color=alt.Color("species:N", scale=colors, legend=legend), detail="species:N", order="order:Q")
    area = scores.mark_line(interpolate="linear-closed", fillOpacity=0.085, strokeWidth=2.2).encode(
        fill=alt.Fill("species:N", scale=colors, legend=legend),
        strokeDash=alt.StrokeDash("species:N", scale=alt.Scale(domain=names, range=[[5, 3], [1, 0]]), legend=legend),
        **shared)
    points = scores.mark_point(size=58, filled=True, stroke="#F8FAF5", strokeWidth=1).encode(
        color=alt.Color("species:N", scale=colors, legend=legend),
        shape=alt.Shape("species:N", scale=alt.Scale(domain=names, range=["diamond", "triangle-up"]), legend=legend),
        tooltip=["species:N", "stat:N", alt.Tooltip("score:Q", title="Base stat points")],
    )
    labels = axis.mark_text(dy=-5, color="#243F49", fontSize=11, fontWeight="bold").encode(x=x, y=y, text="stat:N")
    numbers = axis.mark_text(dy=9, color="#49616A", fontSize=10).encode(x=x, y=y, text="scores:N")
    return (alt.layer(rings, spokes, area, points, labels, numbers)
            .properties(height=296, width=300, padding={"left": 8, "top": 8, "right": 8, "bottom": 8}, background="#F8FAF5",
                        description=f"Six base stats for {first} and {second}. Each concentric ring is 50 points. "
                                    f"The outer ring is {limit} points. Labels show parent followed by child.")
            .configure_legend(labelColor="#243F49", labelFontSize=11, labelLimit=240)
            .configure_view(stroke=None))
