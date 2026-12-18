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
                        "image/svg+xml" in output.get("data", {})
                        for cell in notebook.cells
                        for output in cell.get("outputs", [])
                    ),
                    "Notebook must render its Graphviz model",
                )
