"""Main Template compilation and rendering engine."""

from typing import Any, Callable, Dict, List, Optional
try:
    from .lexer import tokenize
    from .parser import Parser
    from .ast_nodes import Node, TextNode, VarNode, IfNode, ForNode
    from .environment import (
        resolve_dotted_path,
        evaluate_condition,
        escape_html,
        DEFAULT_FILTERS,
        register_filter,
        SafeString,
    )
except ImportError:
    from .lexer import tokenize
    from .parser import Parser
    from .ast_nodes import Node, TextNode, VarNode, IfNode, ForNode
    from .environment import (
        resolve_dotted_path,
        evaluate_condition,
        escape_html,
        DEFAULT_FILTERS,
        register_filter,
        SafeString,
    )


class Template:
    """Represents a compiled template ready for rendering against contexts."""

    def __init__(self, source: str, autoescape: bool = True) -> None:
        self.source = source
        self.autoescape = autoescape
        self.filters: Dict[str, Callable] = {}
        tokens = tokenize(source)
        parser = Parser(tokens)
        self.nodes = parser.parse()

    def register_filter(self, name: str, fn: Callable) -> "Template":
        """Registers an instance-specific custom filter for this template."""
        self.filters[name] = fn
        return self

    def render(self, context: Optional[Dict[str, Any]] = None) -> str:
        ctx = dict(context or {})
        return self._render_nodes(self.nodes, ctx)

    def _render_nodes(self, nodes: List[Node], ctx: Dict[str, Any]) -> str:
        output_parts: List[str] = []

        for node in nodes:
            if isinstance(node, TextNode):
                output_parts.append(node.text)

            elif isinstance(node, VarNode):
                val = resolve_dotted_path(node.expr, ctx)
                # Apply filter pipeline
                for filter_name, filter_arg in node.filters:
                    fn = self.filters.get(filter_name) or DEFAULT_FILTERS.get(filter_name)
                    if fn:
                        val = fn(val, filter_arg)

                # Format and escape
                if self.autoescape and not isinstance(val, SafeString):
                    out_str = escape_html(val)
                else:
                    out_str = str(val) if val is not None else ""
                output_parts.append(out_str)

            elif isinstance(node, IfNode):
                if evaluate_condition(node.condition, ctx):
                    output_parts.append(self._render_nodes(node.true_body, ctx))
                else:
                    matched = False
                    for elif_cond, elif_body in node.elif_branches:
                        if evaluate_condition(elif_cond, ctx):
                            output_parts.append(self._render_nodes(elif_body, ctx))
                            matched = True
                            break
                    if not matched and node.false_body:
                        output_parts.append(self._render_nodes(node.false_body, ctx))

            elif isinstance(node, ForNode):
                iterable = resolve_dotted_path(node.iterable_expr, ctx)
                items = list(iterable) if (iterable is not None and hasattr(iterable, "__iter__")) else []
                if items:
                    total_count = len(items)
                    for i, item in enumerate(items):
                        child_ctx = dict(ctx)
                        child_ctx[node.var_name] = item
                        child_ctx["loop"] = {
                            "index": i + 1,
                            "index0": i,
                            "first": (i == 0),
                            "last": (i == total_count - 1),
                            "length": total_count,
                            "parent": ctx.get("loop"),
                        }
                        output_parts.append(self._render_nodes(node.body, child_ctx))
                elif node.else_body:
                    output_parts.append(self._render_nodes(node.else_body, ctx))

        return "".join(output_parts)


def render_template(
    source: str,
    context: Optional[Dict[str, Any]] = None,
    autoescape: bool = True,
    filters: Optional[Dict[str, Callable]] = None,
) -> str:
    """Convenience helper to compile and render a template string in one call."""
    tpl = Template(source, autoescape=autoescape)
    if filters:
        for name, fn in filters.items():
            tpl.register_filter(name, fn)
    return tpl.render(context)

