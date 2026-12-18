import shutil
import subprocess
import unittest


class TestCLI(unittest.TestCase):
    def test_installed_commands(self):
        spec = "Start(10)\nStart > Middle @ 2\nMiddle > End\n"
        commands = {
            "systems-run": "Start\tMiddle\tEnd",
            "systems-viz": "digraph {",
            "systems-lex": "flow_direction",
            "systems-fmt": "Start(10)",
        }
        for command, expected in commands.items():
            with self.subTest(command=command):
                executable = shutil.which(command)
                self.assertIsNotNone(executable, "Run tests with uv run")
                result = subprocess.run(
                    [executable], input=spec, text=True, capture_output=True, check=True
                )
                self.assertIn(expected, result.stdout)
