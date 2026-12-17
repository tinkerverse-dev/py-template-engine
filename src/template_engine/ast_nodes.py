"""AST Node definitions for Template Engine."""

from typing import List, Tuple, Any, Optional


class Node:
    """Base class for AST nodes."""
    pass


class TextNode(Node):
    """Raw text outside of template tags."""

    def __init__(self, text: str) -> None:
        self.text = text


class VarNode(Node):
    """Variable evaluation node with pipe filters: {{ expr | filter1 | filter2(arg) }}."""

    def __init__(self, expr: str, filters: List[Tuple[str, str]]) -> None:
        self.expr = expr
        self.filters = filters  # list of (filter_name, optional_arg_string)


class IfNode(Node):
    """Conditional block: {% if cond %} ... {% elif cond %} ... {% else %} ... {% endif %}."""

    def __init__(
        self,
        condition: str,
        true_body: List[Node],
        elif_branches: List[Tuple[str, List[Node]]],
        false_body: List[Node],
    ) -> None:
        self.condition = condition
        self.true_body = true_body
        self.elif_branches = elif_branches
        self.false_body = false_body


class ForNode(Node):
    """Loop block: {% for item in items %} ... {% else %} ... {% endfor %}."""

    def __init__(
        self,
        var_name: str,
        iterable_expr: str,
        body: List[Node],
        else_body: Optional[List[Node]] = None,
    ) -> None:
        self.var_name = var_name
        self.iterable_expr = iterable_expr
        self.body = body
        self.else_body = else_body or []

