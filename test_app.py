"""Check the public article, its charts and the data behind them."""

import ast
import json
import unittest
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
import pyarrow as pa
from streamlit.testing.v1 import AppTest


APP_DIR = Path(__file__).resolve().parent


class PublicAppTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(APP_DIR / "app.py", default_timeout=60).run()
        self.assertFalse(self.app.exception)

    def assert_explore_chart(self, selections, quartiles=None, overlap=False):
        chart = self.app.tabs[1].get("vega_lite_chart")[0]
        spec = json.loads(chart.proto.spec)
        self.assertEqual(spec["background"], "#FBF6EC")
        layers = spec["layer"]
        if quartiles:
            shade, cloud, median, highlights = layers
            self.assertEqual(shade["mark"]["type"], "rect")
            self.assertEqual(median["mark"]["type"], "rule")
            self.assertTrue(median["mark"]["strokeDash"])
            self.assertEqual([
                shade["encoding"]["y"]["datum"], median["encoding"]["y"]["datum"],
                shade["encoding"]["y2"]["datum"],
            ], quartiles)
        else:
            cloud, highlights = layers
        self.assertEqual(cloud["mark"], {"type": "circle", "color": "#56677A", "size": 33, "opacity": 0.75})
        self.assertNotIn("color", cloud["encoding"])
        self.assertIn("band", [field["field"] for field in cloud["encoding"]["tooltip"]])
        names = [name.title() for name in selections]
        encoding = highlights["encoding"]
        for channel, values in (("color", ["#006D77", "#A7441A"]), ("shape", ["diamond", "triangle-up"])):
            self.assertEqual(encoding[channel]["field"], "name")
            self.assertEqual(encoding[channel]["scale"], {"domain": names, "range": values[:len(names)]})
            self.assertEqual(encoding[channel]["legend"]["orient"], "bottom")
        self.assertEqual(highlights["mark"]["stroke"], "#FBF6EC")
        self.assertEqual(encoding["order"], {"field": "area", "type": "quantitative", "sort": "descending"})
        focus_data = next(d for d in chart.proto.datasets if d.name == highlights["data"]["name"])
        focus = pa.ipc.open_stream(focus_data.data.data).read_all().to_pandas()
        self.assertEqual(focus["identifier"].tolist(), selections)
        self.assertEqual(focus["area"].tolist(), ([880, 145] if overlap else [290, 245])[:len(names)])
        for _, specimen in focus.iterrows():
            self.assertIn(specimen["name"], specimen["description"])
            self.assertIn(f"base Speed {specimen['speed']:g} points", specimen["description"])

    def hero(self):
        return next(e.proto.body for e in self.app.get("html") if 'class="hero"' in e.proto.body)

    def explore_text(self):
        return " ".join(item.value for item in self.app.tabs[1].markdown)

    def set_mode(self, name):
        self.app.radio(key="explore_mode").set_value(name).run()
        self.assertFalse(self.app.exception)

    def set_filters(self, generation, primary, band):
        for control, value in zip(self.app.selectbox, (generation, primary, band)):
            control.select(value)
        self.app.run()
        self.assertFalse(self.app.exception)

    def test_story_and_full_dataset(self):
        self.assertEqual([tab.label for tab in self.app.tabs], ["Findings", "Explore", "Data", "About"])
        self.assertIn("When Pokémon evolve and get heavier, do they slow down?", self.hero())
        story, _, data, _ = self.app.tabs
        self.assertIn("its immediate evolution", story.markdown[0].value)
        self.assertTrue(any("click **Vaporeon**" in paragraph.value for paragraph in story.markdown))
        quadrants = story.table[0].value
        self.assertEqual(quadrants.set_index("Weight").loc["Heavier", ["Faster", "Same Speed", "Slower"]].tolist(),
                         [395, 26, 46])
        summary = story.table[1].value
        self.assertEqual(summary["Species"].tolist(), [284, 246, 317, 178])
        self.assertEqual(summary["Median Speed"].tolist(), [51.5, 65, 76, 65.5])
        self.assertEqual(len(story.get("iframe")), 2)
        type_markup = story.get("iframe")[1].proto.srcdoc
        type_svg = ElementTree.fromstring(type_markup[type_markup.rindex("<svg "):type_markup.rindex("</svg>") + 6])
        type_bars = json.loads(type_svg.attrib["maidr"])["subplots"][0][0]["layers"][0]
        self.assertEqual(type_bars["orientation"], "horz")
        self.assertEqual(type_bars["data"][-1]["y"], "Electric")
        self.assertAlmostEqual(type_bars["data"][-1]["x"], 24.957, places=3)
        frame = story.get("iframe")[0].proto
        self.assertEqual(frame.tab_index, 0)
        # MAIDR embeds the actual Matplotlib SVG after its bundled scripts.
        markup = frame.srcdoc
        svg = ElementTree.fromstring(markup[markup.rindex("<svg "):markup.rindex("</svg>") + 6])
        bars = json.loads(svg.attrib["maidr"])["subplots"][0][0]["layers"][0]
        self.assertEqual(bars["type"], "bar")
        self.assertEqual(bars["title"], "Median base Speed by weight band")
        self.assertEqual([d["y"] for d in bars["data"]], summary["Median Speed"].tolist())
        styles = [path.get("style") for path in svg.iter("{http://www.w3.org/2000/svg}path")]
        for color in ["#137c79", "#3265aa", "#ba532d", "#76539a"]:
            self.assertEqual(styles.count(f"fill: {color}"), 1)
        self.assertGreaterEqual(styles.count("fill: #fbf6ec"), 1)
        self.assertTrue(any("48.5 and 90" in text.value for text in story.markdown))
        self.assertIn("84.6%", story.header[0].value)
        self.assertIn("**467 of 484**", " ".join(m.value for m in story.markdown))
        self.assertTrue(any(all(f"**{value}**" in m.value for value in [395, 26, 46]) for m in story.markdown))
        expected = pd.read_csv(APP_DIR / "data" / "pokemon_tidy.csv")
        pd.testing.assert_frame_equal(data.dataframe[0].value, expected)
        expected_pairs = pd.read_csv(APP_DIR / "data" / "evolution_pairs.csv")
        pd.testing.assert_frame_equal(data.dataframe[1].value, expected_pairs)
        self.assertEqual(
            [button.label for button in data.get("download_button")],
            ["Download all species (CSV)", "Download the PokéAPI license", "Download direct evolutions (CSV)"],
        )

    def test_byline_and_chart_source_citations(self):
        record = (APP_DIR / "LLM_USAGE.md").read_text(encoding="utf-8")
        for author in ("Haibo Jin", "Weijun Zhang", "Falcon"):
            self.assertIn(f'<span class="author">{author}</span>', self.hero())
            self.assertIn(author, record)
        about = self.app.tabs[3]
        self.assertEqual(about.header[0].value, "What the data show")
        summary = about.markdown[0].value
        self.assertIn("**467**", summary)
        self.assertIn("**395**", summary)
        self.assertIn("**84.6%**", summary)
        self.assertIn("default forms", summary)
        check = about.markdown[1].value
        self.assertIn("Eevee **55** Speed and Jolteon **130** (**+75**)", check)
        self.assertIn("evolution_pairs.csv", check)
        self.assertIn("pokemon_tidy.csv", check)
        self.assertTrue(any("LLM_USAGE.md" in caption.value for caption in about.caption))
        disclosure_title = record.splitlines()[0].lstrip("# ")
        self.assertTrue(disclosure_title)
        self.assertNotIn(disclosure_title, " ".join(item.value for item in about.markdown))
        files = {
            "story_chart": "app.py", "family_tree": "evolution_visuals.py",
            "stat_profile": "evolution_visuals.py", "comparison_chart": "app.py",
            "quadrant_chart": "app.py", "type_chart": "app.py",
        }
        captions = [el.value for el in self.app.caption]
        self.set_mode("Species comparison")
        captions.extend(el.value for el in self.app.caption)
        for name, filename in files.items():
            citation = next(caption for caption in captions if f"[View chart code](?chart_source={name})" in caption)
            self.assertIn("Project figure", citation)
            self.assertIn("[PokéAPI data](https://github.com/PokeAPI/pokeapi/", citation)
            self.app.query_params["chart_source"] = name
            self.app.run()
            self.assertFalse(self.app.exception)
            source = (APP_DIR / filename).read_text()
            function = next(node for node in ast.parse(source).body
                            if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(self.app.code[0].value.strip(), ast.get_source_segment(source, function))
            self.assertEqual(self.app.get("download_button")[0].label, "Download the complete Python source")
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(len(self.app.tabs), 4)

    def test_eevee_tree_click_and_direct_link_dropdown(self):
        self.assertEqual(self.app.radio[0].value, "Evolution families")
        self.assertEqual(self.app.selectbox[0].value, "eevee")
        direct = self.app.selectbox(key="evolution_child")
        self.assertEqual(direct.value, 135)
        self.assertEqual(len(direct.options), 8)
        self.assertTrue(all(label.startswith("Eevee → ") for label in direct.options))
        explore = self.app.tabs[1]
        self.assertEqual(len(explore.get("vega_lite_chart")), 2)
        self.assertEqual(explore.metric[1].value, "55 → 130 points")
        self.assertEqual([m.delta for m in explore.metric], ["+18 kg", "+75 points"])
        stats, family = [table.value for table in explore.table]
        self.assertEqual(stats["Change (points)"].tolist(), [10, 10, 10, 65, 30, 75])
        self.assertEqual(len(family), 8)

        # AppTest has no Vega click method. Submit the frontend's widget payload
        # through Streamlit's runner so this exercises the real selection callback.
        tree = explore.get("vega_lite_chart")[0].proto
        self.assertEqual(list(tree.selection_mode), ["edge_pick"])
        tree_spec = json.loads(tree.spec)
        self.assertEqual(tree_spec["background"], "#172938")
        branches, halo, outline, nodes = tree_spec["layer"][:4]
        self.assertEqual(branches["encoding"]["color"]["field"], "tint")
        self.assertEqual(branches["encoding"]["strokeWidth"]["condition"]["test"], "datum.on_path")
        self.assertEqual(halo["transform"], [{"filter": "datum.selected"}])
        self.assertEqual(outline["transform"], [{"filter": "datum.selected"}])
        self.assertFalse(outline["mark"]["filled"])
        self.assertEqual(nodes["encoding"]["color"]["field"], "tint")
        radar = json.loads(explore.get("vega_lite_chart")[1].proto.spec)
        self.assertEqual(radar["background"], "#F8FAF5")
        profiles, markers = radar["layer"][2:4]
        self.assertEqual(profiles["encoding"]["fill"]["field"], "species")
        self.assertEqual(profiles["mark"]["fillOpacity"], 0.085)
        self.assertEqual(profiles["encoding"]["strokeDash"]["scale"], {
            "domain": ["Eevee", "Jolteon"], "range": [[5, 3], [1, 0]],
        })
        self.assertEqual(markers["encoding"]["shape"]["scale"]["range"], ["diamond", "triangle-up"])
        self.assertTrue(any("dashed teal line" in c.value and "solid orange line" in c.value
                            for c in explore.caption))

        states = self.app._tree.get_widget_states()
        states.widgets.add(id=tree.id, string_value=json.dumps({"selection": {"edge_pick": [{"child_id": 134}]}}))
        self.app._run(states)
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.selectbox(key="evolution_child").value, 134)
        self.assertEqual(self.app.tabs[1].metric[1].value, "55 → 65 points")
        self.assertEqual([m.delta for m in self.app.tabs[1].metric], ["+22.5 kg", "+10 points"])
        self.app.selectbox(key="evolution_child").select(700).run()
        self.assertEqual(self.app.selectbox(key="evolution_child").value, 700)
        self.assertEqual(self.app.tabs[1].metric[1].delta, "+5 points")

    def test_onix_and_multistage_branches_and_mode_persistence(self):
        self.app.selectbox(key="evolution_family").select("onix").run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.selectbox(key="evolution_child").options, ["Onix → Steelix"])
        self.assertEqual([m.delta for m in self.app.tabs[1].metric], ["+190 kg", "-40 points"])
        self.app.selectbox(key="evolution_family").select("wurmple").run()
        direct = self.app.selectbox(key="evolution_child")
        self.assertEqual(set(direct.options),
                         {"Wurmple → Silcoon", "Silcoon → Beautifly", "Wurmple → Cascoon", "Cascoon → Dustox"})
        direct.select(269).run()
        self.assertEqual(self.app.tabs[1].metric[1].value, "15 → 65 points")
        self.set_mode("Species comparison")
        self.set_filters("All", "water", "100 kg and up")
        self.assertEqual(len(self.app.tabs[1].dataframe[0].value), 19)
        self.set_mode("Evolution families")
        self.assertEqual(self.app.selectbox(key="evolution_family").value, "wurmple")
        self.assertEqual(self.app.selectbox(key="evolution_child").value, 269)
        self.set_mode("Species comparison")
        self.assertEqual(len(self.app.tabs[1].dataframe[0].value), 19)

    def test_equal_weight_pair_and_heavy_band(self):
        self.set_mode("Species comparison")
        self.assert_explore_chart(["electrode", "runerigus"], [45, 65, 88])
        self.assertIn("Both weigh **66.6 kg**", self.explore_text())
        self.assertIn("120 points higher", self.explore_text())
        self.assertEqual([metric.delta for metric in self.app.tabs[1].metric],
                         ["+85 points vs. median", "-35 points vs. median"])

        self.set_filters("All", "All", "100 kg and up")
        self.assert_explore_chart(["munchlax", "regieleki"], [48.5, 65.5, 90])
        self.assertIn("40 kg less", self.explore_text())
        self.assertIn("195 points lower", self.explore_text())
        self.assertEqual([metric.value for metric in self.app.tabs[1].metric], ["5 Speed", "200 Speed"])
        self.app.selectbox[3].select("regieleki").run()
        self.assertFalse(self.app.exception)
        self.assertNotEqual(self.app.selectbox[4].value, "regieleki")
        self.app.selectbox[4].select("munchlax").run()
        self.assertFalse(self.app.exception)
        self.assert_explore_chart(["regieleki", "munchlax"], [48.5, 65.5, 90])
        self.assertIn("195 points higher", self.explore_text())

    def test_same_coordinates_keep_both_markers_visible(self):
        self.set_mode("Species comparison")
        self.app.selectbox[3].select("pikachu").run()
        self.app.selectbox[4].select("brambleghast").run()
        self.assertFalse(self.app.exception)
        self.assert_explore_chart(["pikachu", "brambleghast"], [45, 65, 88], overlap=True)
        self.assertIn("Both weigh **6 kg**", self.explore_text())
        self.assertIn("same base Speed of **90 points**", self.explore_text())
        self.assertIn("Both symbols share the same position", self.app.tabs[1].caption[0].value)

    def test_empty_single_and_tied_groups_then_water(self):
        self.set_mode("Species comparison")
        self.set_filters(1, "dark", "All")
        self.assertIn("No species", self.app.tabs[1].info[0].value)
        self.assertEqual(len(self.app.selectbox), 3)
        self.assertEqual(len(self.app.tabs[1].get("vega_lite_chart")), 0)

        self.set_filters(1, "fairy", "Under 10 kg")
        self.assertIn("**Clefairy** is the only match", self.explore_text())
        self.assertEqual(len(self.app.selectbox), 3)
        self.assert_explore_chart(["clefairy"])
        self.assertEqual(len(self.app.tabs[1].dataframe[0].value), 1)

        self.set_filters(1, "fire", "Under 10 kg")
        self.assert_explore_chart(["charmander", "vulpix"], [65, 65, 65])
        self.assertIn("same base Speed of **65 points**", self.explore_text())
        self.assertEqual([metric.delta for metric in self.app.tabs[1].metric],
                         ["At the group median", "At the group median"])

        self.set_filters(3, "steel", "100 kg and up")
        values = self.app.tabs[1].dataframe[0].value["speed"].sort_values().tolist()
        self.assertEqual(values, [40, 50, 50, 50, 70])
        self.assertIn("middle half of the **5** matches sits at **50** Speed", self.explore_text())

        self.set_filters("All", "water", "100 kg and up")
        explore = self.app.tabs[1]
        members = explore.dataframe[0].value
        self.assertEqual(len(members), 19)
        self.assertTrue(members["weight_kg"].ge(100).all())
        self.assertEqual(members["speed"].median(), 74)
        self.assert_explore_chart(["dondozo", "walking-wake"], [60, 74, 83])
        self.assertIn("60 and 83", self.explore_text())
        self.assertEqual(len(self.app.tabs[2].dataframe[0].value), 1025)


if __name__ == "__main__":
    unittest.main(verbosity=2)
