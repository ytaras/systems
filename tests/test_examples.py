import unittest
from pathlib import Path

from systems.parse import parse
from systems.viz import as_dot


class TestExamples(unittest.TestCase):
    def test_valid_examples(self):
        examples = Path(__file__).resolve().parents[1] / "examples"
        for name in ("hiring", "links", "extended_syntax", "projects", "maximums"):
            with self.subTest(example=name):
                model = parse((examples / f"{name}.txt").read_text())
                results = model.run(rounds=10)
                self.assertEqual(11, len(results))
                self.assertTrue(model.flows)
                self.assertIn("<table>", model.render_html(results))
                self.assertIn(b"<svg", as_dot(model).pipe(format="svg"))
