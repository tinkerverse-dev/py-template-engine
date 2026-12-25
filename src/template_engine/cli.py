"""CLI demo rendering a Jinja/Mustache-style template from JSON context."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .engine import render_template

DEFAULT_TEMPLATE = "Hello {{ user.name | upper }}! Items: {% for x in items %}[{{ loop.index }}:{{ x }}]{% else %}none{% endfor %}"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Render a template with JSON context")
    parser.add_argument("--template", default=DEFAULT_TEMPLATE)
    parser.add_argument("--context", default='{"user": {"name": "ada"}, "items": ["a", "b"]}')
    args = parser.parse_args(argv)

    try:
        ctx = json.loads(args.context)
    except json.JSONDecodeError as exc:
        print(f"Error: invalid JSON context: {exc}", file=sys.stderr)
        return 1

    if not isinstance(ctx, dict):
        print("Error: --context must decode to a JSON object", file=sys.stderr)
        return 1

    try:
        print(render_template(args.template, ctx))
    except SyntaxError as exc:
        print(f"Template syntax error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
