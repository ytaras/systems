import shutil
import subprocess
import unittest


class TestCLI(unittest.TestCase):
    def test_installed_commands(self):
        spec = 'Start(10)\nStart > Middle @ Rate(2) : "Transfer stock"\nMiddle > End\n'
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
                if command != "systems-run":
                    self.assertIn("Transfer stock", result.stdout)

    def test_reject_implicit_flows(self):
        for command in ("systems-run", "systems-viz", "systems-lex", "systems-fmt"):
            with self.subTest(command=command):
                result = subprocess.run(
                    [command],
                    input="Source(10) > Destination @ 5\n",
                    text=True,
                    capture_output=True,
                )
                self.assertIn(
                    "must use Rate(...), Conversion(...), or Leak(...)",
                    result.stdout + result.stderr,
                )
