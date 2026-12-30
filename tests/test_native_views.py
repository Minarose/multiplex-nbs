"""Native results calculations and figures. Set NBS_TEST_DESKTOP=1 to exercise Tk."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import numpy as np

from multiplex_nbs.io import run_dataset, validate_dataset

try:
    import tkinter as tk
    from tkinter import font, ttk
except ImportError:
    tk = None
else:
    from multiplex_nbs import native_results as views


def two_components(layers=4, metric="extent"):
    # Node 1 belongs to opposite tails in different layers. Node 9 never participates.
    signal = np.zeros((9, 9, layers))
    signal[0, 1, [1, 3]] = 1
    signal[0, 2, 1:3] = 1
    signal[[0, 3, 4, 5], 6, 0] = -1
    signal[6, 7, :2] = -1
    w = np.arange(1, 5)[:, None, None, None] * (signal + signal.swapaxes(0, 1))
    data = validate_dataset({"W": w, "axis_name": "Time", "axis_unit": "ms",
                             "axis_values": [1, 3, 7, 15] + list(range(16, 12 + layers))})
    result = run_dataset(data, {"design": "one-sample", "tail": "both", "threshold": 3, "n_perm": 3, "seed": 7,
                                "metric": metric})
    # Fix the reporting boundary independently of the permutation draws.
    result["clusters"][0]["p_fwe"], result["clusters"][1]["p_fwe"] = .01, .05
    return result


@unittest.skipIf(tk is None, "Tk unavailable")
class NativeViewCalculations(unittest.TestCase):
    def test_combined_sites_require_both_endpoints_and_the_components_tail(self):
        result = two_components()
        edges = result["edges"]
        stats = np.array(result["statistic"])
        stats[edges.index([1, 7]), 1] = 5  # two different components
        stats[edges.index([1, 9]), 1] = 5  # missing endpoint
        stats[edges.index([2, 3]), 1] = -5  # wrong tail
        stats[edges.index([4, 5]), 0] = -3  # exactly at threshold
        sites = views._combined_sites(result["clusters"], np.array(edges) - 1, stats, 3)
        self.assertEqual(sites[1, 1], (2, 1))
        self.assertEqual(sites[1, 2], (1, 2))
        self.assertEqual(sites[2, 2], (1, 1))
        self.assertEqual(sites[4, 1], (2, 1))
        self.assertNotIn((9, 2), sites)
        self.assertEqual(sites[7, 1], (2, 5))
        self.assertEqual([views._count_level(d) for d in range(1, 6)], [0, 1, 2, 3, 3])

    def test_rows_use_earliest_membership_then_node_number(self):
        sites = {(1, 3): (1, 1), (5, 1): (2, 1), (1, 1): (2, 1), (2, 3): (1, 1)}
        self.assertEqual(views._membership_rows(sites, 5, True), [1, 5, 2])
        self.assertEqual(views._membership_rows(sites, 5, False), [1, 5, 2, 3, 4])

    def test_merged_connections_preserve_nonadjacent_layers(self):
        connections = views._merged_connections([[], [0, 3], [3], [0, 5]])
        self.assertEqual(connections, {0: [2, 4], 3: [2, 3], 5: [4]})
        axis = {"name": "Time", "unit": "ms", "values": [1, 3, 7, 15]}
        span = [2, 3, 4]
        self.assertEqual(views._connection_values(connections, axis, span, "Median Time"),
                         ({0: 9, 3: 5, 5: 15}, (3, 15, "Median Time (ms)")))
        self.assertEqual(views._connection_values(connections, axis, span, "Number of layers"),
                         ({0: 2, 3: 2, 5: 1}, (1, 2, "Number of layers")))

    def test_edges_between_components_of_the_same_sign_are_excluded(self):
        components = [{"id": 1, "tail": "right", "sites": [[1, 1], [2, 1]]},
                      {"id": 2, "tail": "right", "sites": [[3, 1], [4, 1]]}]
        edges = np.array([[0, 1], [1, 2], [2, 3]])
        sites = views._combined_sites(components, edges, np.full((3, 1), 4), 3)
        self.assertEqual(sites, {(1, 1): (1, 1), (2, 1): (1, 1), (3, 1): (2, 1), (4, 1): (2, 1)})


@unittest.skipIf(tk is None, "Tk unavailable")
class ComponentColours(unittest.TestCase):
    @staticmethod
    def light(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

    def test_more_connections_are_darker_and_app_shades_stay_visible(self):
        ramps = [r for group in views.APP_RAMPS.values() for r in group] + list(views.PAPER_RAMPS)
        for ramp in ramps + list(views.QUIET_RAMPS.values()) + [views.MONO_RAMP]:
            values = [self.light(colour) for colour in ramp]
            self.assertEqual(values, sorted(values, reverse=True))
        empty = self.light(views.FIGURE["dark"]["empty"])
        for ramp in views.APP_RAMPS["dark"]:
            self.assertGreater((self.light(ramp[-1]) + .05) / (empty + .05), 2)

    def test_changing_the_cutoff_keeps_colours(self):
        two = views._colour_slots([{"id": 9}, {"id": 25}], {})
        self.assertEqual(two, {9: 0, 25: 1})
        one = views._colour_slots([{"id": 25}], two)
        self.assertEqual(one[25], 1)
        three = views._colour_slots([{"id": 4}, {"id": 9}, {"id": 25}], one)
        self.assertEqual((three[9], three[25], three[4]), (0, 1, 2))

    def test_many_components_highlight_the_selected_one(self):
        for count, expected in ((7, False), (8, True)):
            ids = list(range(1, count + 1))
            slots = views._colour_slots([{"id": k} for k in ids], {})
            ramps, one = views._component_ramps(ids, slots, views.COLOUR_SCHEMES[0], "dark", 3)
            self.assertEqual(one, expected)
            self.assertEqual(len(set(ramps.values())), 2 if expected else 7)
        self.assertEqual(ramps[3], views.APP_RAMPS["dark"][0])


@unittest.skipUnless(tk and os.environ.get("NBS_TEST_DESKTOP") == "1", "Requires desktop Tk")
class NativeViewInteraction(unittest.TestCase):
    def setUp(self):
        self.window = tk.Tk()
        self.window.withdraw()
        self.addCleanup(self.window.destroy)

    def open_view(self, tab, layers=4, width=800, metric="extent"):
        self.result = two_components(layers, metric)
        self.view = views.ResultsView(self, self.window)
        self.view.tab.set(tab)
        self.view.plot.winfo_width = lambda: width
        self.view.change_tab()
        return self.view

    def descendants(self, widget):
        for child in widget.winfo_children():
            yield child
            yield from self.descendants(child)

    def toggle(self, label):
        return next(w for w in self.descendants(self.view) if isinstance(w, ttk.Checkbutton) and w["text"] == label)

    def svg(self):
        with (patch.object(views.filedialog, "asksaveasfilename", return_value="plot.svg"),
              patch.object(views.messagebox, "showerror") as error,
              patch.object(views, "_write_file") as write):
            self.view.save_figure()
        error.assert_not_called()
        return ET.fromstring(write.call_args.args[1])

    def test_combined_legend_exact_hover_and_applied_cutoff(self):
        view = self.open_view("membership")
        label = "All significant components"
        view.alpha.set(".02")
        self.toggle(label).invoke()
        labels = [item.text for item in self.svg().findall("{*}text")]
        self.assertIn("Number of edges", labels)
        self.assertIn("4+", labels)
        self.assertLess(labels.index("Component 2 (1–3 ms)"), labels.index("Component 1 (3–15 ms)"))
        _, left, cw, top, ch, rows, _ = view.hover
        event = SimpleNamespace(x=left + cw / 2, y=top + ch * (rows.index(7) + .5))
        with patch.object(view, "_tooltip") as tooltip:
            view._plot_motion(event)
        readout = " ".join(tooltip.call_args.args[2])
        for text in ("Node 07", "1 ms", "Component 2", "5"):
            self.assertIn(text, readout)
        view.apply_cutoff()
        self.assertTrue(self.toggle(label).instate(["disabled", "!selected"]))
        view.alpha.set(".05")
        view.apply_cutoff()
        self.assertFalse(self.toggle(label).instate(["disabled"]))

    def test_dense_grid_fits_in_both_modes(self):
        view = self.open_view("membership", layers=128, width=360)
        for combined in (False, True):
            if combined:
                self.toggle("All significant components").invoke()
            _, left, cw, top, ch, rows, _ = view.hover
            self.assertGreater(cw, 0)
            self.assertLess(cw, 6)
            self.assertLessEqual(left + cw * view.layers, 360)
            bottom = top + ch * len(rows)
            cells, ticks = [], []
            for item in view.plot.find_all():
                coords = view.plot.coords(item)
                if view.plot.type(item) == "rectangle" and top <= coords[1] < top + ch:
                    cells.append(coords)
                if view.plot.type(item) == "text" and coords[1] == bottom + 20:
                    ticks.append(view.plot.bbox(item))
            self.assertEqual(len(cells), view.layers)
            for a, b in zip(cells, cells[1:]):
                self.assertAlmostEqual(a[2], b[0])
            self.assertGreaterEqual(len(ticks), 2)
            for a, b in zip(ticks, ticks[1:]):
                self.assertLess(a[2], b[0])

    def test_component_can_be_changed_beside_the_figures(self):
        view = self.open_view("membership")
        # Tk 9.0.4 delivers the menu's event only to a window that is on screen.
        view.pack()
        self.window.deiconify()
        self.window.update()
        rows = view.tree.get_children()
        self.assertEqual(len(view.chooser["values"]), len(rows))
        self.assertTrue(view.previous.instate(["disabled"]))
        view.following.invoke()
        self.assertEqual(view.tree.selection(), (rows[1],))
        self.assertEqual(view.chooser.current(), 1)
        view.chooser.current(0)
        view.chooser.event_generate("<<ComboboxSelected>>")
        self.assertEqual(str(view.component["id"]), rows[0])
        # A click on another component's cell in the combined grid selects it; an empty cell does nothing.
        self.toggle("All significant components").invoke()
        _, left, cw, top, ch, order, sites = view.hover
        (node, layer), key = next((site, k) for site, (k, _) in sites.items() if str(k) != rows[0])
        view._plot_click(SimpleNamespace(x=left + (layer - .5) * cw, y=top + (order.index(node) + .5) * ch))
        self.assertEqual(view.component["id"], key)
        self.assertEqual(view.tree.selection(), (str(key),))
        view._plot_click(SimpleNamespace(x=left - 5, y=top - 5))
        self.assertEqual(view.component["id"], key)

    def test_extent_and_distinct_nodes_are_labelled_for_each_method(self):
        view = self.open_view("membership")
        for method, unit in (("classic", "edges"), ("layerwise", "nodes"), ("multiplex", "nodes across layers")):
            with self.subTest(method=method):
                layers = 1 if method == "classic" else 4
                self.assertEqual(views.extent_unit({
                    "inference_mode": "classic" if method == "classic" else "multiplex",
                    "layer_adjacency": "independent" if method == "layerwise" else "consecutive"}, layers), unit)
        heading = font.Font(family=view.family, size=11, weight="bold")
        for column, text in (("extent", "Extent (nodes across layers)"), ("nodes", "Distinct nodes"),
                             ("members", "Member nodes")):
            self.assertEqual(view.tree.heading(column)["text"], text)
            self.assertGreater(view.tree.column(column)["width"], heading.measure(text))
        self.assertIn(views.EXTENT_NOTE, view.notes.get())
        c = view.component
        self.assertIn(f"{c['n_nodes']} distinct nodes (extent {c['extent']} nodes across layers)",
                      views.component_summary(self.result, c))

    def test_chosen_statistic_follows_the_component_menu(self):
        for metric, heading in (("extent", "Mass"), ("mass", "Mass"), ("intensity", "Intensity")):
            with self.subTest(metric=metric):
                view = self.open_view("null", metric=metric)
                self.assertEqual(view.tree.heading("weight")["text"], heading)
                for _ in range(2):
                    c = view.component
                    self.assertEqual(float(view.tree.set(str(c["id"]), "weight")),
                                     float(f"{c[heading.lower()]:.4g}"))
                    observed = float(c["test_stat"])
                    self.assertEqual(observed, float(c[metric]))
                    value = f"{observed:g}" if observed.is_integer() else f"{observed:.4g}"
                    self.assertIn(f"({metric} = {value})", view.note.get())
                    view.following.invoke()

    def test_colour_menu_follows_the_theme_while_the_tab_is_open(self):
        view = self.open_view("membership")
        for theme, shown in (("dark", True), ("mono", False), ("light", True), ("mono", False)):
            self.theme = theme
            view.refresh()
            view.draw()
            self.assertEqual(view.scheme_menu.winfo_manager() == "grid", shown, theme)
            if theme == "light":
                view.change_tab()

    def test_mono_uses_greys_and_distinct_stripe_patterns_in_svg(self):
        self.theme = "mono"
        view = self.open_view("membership")
        self.toggle("All significant components").invoke()
        svg = self.svg()
        self.assertTrue(any("stripe" in item.text.lower() for item in svg.findall("{*}text")))
        _, left, cw, top, ch, rows, _ = view.hover
        stripes = []
        for rect in svg.findall("{*}rect")[1:]:
            fill = rect.get("fill")
            self.assertEqual(fill[1:3], fill[3:5])
            self.assertEqual(fill[3:5], fill[5:7])
            if rect.get("fill") == view.bg and top <= float(rect.get("y")) < top + ch:
                stripes.append(int((float(rect.get("x")) - left) / cw))
        # Node 1 changes components between the first and second layer.
        self.assertEqual(rows[0], 1)
        self.assertGreater(stripes.count(0), 0)
        self.assertGreater(stripes.count(1), 0)
        self.assertNotEqual(stripes.count(0), stripes.count(1))

    def test_merge_stops_playback_exports_median_colours_and_restores_layer(self):
        view = self.open_view("brain")
        view.step(1)
        layer = view.layer.get()
        view.toggle_play()
        self.assertIsNotNone(view.timer)
        self.toggle("Merge all layers").invoke()
        self.assertIsNone(view.timer)
        combo = next(w for w in self.descendants(view) if isinstance(w, ttk.Combobox) and "Component" in w["values"])
        self.assertEqual(combo.get(), "Component")
        self.assertEqual(tuple(combo["values"]), ("Component", "Median Time", "Number of layers"))
        combo.current(1)
        view.draw()
        svg = self.svg()
        strokes = [line.get("stroke") for line in svg.findall("{*}polyline")]
        # Component range 3–15 ms. Its two connections have medians of 9 ms and 5 ms.
        for median in (9, 5):
            self.assertEqual(strokes.count(view._ramp_color((median - 3) / 12)), 1)
        self.assertTrue(any("Median Time" in item.text and "ms" in item.text for item in svg.findall("{*}text")))
        self.assertIn("descriptive", svg.find("{*}desc").text)
        self.toggle("Merge all layers").invoke()
        self.assertEqual(view.layer.get(), layer)
        self.assertEqual(view.slider.get(), layer - 1)

    def test_merged_projection_uses_layer_counts_and_hides_other_edges(self):
        view = self.open_view("brain")
        view.coords = [[i * 5, i * 3, i] for i in range(9)]
        view.view.set("Axial")
        view.tree.selection_set("2")
        view.select()
        self.toggle("Other edges above threshold").invoke()
        self.toggle("Merge all layers").invoke()
        self.assertFalse(any(isinstance(w, ttk.Checkbutton) and w["text"] == "Other edges above threshold"
                             for w in self.descendants(view)))
        view.colour_by.set("Number of layers")
        view.draw()
        svg = self.svg()
        labels = [item.text for item in svg.findall("{*}text")]
        self.assertIn("Number of layers", labels)
        self.assertIn("6 distinct nodes · 5 distinct edges", labels)
        lines = [line for line in svg.findall("{*}polyline") if line.get("stroke") != view.axis_line]
        self.assertEqual(len({line.get("stroke-width") for line in lines}), 1)
        self.assertCountEqual([line.get("stroke") for line in lines], [view._ramp_color(0)] * 4 + [view._ramp_color(1)])
        self.toggle("Merge all layers").invoke()
        self.assertTrue(self.toggle("Other edges above threshold").instate(["selected"]))


if __name__ == "__main__":
    unittest.main()
