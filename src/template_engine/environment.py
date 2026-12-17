"""Expression evaluation, filter pipeline, and HTML entity escaping."""

import html
from typing import Any, Callable, Dict, List, Optional


class SafeString(str):
    """String marked as safe from HTML auto-escaping."""
    pass


def escape_html(val: Any) -> str:
    """Escapes HTML entities unless marked with SafeString."""
    s = str(val)
    if isinstance(val, SafeString):
        return s
    return html.escape(s, quote=True)


def _to_num(v: Any) -> Any:
    try:
        s = str(v)
        if "." in s:
            return float(s)
        return int(s)
    except (ValueError, TypeError):
        return 0


DEFAULT_FILTERS: Dict[str, Callable] = {
    "upper": lambda v, _: str(v).upper(),
    "lower": lambda v, _: str(v).lower(),
    "capitalize": lambda v, _: str(v).capitalize(),
    "title": lambda v, _: str(v).title(),
    "trim": lambda v, _: str(v).strip(),
    "length": lambda v, _: len(v) if hasattr(v, "__len__") else 0,
    "count": lambda v, _: len(v) if hasattr(v, "__len__") else 0,
    "join": lambda v, arg: (arg if arg is not None else ", ").join(str(x) for x in v) if isinstance(v, (list, tuple)) else str(v),
    "default": lambda v, arg: arg if not v else v,
    "safe": lambda v, _: SafeString(str(v)),
    "abs": lambda v, _: abs(_to_num(v)),
    "round": lambda v, arg: round(float(v), int(arg) if arg else 0) if v is not None else 0,
    "reverse": lambda v, _: list(reversed(v)) if isinstance(v, (list, tuple)) else str(v)[::-1],
    "first": lambda v, _: v[0] if (hasattr(v, "__getitem__") and len(v) > 0) else "",
    "last": lambda v, _: v[-1] if (hasattr(v, "__getitem__") and len(v) > 0) else "",
    "sort": lambda v, _: sorted(v) if hasattr(v, "__iter__") else v,
    "truncate": lambda v, arg: (str(v)[: int(arg)] + "...") if arg and len(str(v)) > int(arg) else str(v),
}


def register_filter(name: str, fn: Callable) -> None:
    """Registers a global filter available to all templates."""
    DEFAULT_FILTERS[name] = fn


def resolve_dotted_path(expr: str, context: Dict[str, Any]) -> Any:
    """Resolves dotted variable lookup: e.g. user.profile.name or items.0."""
    expr = expr.strip()
    if not expr:
        return ""

    # Check for string literal
    if (expr.startswith("'") and expr.endswith("'")) or (expr.startswith('"') and expr.endswith('"')):
        return expr[1:-1]
    # Check for number
    try:
        if "." in expr:
            return float(expr)
        return int(expr)
    except ValueError:
        pass

    # Boolean / None
    if expr == "True":
        return True
    if expr == "False":
        return False
    if expr == "None":
        return None

    parts = expr.split(".")
    current: Any = context.get(parts[0], "")

    for part in parts[1:]:
        if current is None or current == "":
            return ""

        if isinstance(current, dict):
            current = current.get(part, "")
        elif isinstance(current, (list, tuple)):
            try:
                idx = int(part)
                current = current[idx] if 0 <= idx < len(current) else ""
            except ValueError:
                return ""
        elif hasattr(current, part):
            current = getattr(current, part)
        else:
            return ""

    return current


def evaluate_condition(cond_str: str, context: Dict[str, Any]) -> bool:
    """Evaluates simple truthiness, logical operators (and/or), and comparison conditions."""
    cond = cond_str.strip()
    if not cond:
        return False

    # Check logical OR (lower precedence than AND)
    if " or " in cond:
        branches = cond.split(" or ")
        return any(evaluate_condition(b, context) for b in branches)

    # Check logical AND
    if " and " in cond:
        branches = cond.split(" and ")
        return all(evaluate_condition(b, context) for b in branches)

    # Check for negation
    if cond.startswith("not "):
        return not evaluate_condition(cond[4:], context)

    # Check comparison operators: ==, !=, >=, <=, >, <, in
    for op in ("==", "!=", ">=", "<=", ">", "<", " in "):
        if op in cond:
            left_str, right_str = cond.split(op, 1)
            left_val = resolve_dotted_path(left_str.strip(), context)
            right_val = resolve_dotted_path(right_str.strip(), context)

            if op == "==":
                return left_val == right_val
            elif op == "!=":
                return left_val != right_val
            elif op == ">=":
                return left_val >= right_val
            elif op == "<=":
                return left_val <= right_val
            elif op == ">":
                return left_val > right_val
            elif op == "<":
                return left_val < right_val
            elif op == " in ":
                return left_val in right_val

    # Fallback to boolean truthiness of resolved variable
    val = resolve_dotted_path(cond, context)
    return bool(val)

