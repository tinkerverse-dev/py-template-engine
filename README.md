# py-template-engine

[![CI](https://github.com/tinkerverse-dev/py-template-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/tinkerverse-dev/py-template-engine/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An HTML template engine implemented from scratch in pure Python using only the standard library.

Templates are tokenized into text, variable expressions, block tags, and stripped comments, parsed by a recursive-descent parser into an AST, and evaluated against a context dictionary with `SafeString` HTML autoescaping, quote-aware filter pipelines, `if`/`elif`/`else` boolean expressions, and `for`/`else` loops with nested `loop.parent` metadata.

## Architecture

```text
Template Source
   |
   v
lexer.py        --> splits {{ expr }}, {% tag %}, strips {# comments #}
   |
   v
parser.py       --> recursive-descent AST (TextNode, VarNode, IfNode, ForNode)
   |                enforces balanced blocks & quote-aware '|' filter chains
   v
engine.py       --> Template.render(ctx) walks AST nodes
   |
   `--> environment.py  (dotted path lookup blocking _private/__dunder__/callables,
                         boolean/comparison evaluator, SafeString autoescape, filters)
```

```text
src/template_engine/
|-- lexer.py        # Splits raw text, {{ ... }} expressions, {% ... %} tags, and {# ... #} comments
|-- ast_nodes.py    # AST node definitions for text, variables, conditionals, and loops
|-- parser.py       # Recursive-descent parser enforcing balanced blocks and filter syntax
|-- environment.py  # Safe dotted-path resolver, condition evaluator, filters, SafeString escaping
|-- engine.py       # AST evaluator and Template / render_template entrypoints
`-- cli.py          # Render CLI taking inline template and JSON object context
```

## Quick Start

Run the full unit, security, and CLI test suite:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

Run the demo CLI:

```bash
PYTHONPATH=src python -m template_engine.cli
```

Sample output:

```text
Hello ADA! Items: [1:a][2:b]
```

## Programmatic Usage

```python
from template_engine import Template

tpl = Template("<h1>{{ title | trim | upper }}</h1>{% for item in items %}<li>{{ loop.index }}: {{ item }}</li>{% else %}none{% endfor %}")
html = tpl.render({"title": "  report  ", "items": ["<b>ok</b>"]})
```

## Design Trade-Offs and Scope

- **Restricted attribute lookup**: Dotted path evaluation blocks private and dunder names (`_secret`, `__class__`, `__globals__`) as well as callable methods to prevent server-side template injection (SSTI) on untrusted templates.
- **Strict block balancing**: Unclosed `if`/`for` tags, empty block tags, duplicate `else` clauses, and stray closing tags raise `SyntaxError` at compile time rather than silently truncating output.
- **Autoescaping by default**: All interpolated values are escaped with `html.escape(..., quote=True)` unless explicitly wrapped via `SafeString` or the `safe` filter.
- **Focused feature set**: Template file loaders, `include`/`extends`/`block` inheritance, and arbitrary arithmetic expressions are outside the scope of this single-template engine.

## License

MIT License. See [LICENSE](LICENSE).
