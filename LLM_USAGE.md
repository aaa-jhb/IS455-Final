# Part 3 LLM use log

**Project team** — Haibo Jin, Weijun Zhang, and Falcon.

We chose Streamlit, kept the colored backgrounds after trying a white version, and supplied the revised app with the Eevee → Jolteon and Onix → Steelix cards. We also wanted people to be able to read the bars using a keyboard.

Claude Code helped with the first draft. The entries below use representative English prompts and the code OpenAI Codex (GPT-6) suggested. Codex checked the results against the app and its two CSV files on December 4, 2026.

## 1. The percentage on Findings

I’m building the headline for our Streamlit Findings page: “When Pokémon get heavier at evolution, do they usually get faster?” My `pairs` DataFrame has one row per direct evolution, with `weight_change_kg` and `speed_change` measured from parent to child. Should the percentage use all 484 rows or only the rows where weight went up? Could you give me the Python for the percentage and the three counts underneath it? Our `stat_row` helper takes a list of (number, label, color) tuples.

**Codex.** The question starts with evolutions that gained weight, so filter on positive weight change first. Within that group, count which ones gained, kept or lost Speed.

```python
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
```

The four cards in `show_story` use this calculation. Recounting from the before-and-after measurements gave 467 heavier links. Of those, 395 got faster (**84.6%**), 26 kept the same Speed and 46 slowed down.

## 2. Speed changes on the scatterplot

I want readers to compare all 484 direct evolutions in one Altair scatterplot. For each row in `pairs` I have the two names, the parent and child weights in kg, and `speed_change` in points. Jolteon and Steelix both get heavier, but only Jolteon gets faster. Could you give me the chart code so both changes are easy to see, including when Speed stays the same? The two names should appear on hover, and a reader should be able to tell the outcomes apart without telling red from green.

**Codex.** Give the three outcomes different shapes. Plot the weight ratio on a log scale and the Speed change in points. Lines at 1× weight and 0 Speed change give each point a reference.

```python
data = pairs.assign(
    ratio=pairs["child_weight_kg"] / pairs["parent_weight_kg"],
    link=pairs["parent_name"].str.title() + " → " + pairs["child_name"].str.title(),
    outcome=pd.cut(pairs["speed_change"], [-1000, -0.5, 0.5, 1000],
                   labels=["Slower", "Same Speed", "Faster"]),
)
outcomes = ["Faster", "Same Speed", "Slower"]
dots = alt.Chart(data).mark_point(filled=True).encode(
    x=alt.X("ratio:Q", title="Weight after ÷ weight before", scale=alt.Scale(type="log")),
    y=alt.Y("speed_change:Q", title="Speed change (points)"),
    color=alt.Color("outcome:N", scale=alt.Scale(domain=outcomes, range=["#0E7A52", "#6B6576", "#C0182F"])),
    shape=alt.Shape("outcome:N", scale=alt.Scale(domain=outcomes, range=["triangle-up", "circle", "triangle-down"])),
    tooltip=["link:N", "speed_change:Q"],
)
guides = alt.Chart(alt.Data(values=[{"ratio": 1, "speed_change": 0}])).mark_rule(strokeDash=[4, 4])
chart = alt.layer(guides.encode(x="ratio:Q"), guides.encode(y="speed_change:Q"), dots)
```

In `quadrant_chart`, the same two evolutions shown on the cards land on opposite sides of the horizontal line. Eevee → Jolteon is an upward triangle at **3.77×, +75**. Onix → Steelix is a downward triangle at **1.90×, −40**. This plot includes all 484 links.

## 3. Reading the weight-band bars by keyboard

I already have a Matplotlib bar chart in Streamlit with one bar per weight band. `summary["Median Speed"]` holds the four values in band order, `BAND_LABELS` holds their labels, and I’d like to keep our four colors on the cream background. How do I use MAIDR so a reader can tab to the chart and use the arrow keys to read each band and its exact median? Could you show where the MAIDR import and render call belong, using the bundled runtime so the chart doesn’t need a CDN?

