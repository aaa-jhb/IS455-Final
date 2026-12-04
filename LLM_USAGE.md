## AI-use disclosure

**Project team:** Haibo Jin, Weijun Zhang, and Falcon.

The project began with a Claude Code draft. OpenAI Codex (GPT-6) wrote the Streamlit implementation, charts, article and automated checks. The group chose Streamlit and asked to keep the colored backgrounds. The following questions were put to Codex in English on December 3, 2026 (Pacific time) while checking the working app.

### 1. How does a tree click update the selected evolution?

If I click Jolteon and then Vaporeon on Eevee’s tree, how should the app keep the stat card and the dropdown on the same evolution? What should I see for each branch?

**Codex**

Use the selected child’s ID as the value of the **Direct evolution** dropdown. Inside the tree’s selection callback, copy the clicked ID into the same `evolution_child` key:

```python
picked = st.session_state[chart_key]["selection"]["edge_pick"]
if picked:
    clicked = picked[0].get("child_id")
    if clicked in choices:
        st.session_state["evolution_child"] = clicked
```

On rerun, `edge = by_child.loc[child_id]` retrieves the row for the dropdown selection. Clicking **Jolteon** should select **Eevee → Jolteon** and show **55 → 130 Speed (+75)**. Clicking **Vaporeon** should move the ring to Vaporeon, change the dropdown to **Eevee → Vaporeon**, and show **55 → 65 (+10)**.

**What was checked.** `show_family` uses that callback in the chart. Streamlit AppTest started at Jolteon (ID 135), sent the tree-selection event for Vaporeon (ID 134), and checked that the dropdown and the Speed card both switched to Vaporeon. The card changed from +75 to +10.

### 2. How can readers distinguish the two radar profiles?

I want to keep the colored backgrounds. How can readers tell the parent and child apart on the radar chart if they can’t rely on color or hover?

**Codex**

Keep the pale background. Give the parent a **dashed line with diamond markers** and the child a **solid line with upward triangles**. On the Speed spoke for Eevee → Jolteon, print **55 → 130** and explain in the caption that the parent’s value comes first. A reader can get both numbers without distinguishing teal from orange. Under **Read the six base stats as a table**, use the species names as column headings and include **Change (points)**. The Speed row should read **Eevee 55, Jolteon 130, change +75**.

**What was checked.** In `stat_profile`, the parent and child use different line patterns and markers on the pale background. The label prints both numbers on each spoke. With Jolteon selected, the chart specification contains `55 → 130` on the Speed spoke, and the six-stat table gives the Speed change as +75. With Vaporeon selected, the chart’s Speed label reads `55 → 65`.

### 3. How can we validate the headline and both Eevee branches?

How can I validate the claim about heavier evolutions and check the numbers on both Eevee branches against the two CSVs? Could you show me a short check I can run?

**Codex**

Run this from the folder containing `app.py`. First match each evolution’s endpoints to the species table by ID. Then count links where the child is both heavier and faster. The denominator is the number of links where the child is heavier. For Eevee, look up each child by name so you check the two branches separately.

```python
import pandas as pd

species = pd.read_csv("data/pokemon_tidy.csv").set_index("species_id")
links = pd.read_csv("data/evolution_pairs.csv")
assert species.index.is_unique and links["child_id"].is_unique
for role in ("parent", "child"):
    ids = links[f"{role}_id"]
    for field, column in [("name", "identifier"), ("weight_kg", "weight_kg"), ("speed", "speed")]:
        assert ids.map(species[column]).eq(links[f"{role}_{field}"]).all(), (role, field)

heavier = links["child_weight_kg"] > links["parent_weight_kg"]
faster = links["child_speed"] > links["parent_speed"]
n, total = (heavier & faster).sum(), heavier.sum()
assert (n, total) == (395, 467)
print(f"Heavier and faster: {n}/{total} ({n / total:.1%})")

branches = links.loc[links["parent_name"].eq("eevee")].set_index("child_name")
for name, expected_speed in [("jolteon", 130), ("vaporeon", 65)]:
    row = branches.loc[name]
    assert (row.parent_speed, row.child_speed) == (55, expected_speed)
    print(f"Eevee → {name.title()}: {row.parent_speed} → {row.child_speed} Speed "
          f"({row.child_speed - row.parent_speed:+d})")
```

I ran this with the two CSVs bundled with the app. It printed:

```text
Heavier and faster: 395/467 (84.6%)
Eevee → Jolteon: 55 → 130 Speed (+75)
Eevee → Vaporeon: 55 → 65 Speed (+10)
```

The CSV check verifies the headline from the parent and child measurements. The Streamlit test separately verifies that changing the selection displays the corresponding measurements in the app.
