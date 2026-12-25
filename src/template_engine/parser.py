"""Recursive descent AST parser for Template Engine."""

from __future__ import annotations

import re
from typing import List, Set, Tuple
from .lexer import Token, TOKEN_TEXT, TOKEN_VAR, TOKEN_BLOCK
from .ast_nodes import Node, TextNode, VarNode, IfNode, ForNode


def _split_pipes(raw_content: str) -> List[str]:
    """Splits a variable expression on top-level '|' characters outside quotes."""
    parts: List[str] = []
    current: List[str] = []
    quote_char = ""
    escaped = False

    for ch in raw_content:
        if escaped:
            current.append(ch)
            escaped = False
            continue
        if quote_char:
            if ch == "\\":
                current.append(ch)
                escaped = True
            elif ch == quote_char:
                current.append(ch)
                quote_char = ""
            else:
                current.append(ch)
        else:
            if ch in ("'", '"'):
                quote_char = ch
                current.append(ch)
            elif ch == "|":
                parts.append("".join(current).strip())
                current = []
            else:
                current.append(ch)

    parts.append("".join(current).strip())
    return parts


def parse_var_expression(raw_content: str) -> VarNode:
    """Parses variable content into expression and filter pipeline."""
    parts = _split_pipes(raw_content)
    base_expr = parts[0]
    filters: List[Tuple[str, str]] = []

    for f_str in parts[1:]:
        f_str = f_str.strip()
        if not f_str:
            raise SyntaxError(f"Empty filter segment in expression: {raw_content!r}")
        m = re.match(r"^(\w+)(?:\((.*)\))?$", f_str)
        if not m:
            raise SyntaxError(f"Malformed filter expression: {f_str!r}")
        filter_name = m.group(1)
        arg = (m.group(2) or "").strip()
        if len(arg) >= 2 and (
            (arg.startswith("'") and arg.endswith("'"))
            or (arg.startswith('"') and arg.endswith('"'))
        ):
            q = arg[0]
            arg = arg[1:-1].replace("\\" + q, q).replace("\\\\", "\\")
        filters.append((filter_name, arg))

    return VarNode(base_expr, filters)


class Parser:
    """Constructs an AST tree from tokens."""

    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def parse(self) -> List[Node]:
        return self._parse_until(stop_tags=set())

    def _parse_until(self, stop_tags: Set[str]) -> List[Node]:
        nodes: List[Node] = []
        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.type == TOKEN_BLOCK:
                parts = tok.content.split()
                if not parts:
                    raise SyntaxError("Empty block tag '{% %}'")
                tag = parts[0]
                if tag in stop_tags:
                    break
                if tag in ("endif", "endfor", "else", "elif", "empty"):
                    raise SyntaxError(f"Unexpected block tag: {tok.content!r}")
                elif tag == "if":
                    nodes.append(self._parse_if())
                elif tag == "for":
                    nodes.append(self._parse_for())
                else:
                    raise SyntaxError(f"Unknown block tag: {tok.content}")
            elif tok.type == TOKEN_VAR:
                nodes.append(parse_var_expression(tok.content))
                self.pos += 1
            elif tok.type == TOKEN_TEXT:
                nodes.append(TextNode(tok.content))
                self.pos += 1

        return nodes

    def _parse_if(self) -> IfNode:
        start_tok = self.tokens[self.pos]
        self.pos += 1
        condition = start_tok.content[len("if") :].strip()
        if not condition:
            raise SyntaxError("Missing condition in 'if' block")

        true_body = self._parse_until({"elif", "else", "endif"})
        elif_branches: List[Tuple[str, List[Node]]] = []
        false_body: List[Node] = []
        seen_else = False
        closed = False

        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.type != TOKEN_BLOCK:
                break
            parts = tok.content.split()
            tag = parts[0] if parts else ""
            if tag == "elif":
                if seen_else:
                    raise SyntaxError("'elif' cannot appear after 'else'")
                self.pos += 1
                elif_cond = tok.content[len("elif") :].strip()
                if not elif_cond:
                    raise SyntaxError("Missing condition in 'elif' block")
                branch_body = self._parse_until({"elif", "else", "endif"})
                elif_branches.append((elif_cond, branch_body))
            elif tag == "else":
                if len(parts) != 1:
                    raise SyntaxError(f"Malformed 'else' tag: {tok.content!r}")
                if seen_else:
                    raise SyntaxError("Duplicate 'else' branch in 'if' block")
                seen_else = True
                self.pos += 1
                false_body = self._parse_until({"endif"})
            elif tag == "endif":
                if len(parts) != 1:
                    raise SyntaxError(f"Malformed 'endif' tag: {tok.content!r}")
                self.pos += 1
                closed = True
                break
            else:
                break

        if not closed:
            raise SyntaxError("Unclosed 'if' block: expected 'endif'")

        return IfNode(condition, true_body, elif_branches, false_body)

    def _parse_for(self) -> ForNode:
        start_tok = self.tokens[self.pos]
        self.pos += 1
        m = re.match(r"^for\s+(\w+)\s+in\s+(.+)$", start_tok.content)
        if not m:
            raise SyntaxError(f"Malformed for tag: {start_tok.content}")

        var_name = m.group(1)
        iterable_expr = m.group(2).strip()

        body = self._parse_until({"else", "empty", "endfor"})
        else_body: List[Node] = []

        if self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.type == TOKEN_BLOCK:
                parts = tok.content.split()
                tag = parts[0] if parts else ""
                if tag in ("else", "empty"):
                    if len(parts) != 1:
                        raise SyntaxError(f"Malformed {tag!r} tag: {tok.content!r}")
                    self.pos += 1
                    else_body = self._parse_until({"endfor"})

        if self.pos < len(self.tokens):
            end_tok = self.tokens[self.pos]
            if end_tok.type == TOKEN_BLOCK and end_tok.content.strip() == "endfor":
                self.pos += 1
                return ForNode(var_name, iterable_expr, body, else_body)

        raise SyntaxError("Unclosed 'for' block: expected 'endfor'")