**Codex.** Import MAIDR before drawing the bars so it captures their labels and heights. Pass the Matplotlib figure to `render_maidr`. Setting `tab_index=0` puts the chart frame in the page’s tab order.

```python
from maidr.widget.streamlit import render_maidr
from matplotlib.figure import Figure

medians = summary["Median Speed"]
figure = Figure(figsize=(6.0, 3.3), layout="constrained", facecolor=PAPER)
ax = figure.subplots()
ax.set_facecolor(PAPER)
bars = ax.bar(BAND_LABELS, medians, width=0.60, color=BAND_COLORS, zorder=2)
ax.bar_label(bars, labels=[f"{speed:g}" for speed in medians], padding=5)
ax.set(title="Median base Speed by weight band", xlabel="Weight band (kg)",
       ylabel="Median base Speed (points)")
render_maidr(figure, use_cdn=False, width=596, height="content", tab_index=0)
```

In the browser, the first two Right Arrow presses produced the readouts **under 10 kg, 51.5** and **10 to under 30 kg, 65**. The two remaining medians in the chart data matched the table: **76** from 30 to under 100 kg and **65.5** at 100 kg and above. In Findings, `show_story` uses the same renderer for the horizontal type chart.

## 4. Getting the evolved form’s type

I’m making the Findings bar chart for average Speed change by the evolved Pokémon’s primary type. Each row in `data/evolution_pairs.csv` is one evolution. It has `parent_id`, `child_id` and `speed_change`. My other file, `data/pokemon_tidy.csv`, has one row per species and includes `species_id` and `type_1`. This is the whole script that fails with Python 3.12.14 and pandas 3.1.1:

```python
import pandas as pd

pairs = pd.read_csv("data/evolution_pairs.csv")
mean_speed_change = pairs.groupby("type_1")["speed_change"].mean()
```

I ran this from the folder containing `data/`. The full traceback below shows file paths relative to that folder.

```text
Traceback (most recent call last):
  File "type_chart.py", line 4, in <module>
    mean_speed_change = pairs.groupby("type_1")["speed_change"].mean()
                        ^^^^^^^^^^^^^^^^^^^^^^^
  File ".venv/lib/python3.12/site-packages/pandas/util/_decorators.py", line 335, in wrapper
    return func(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^
  File ".venv/lib/python3.12/site-packages/pandas/core/frame.py", line 13788, in groupby
    return DataFrameGroupBy(
           ^^^^^^^^^^^^^^^^^
  File ".venv/lib/python3.12/site-packages/pandas/core/groupby/groupby.py", line 849, in __init__
    grouper, exclusions, obj = get_grouper(
                               ^^^^^^^^^^^^
  File ".venv/lib/python3.12/site-packages/pandas/core/groupby/grouper.py", line 925, in get_grouper
    raise KeyError(gpr)
KeyError: 'type_1'
```

Which ID should I join on so Eevee → Jolteon contributes its +75 to Electric? Could you show the corrected code to calculate each type’s mean and number of links, keep types with at least ten links, and check that the join didn’t lose or duplicate any of the 484 evolution records?

**Codex.** The exception occurs at `groupby("type_1")` because `pairs` contains evolution measurements and IDs. The primary type lives in the species table. Match `child_id` to `species_id` so each link receives the evolved form’s type. Count and average the links before applying the ten-link cutoff. Here is the function used by the app and a check you can run with the two CSVs.

```python
import pandas as pd

MIN_TYPE_LINKS = 10


def type_summary(pokemon, pairs):
    types = pairs.merge(pokemon[["species_id", "type_1"]], left_on="child_id", right_on="species_id")
    summary = types.groupby("type_1")["speed_change"].agg(mean_change="mean", links="size").reset_index()
    summary = summary.rename(columns={"type_1": "type"})
    summary = summary.loc[summary["links"] >= MIN_TYPE_LINKS]
    return summary.sort_values("mean_change", ascending=False).reset_index(drop=True)


pokemon = pd.read_csv("data/pokemon_tidy.csv")
pairs = pd.read_csv("data/evolution_pairs.csv")
tags = pokemon[["species_id", "type_1"]]
matched = pairs.merge(tags, left_on="child_id", right_on="species_id", validate="many_to_one")
assert len(matched) == len(pairs) == 484
assert matched["type_1"].notna().all()

summary = type_summary(pokemon, pairs)
print(summary.loc[summary["type"].isin(["electric", "steel"])].round({"mean_change": 1}).to_string(index=False))
```

