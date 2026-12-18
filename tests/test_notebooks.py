import unittest
from pathlib import Path

import nbformat
from nbclient import NotebookClient


class TestNotebooks(unittest.TestCase):
    def test_notebooks(self):
        root = Path(__file__).resolve().parents[1]
        notebooks = sorted((root / "notebooks").glob("*.ipynb"))
        self.assertTrue(notebooks)
        for path in notebooks:
            with self.subTest(notebook=path.name):
                notebook = nbformat.read(path, as_version=4)
                NotebookClient(
                    notebook,
                    timeout=180,
                    kernel_name="python3",
                    resources={"metadata": {"path": str(root)}},
                ).execute()
                self.assertTrue(
                    any(
                        "application/vnd.bokehjs_exec.v0+json" in output.get("data", {})
                        for cell in notebook.cells
                        for output in cell.get("outputs", [])
                    ),
                    "Notebook must emit its Bokeh diagram",
                )
                diagrams = [
                    output["data"]["text/vnd.mermaid"]
                    for cell in notebook.cells
                    for output in cell.get("outputs", [])
                    if "text/vnd.mermaid" in output.get("data", {})
                ]
                self.assertTrue(diagrams, "Notebook must emit its Mermaid model")
                for diagram in diagrams:
                    self.assertTrue(diagram.startswith("flowchart LR\n"))
                    self.assertIn("start:", diagram)
                    self.assertIn("max:", diagram)
                    self.assertIn("Rate(", diagram)
                    self.assertIn("<br/>Rate(", diagram)
                    self.assertIn("Conversion(", diagram)
