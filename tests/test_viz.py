import unittest

from systems.models import Model
from systems.parse import parse
from systems.viz import as_dot, as_mermaid


class TestMermaid(unittest.TestCase):
    def test_stocks_and_flows(self):
        model = parse("[Source] > End @ Rate(1)\nEnd > End @ Rate(0)\nIsolated")
        self.assertEqual(
            'flowchart LR\n    s0["Source<br/>start: inf<br/>max: inf"]\n'
            '    s1["End<br/>start: 0<br/>max: inf"]\n'
            '    s2["Isolated<br/>start: 0<br/>max: inf"]\n'
            '    s0 -->|"Rate(1)"| s1\n    s1 -->|"Rate(0)"| s1',
            as_mermaid(model),
        )

    def test_escape_labels(self):
        model = Model("Escaping")
        model.stock('end"<>&\n')
        self.assertEqual(
            'flowchart LR\n    s0["end#34;#60;#62;#38;<br/><br/>start: 0<br/>max: inf"]',
            as_mermaid(model),
        )

    def test_empty_model(self):
        self.assertEqual("flowchart LR", as_mermaid(Model("Empty")))

    def test_formulas_and_flow_labels(self):
        model = parse(
            "Base(3)\nSource(Base * 2, Base * (3 + 4)) > End "
            '@ Rate((Base + 1) * 2) : "Hiring"\n'
            "End > Source @ Conversion(0.5)\nEnd > Source @ Leak(0.1)"
        )
        mermaid = as_mermaid(model)
        self.assertIn("Source<br/>start: Base * 2<br/>max: Base * (3 + 4)", mermaid)
        self.assertIn("Hiring<br/>Rate((Base + 1) * 2)", mermaid)
        self.assertIn("Conversion(0.5)", mermaid)
        self.assertIn("Leak(0.1)", mermaid)
        dot = as_dot(model)
        self.assertIn("start: Base * 2", dot.source)
        self.assertIn("max: Base * (3 + 4)", dot.source)
        self.assertIn("Hiring", dot.source)
        self.assertIn("Rate((Base + 1) * 2)", dot.source)
        self.assertIn(b"Hiring", dot.pipe(format="svg"))

    def test_escape_flow_labels(self):
        model = parse('Source > End @ Rate(1) : "a | b \\"quote\\" <tag> & #34; \\\\n"')
        mermaid = as_mermaid(model)
        self.assertIn("a #124; b #34;quote#34; #60;tag#62; #38; #35;34; #92;n", mermaid)
        self.assertEqual(1, mermaid.count("-->"))
        self.assertIn(b"quote", as_dot(model).pipe(format="svg"))

    def test_flow_junctions_and_influences(self):
        model = parse(
            '[Candidate] > Recruiters(3, 7) @ Rate(1) : "Recruiter hiring"\n'
            '[Candidate] > Prospect @ Rate((Recruiters + Recruiters) * 3) : "Sourcing"'
        )
        diagram = as_mermaid(model)
        self.assertEqual(1, diagram.count("Candidate<br/>"))
        self.assertIn('s0 -->|"Recruiter hiring<br/>Rate(1)"| s1', diagram)
        self.assertIn('f1((" "))', diagram)
        self.assertIn("s0 --> f1", diagram)
        self.assertIn(
            'f1 -->|"Sourcing<br/>Rate((Recruiters + Recruiters) * 3)"| s2', diagram
        )
        self.assertEqual(1, diagram.count("s1 -.-> f1"))
        self.assertNotIn('f0((" "))', diagram)