The check matched all **484** links. The chart includes Electric (**+25.0** points, **23** links) and Steel (**+11.8**, **16**). Eevee → Jolteon matched Electric. Flying had **3** links before filtering.

## 5. Picking a branch in Eevee’s tree

In the Explore tab of our Streamlit app, the direct-evolution dropdown starts at Jolteon (child ID 135). Clicking Vaporeon (134) in Eevee’s tree should switch the dropdown and the Speed card together. I can reproduce the problem with this entire script using a button in place of the tree. I’m using Python 3.12.14 and Streamlit 1.67.0.

```python
import streamlit as st

st.selectbox("Direct evolution", [135, 134], key="evolution_child")
if st.button("Pick Vaporeon"):
    st.session_state["evolution_child"] = 134
```

The dropdown initially shows 135. Clicking **Pick Vaporeon** produced this console error. File paths are shown relative to the folder containing the example script.

```text
2026-12-04 09:01:34.281 Uncaught app execution
Traceback (most recent call last):
  File ".venv/lib/python3.12/site-packages/streamlit/runtime/scriptrunner/exec_code.py", line 136, in exec_func_with_error_handling
    result = func()
             ^^^^^^
  File ".venv/lib/python3.12/site-packages/streamlit/runtime/scriptrunner/script_runner.py", line 936, in code_to_exec
    exec(code, module.__dict__)  # noqa: S102
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "reproduce_tree_selection.py", line 5, in <module>
    st.session_state["evolution_child"] = 134
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File ".venv/lib/python3.12/site-packages/streamlit/runtime/metrics_util.py", line 732, in wrapped_func
    result = non_optional_func(*args, **kwargs)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File ".venv/lib/python3.12/site-packages/streamlit/runtime/state/session_state_proxy.py", line 162, in __setitem__
    get_session_state()[key] = value
    ~~~~~~~~~~~~~~~~~~~^^^^^
  File ".venv/lib/python3.12/site-packages/streamlit/runtime/state/safe_session_state.py", line 128, in __setitem__
    self._state[key] = value
    ~~~~~~~~~~~^^^^^
  File ".venv/lib/python3.12/site-packages/streamlit/runtime/state/session_state.py", line 846, in __setitem__
    raise StreamlitWidgetAlreadyInstantiatedError(user_key)
streamlit.errors.StreamlitWidgetAlreadyInstantiatedError: `st.session_state['evolution_child']` cannot be modified after the widget with that key is instantiated. Assign `st.session_state['evolution_child']` before creating the widget, or update it from an `on_change` or `on_click` callback, which runs before the widget is instantiated. If this is a read-only session state key (buttons, file and media inputs, `st.data_editor`, forms, chart or `ButtonColumn` selections), store the value under a different session state key.
```

In the real app the dropdown key is `evolution_child`. The Altair tree reports `child_id` in the `edge_pick` selection, and `choices` contains the allowed child IDs for the current family. Why does the assignment fail after I click? Could you show the corrected button example and how to wire the actual chart callback so a click selects 134, the Speed card changes to 55 → 65, and I can still pick a different branch from the dropdown?

**Codex.** On the click rerun, Streamlit has already created the dropdown by the time it reaches the assignment in the `if` block. Pass the function to the button’s `on_click` callback. The callback sets the child ID before the next run creates the dropdown.

```python
import streamlit as st


def select_vaporeon():
    st.session_state["evolution_child"] = 134


st.selectbox("Direct evolution", [135, 134], key="evolution_child")
st.button("Pick Vaporeon", on_click=select_vaporeon)
```

