"""Security, parser edge-case, XSS escaping, and CLI smoke tests."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from template_engine.engine import Template, render_template


class _SampleUser:
    def __init__(self, name: str) -> None:
        self.name = name
        self._secret = "hidden-token"

    def leak(self) -> str:
        return "should-not-expose"


class TestTemplateEdgeCases(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        root = Path(__file__).resolve().parents[1]
        env = dict(os.environ)
        env["PYTHONPATH"] = str(root / "src")
        return subprocess.run(
            [sys.executable, "-m", "template_engine.cli", *args],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
        )

    def test_html_xss_escaping_and_autoescape(self) -> None:
        tpl = Template("<div>{{ payload }}</div>")
        rendered = tpl.render({"payload": '<script>alert("xss")</script>'})
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)

    def test_blocks_dunder_private_and_callable_attribute_traversal(self) -> None:
        user = _SampleUser("Ada")
        self.assertEqual(render_template("{{ user.name }}", {"user": user}), "Ada")
        self.assertEqual(render_template("{{ user._secret }}", {"user": user}), "")
        self.assertEqual(render_template("{{ user.__class__ }}", {"user": user}), "")
        self.assertEqual(render_template("{{ user.__class__.__mro__ }}", {"user": user}), "")
        self.assertEqual(render_template("{{ user.leak }}", {"user": user}), "")

    def test_unclosed_and_stray_block_tags_raise_syntax_error(self) -> None:
        for bad in (
            "{% if ok %}missing endif",
            "{% for x in items %}{{ x }}",
            "hello {% endif %}",
            "hello {% endfor %}",
            "{% %}",
            "{% if ok %}a{% else %}b{% elif other %}c{% endif %}",
        ):
            with self.subTest(template=bad):
                with self.assertRaises(SyntaxError):
                    Template(bad)

    def test_pipe_inside_quoted_filter_argument(self) -> None:
        rendered = render_template("{{ items | join(' | ') }}", {"items": ["a", "b", "c"]})
        self.assertEqual(rendered, "a | b | c")
        fallback = render_template("{{ missing | default('x | y') }}", {})
        self.assertEqual(fallback, "x | y")

    def test_mixed_type_comparisons_and_bad_filter_args_do_not_crash(self) -> None:
        self.assertEqual(render_template("{% if missing >= 18 %}yes{% else %}no{% endif %}", {}), "no")
        self.assertEqual(render_template("{% if 'a' in count %}yes{% else %}no{% endif %}", {"count": 42}), "no")
        self.assertEqual(render_template("{{ val | round(2) }}", {"val": "nan-text"}), "0")
        self.assertEqual(render_template("{{ val | truncate(-5) }}", {"val": "abcdef"}), "")
        self.assertEqual(render_template("{{ val }}", {"val": None}), "")

    def test_cli_render_demo_and_error_paths(self) -> None:
        proc = self._run_cli()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Hello ADA!", proc.stdout)

        bad_json = self._run_cli("--context", "{broken")
        self.assertEqual(bad_json.returncode, 1)
        self.assertIn("invalid JSON", bad_json.stderr)

        non_obj = self._run_cli("--context", "[1, 2, 3]")
        self.assertEqual(non_obj.returncode, 1)
        self.assertIn("JSON object", non_obj.stderr)

    def test_blocks_generator_frame_and_module_ssti_attributes(self) -> None:
        gen = (x for x in [1, 2, 3])
        self.assertEqual(render_template("{{ gen.gi_frame }}", {"gen": gen}), "")
        self.assertEqual(render_template("{{ gen.gi_frame.f_globals }}", {"gen": gen}), "")
        self.assertEqual(render_template("{{ gen.gi_code }}", {"gen": gen}), "")
        self.assertEqual(render_template("{{ mod.path }}", {"mod": os}), "")

    def test_escaped_quotes_in_filter_args_and_strict_closing_tags(self) -> None:
        self.assertEqual(
            render_template("{{ missing | default('it\\'s | ok') }}", {}),
            "it&#x27;s | ok",
        )
        for bad in (
            "{% if ok %}yes{% endif trailing %}",
            "{% if ok %}yes{% else trailing %}no{% endif %}",
            "{% for x in items %}{{ x }}{% else trailing %}none{% endfor %}",
        ):
            with self.subTest(template=bad):
                with self.assertRaises(SyntaxError):
                    Template(bad)
