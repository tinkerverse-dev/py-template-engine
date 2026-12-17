"""CLI demo rendering a Jinja/Mustache-style template from JSON context."""

from __future__ import annotations

import argparse
import json

from .engine import render_template

DEFAULT_TEMPLATE = "Hello {{ user.name | upper }}! Items: {% for x in items %}[{{ loop.index }}:{{ x }}]{% else %}none{% endfor %}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a template with JSON context")
    parser.add_argument("--template", default=DEFAULT_TEMPLATE)
    parser.add_argument("--context", default='{"user": {"name": "ada"}, "items": ["a", "b"]}')
    args = parser.parse_args()

    ctx = json.loads(args.context)
    print(render_template(args.template, ctx))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