For the tree, use `on_select` on the chart. Inside `show_family`, `chart_key` identifies this family’s chart and `child_id` is the current dropdown selection. Read the selected mark’s `child_id` in the callback and check it against `choices` before updating the same dropdown key.

```python
chart_key = f"evolution_tree_{chain_id}"

def select_tree_edge():
    picked = st.session_state[chart_key]["selection"]["edge_pick"]
    if picked:
        clicked = picked[0].get("child_id")
        if clicked in choices:
            st.session_state["evolution_child"] = clicked

st.altair_chart(family_tree(links, child_id, pokemon), width="stretch", theme=None,
                key=chart_key, on_select=select_tree_edge, selection_mode="edge_pick")
```

The button test switched **135 → 134** without an exception. In the app test, selecting Vaporeon through the chart changed the Speed card from **55 → 130 (+75)** to **55 → 65 (+10)**. Selecting Sylveon (700) from the dropdown afterward updated it again to **+5**.

## 6. Eevee and Jolteon on the radar chart

I’m drawing a six-stat radar chart for one Pokémon and its evolved form. In my Altair code, `scores` has the two sets of spoke coordinates, `names` lists parent then child, and `axis` has the text for the before-and-after values. On Eevee → Jolteon, readers lose track of whose line they’re following when the profiles cross. Could you give me the encodings for two distinguishable lines and marker shapes, and show how to put both numbers on each spoke so no hover is needed?

**Codex.** Draw the parent with a dashed teal line and diamonds, and the child with a solid orange line and triangles. Put both values on each spoke. Here `names` lists the parent first and `scores` holds their coordinates.

```python
colors = alt.Scale(domain=names, range=["#006D77", "#A7441A"])
area = scores.mark_line(interpolate="linear-closed", fillOpacity=0.085, strokeWidth=2.2).encode(
    color=alt.Color("species:N", scale=colors), fill=alt.Fill("species:N", scale=colors),
    detail="species:N", order="order:Q",
    strokeDash=alt.StrokeDash("species:N", scale=alt.Scale(domain=names, range=[[5, 3], [1, 0]])),
)
points = scores.mark_point(size=58, filled=True, stroke="#F8FAF5", strokeWidth=1).encode(
    color=alt.Color("species:N", scale=colors),
    shape=alt.Shape("species:N", scale=alt.Scale(domain=names, range=["diamond", "triangle-up"])),
)
numbers = axis.mark_text(dy=9, color="#49616A", fontSize=10).encode(x=x, y=y, text="scores:N")
```

In `stat_profile`, Eevee → Jolteon’s Speed spoke reads **55 → 130**. The table below the chart shows the same two values and a change of **+75**.

## 7. Two species at the same coordinates

In Species comparison, `base` plots weight in kg on x and base Speed on y. `focus` holds the selected rows with `name`, `weight_kg` and `speed`. I selected Pikachu first and Brambleghast second. Both are 6 kg and 90 Speed, and the second mark covers the first. Can you give me Altair code that keeps their exact coordinates and lets me see both selections? The same code needs to work when there’s only one match or when the two positions differ.

**Codex.** Draw a large diamond first and a smaller triangle on top when the coordinates match. Keep the same x and y for both. Here `focus` holds the selected rows and `base` supplies the axes.

```python
names = focus["name"].tolist()
overlap = len(focus) == 2 and focus.duplicated(["weight_kg", "speed"]).any()
focus["area"] = ([880, 145] if overlap else [290, 245])[:len(focus)]
highlighted = base.mark_point(filled=True, stroke=PAPER, strokeWidth=1.8).encode(
    color=alt.Color("name:N", scale=alt.Scale(domain=names, range=list(ENDPOINT_COLORS[:len(names)]))),
    shape=alt.Shape("name:N", scale=alt.Scale(domain=names, range=["diamond", "triangle-up"][:len(names)])),
    size=alt.Size("area:Q", scale=None, legend=None),
    order=alt.Order("area:Q", sort="descending"),
).properties(data=focus)
```

With Pikachu selected first in `comparison_chart`, the teal diamond remains visible around Brambleghast’s orange triangle. Both still sit at **6 kg, 90 Speed**.
