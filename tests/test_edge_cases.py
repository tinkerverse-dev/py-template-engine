"""Additional edge-case, XSS escaping, and CLI smoke tests."""

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from template_engine.engine import Template


class TestTemplateEdgeCases(unittest.TestCase):
    def test_html_xss_escaping_and_autoescape(self) -> None:
        tpl = Template("<div>{{ payload }}</div>")
        rendered = tpl.render({"payload": '<script>alert("xss")</script>'})
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)

    def test_cli_render_demo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        proc = subprocess.run(
            [sys.executable, "-m", "template_engine.cli"],
            cwd=root,
            env={"PYTHONPATH": str(root / "src")},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Hello ADA!", proc.stdout)
