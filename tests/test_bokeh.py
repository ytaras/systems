import json
import math
import unittest

from bokeh.document import Document
from bokeh.embed import file_html
from bokeh.models import Arrow, LabelSet
from bokeh.resources import INLINE

from systems.models import Model
from systems.parse import parse
from systems.viz import (
    _bokeh_layout,
    _diagram_flow_label,
    _point,
    _spline_points,
    as_bokeh,
)


class TestBokeh(unittest.TestCase):
    def test_card_proportions_and_label_scale(self):
        plot = as_bokeh(parse("A > B @ Rate(A * 2)\nB > C @ Rate(1)"))
        x_scale = plot.frame_width / (plot.x_range.end - plot.x_range.start)
        y_scale = plot.frame_height / (plot.y_range.end - plot.y_range.start)
        self.assertAlmostEqual(x_scale, y_scale)
        stock_labels = next(
            label
            for label in plot.select(type=LabelSet)
            if label.source.data.get("width") is not None
        )
        self.assertAlmostEqual(
            14 * x_scale / 72, float(stock_labels.text_font_size[:-2])
        )

    def test_long_labels_wrap_without_changing_hover(self):
        label = "Conversion(1 / (1 + Remediated))"
        wrapped = _diagram_flow_label(label)
        self.assertIn("\n", wrapped)
        self.assertEqual(label, wrapped.replace("\n", " "))
        plot = as_bokeh(
            parse(
                'A > B @ Rate((A + B + C + D) * 100) : "A long descriptive transfer label"\nC\nD'
            )
        )
        flow_labels = next(
            label
            for label in plot.select(type=LabelSet)
            if label.source.data.get("text")
            and "A long descriptive" in label.source.data["text"][0]
        )
        self.assertIn(
            "A long descriptive transfer\nlabel", flow_labels.source.data["text"][0]
        )
        transfers = next(
            renderer for renderer in plot.renderers if renderer.name == "transfer"
        ).data_source.data
        self.assertIn(
            "A long descriptive transfer label\nRate((A + B + C + D) * 100)",
            transfers["label"],
        )

    def test_layered_branches_and_junctions(self):
        model = parse(
            "A > B @ Rate(1)\nA > C @ Rate(1)\nB > D @ Rate(B)\nC > D @ Rate(1)\nIsolated"
        )
        layout = _bokeh_layout(model)
        positions = {
            node["stock"]: _point(node["pos"])
            for node in layout["objects"]
            if "stock" in node
        }
        self.assertLess(positions["A"][0], positions["B"][0])
        self.assertLess(positions["A"][0], positions["C"][0])
        self.assertNotEqual(positions["B"][1], positions["C"][1])
        self.assertLess(positions["C"][0], positions["D"][0])
        self.assertEqual(layout, _bokeh_layout(model))
        plot = as_bokeh(model)
        junctions = next(
            renderer for renderer in plot.renderers if renderer.name == "junctions"
        ).data_source.data
        self.assertLess(positions["B"][0], junctions["x"][0])
        self.assertLess(junctions["x"][0], positions["D"][0])

    def test_feedback_layout_preserves_model(self):
        model = parse("A > B @ Rate(1)\nB > C @ Rate(1)\nC > A @ Rate(1)")
        layout = _bokeh_layout(model)
        positions = {node["stock"]: _point(node["pos"]) for node in layout["objects"]}
        self.assertLess(positions["A"][0], positions["B"][0])
        self.assertLess(positions["B"][0], positions["C"][0])
        self.assertEqual(3, len(model.flows))
        plot = as_bokeh(model)
        transfers = next(
            renderer for renderer in plot.renderers if renderer.name == "transfer"
        ).data_source.data
        feedback = transfers["start"].index("C")
        self.assertGreater(
            max(transfers["ys"][feedback]) - min(transfers["ys"][feedback]), 0
        )
        self.assertLessEqual(max(transfers["ys"][feedback]), plot.y_range.end)

    def test_influences_do_not_assign_layers(self):
        influenced = parse("A > B @ Rate(Control)\nControl")
        layout = _bokeh_layout(influenced)
        influences = [edge for edge in layout["edges"] if edge["kind"] == "influence"]
        self.assertEqual(1, len(influences))
        self.assertEqual("false", influences[0]["constraint"])

    def test_spline_sampling_and_arrow_tip(self):
        edge = {
            "_draw_": [
                {"op": "c", "color": "black"},
                {"op": "b", "points": [[0, 0], [0, 72], [72, 72], [72, 0]]},
            ],
            "pos": "e,80,0 0,0 0,72 72,72 72,0",
        }
        xs, ys = _spline_points(edge)
        self.assertEqual((0, 0), (xs[0], ys[0]))
        self.assertEqual((0.5, 0.75), (xs[10], ys[10]))
        self.assertEqual((80 / 72, 0), (xs[-1], ys[-1]))

    def test_flow_junctions_and_influences(self):
        model = parse(
            '[Candidate] > Recruiters(3, 7) @ Rate(1) : "Recruiter hiring"\n'
            '[Candidate] > Prospect @ Rate((Recruiters + Recruiters) * 3) : "Sourcing"'
        )
        plot = as_bokeh(model)
        renderers = {renderer.name: renderer for renderer in plot.renderers}
        stocks = renderers["stocks"].data_source.data
        self.assertEqual(3, len(stocks["text"]))
        self.assertIn("Recruiters\nstart: 3\nmax: 7", stocks["text"])
        transfers = renderers["transfer"].data_source.data
        self.assertCountEqual(
            [
                ("Candidate", "Recruiters"),
                ("Candidate", "flow:1"),
                ("flow:1", "Prospect"),
            ],
            zip(transfers["start"], transfers["end"]),
        )
        influences = renderers["influence"].data_source.data
        self.assertEqual(["Recruiters"], influences["start"])
        self.assertEqual(["flow:1"], influences["end"])
        self.assertEqual("dashed", renderers["influence"].glyph.line_dash)
        self.assertEqual(
            ["Sourcing\nRate((Recruiters + Recruiters) * 3)"],
            renderers["junctions"].data_source.data["text"],
        )
        self.assertEqual(4, len(list(plot.select(type=Arrow))))
        document = Document()
        document.add_root(plot)
        document.validate()
        self.assertIn("Sourcing", file_html(plot, INLINE))

    def test_empty_and_isolated_stocks(self):
        for model in (Model("Empty"), parse("Isolated(2, 5)")):
            with self.subTest(model=model.name):
                plot = as_bokeh(model)
                self.assertIn("Bokeh", file_html(plot, INLINE))
                self.assertTrue(math.isfinite(plot.x_range.start))
                self.assertTrue(math.isfinite(plot.y_range.start))

    def test_escaped_labels(self):
        label = 'Hiring "team" <Δ>\\N\nnext'
        plot = as_bokeh(parse(f"A > B @ Rate(A) : {json.dumps(label)}"))
        junctions = next(
            renderer for renderer in plot.renderers if renderer.name == "junctions"
        ).data_source.data
        self.assertEqual([f"{label}\nRate(A)"], junctions["text"])
        self.assertIn("Bokeh", file_html(plot, INLINE))

    def test_parallel_and_self_flows(self):
        plot = as_bokeh(
            parse("A(10) > A @ Rate(A)\nA > B @ Conversion(0.5)\nA > B @ Leak(0.1)")
        )
        transfer = next(
            renderer for renderer in plot.renderers if renderer.name == "transfer"
        )
        paths = transfer.data_source.data
        self.assertEqual(4, len(paths["xs"]))
        parallel = [
            i
            for i, (start, end) in enumerate(zip(paths["start"], paths["end"]))
            if (start, end) == ("A", "B")
        ]
        self.assertEqual(2, len(parallel))
        self.assertNotEqual(paths["ys"][parallel[0]], paths["ys"][parallel[1]])
        for coordinates in paths["xs"] + paths["ys"]:
            self.assertTrue(all(math.isfinite(value) for value in coordinates))
