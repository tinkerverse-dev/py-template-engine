# py-template-engine

An HTML template engine implemented from scratch in pure Python 3.11.

Templates pass through an explicit tokenizer and recursive-descent parser into AST nodes supporting variable lookup, `SafeString` HTML escaping, filter pipelines, `if`/`elif`/`else` with `and`/`or`/`not`, `for`/`else` loops with `loop` metadata, comment stripping, and `extends`/`block` template inheritance.

## Architecture

```text
src/template_engine/
|-- lexer.py        # Splits raw text, {{ ... }} expressions, {% ... %} tags, and {# ... #} comments
|-- ast_nodes.py    # AST node definitions for blocks, loops, conditionals, and filters
|-- parser.py       # Recursive-descent parser and template inheritance resolver
|-- environment.py  # Builtin filter registry and SafeString autoescaping
|-- engine.py       # AST evaluator and Template / render_template entrypoints
`-- cli.py          # Render CLI taking inline template and JSON context
```

## Quick Start

```bash
python -m unittest discover -s tests -v
PYTHONPATH=src python -m template_engine.cli
```

## Scope Boundaries

Arbitrary Python attribute/method calls inside template expressions are blocked intentionally to keep template evaluation safe against untrusted templates.

## License

MIT License. See [LICENSE](LICENSE).
