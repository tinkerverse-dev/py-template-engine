"""Recursive descent AST parser for Template Engine."""

import re
from typing import List, Tuple
try:
    from .lexer import Token, TOKEN_TEXT, TOKEN_VAR, TOKEN_BLOCK
    from .ast_nodes import Node, TextNode, VarNode, IfNode, ForNode
except ImportError:
    from .lexer import Token, TOKEN_TEXT, TOKEN_VAR, TOKEN_BLOCK
    from .ast_nodes import Node, TextNode, VarNode, IfNode, ForNode


def parse_var_expression(raw_content: str) -> VarNode:
    """Parses variable content into expression and filter pipeline."""
    parts = [p.strip() for p in raw_content.split("|")]
    base_expr = parts[0]
    filters: List[Tuple[str, str]] = []

    for f_str in parts[1:]:
        f_str = f_str.strip()
        m = re.match(r"^(\w+)(?:\((.*)\))?$", f_str)
        if m:
            filter_name = m.group(1)
            arg = m.group(2) or ""
            # Strip outer quotes if string argument
            if (arg.startswith("'") and arg.endswith("'")) or (arg.startswith('"') and arg.endswith('"')):
                arg = arg[1:-1]
            filters.append((filter_name, arg))

    return VarNode(base_expr, filters)


class Parser:
    """Constructs an AST tree from tokens."""

    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def parse(self) -> List[Node]:
        nodes: List[Node] = []
        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.type == TOKEN_BLOCK:
                parts = tok.content.split()
                tag = parts[0]
                if tag in ("endif", "endfor", "else", "elif", "empty"):
                    break  # Return back to enclosing block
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

        true_body = self.parse()
        elif_branches: List[Tuple[str, List[Node]]] = []
        false_body: List[Node] = []

        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.type == TOKEN_BLOCK:
                parts = tok.content.split()
                tag = parts[0]
                if tag == "elif":
                    self.pos += 1
                    elif_cond = tok.content[len("elif") :].strip()
                    branch_body = self.parse()
                    elif_branches.append((elif_cond, branch_body))
                elif tag == "else":
                    self.pos += 1
                    false_body = self.parse()
                elif tag == "endif":
                    self.pos += 1
                    break
                else:
                    break
            else:
                break

        return IfNode(condition, true_body, elif_branches, false_body)

    def _parse_for(self) -> ForNode:
        start_tok = self.tokens[self.pos]
        self.pos += 1
        # Format: for <var_name> in <iterable_expr>
        m = re.match(r"^for\s+(\w+)\s+in\s+(.+)$", start_tok.content)
        if not m:
            raise SyntaxError(f"Malformed for tag: {start_tok.content}")

        var_name = m.group(1)
        iterable_expr = m.group(2).strip()

        body = self.parse()
        else_body: List[Node] = []

        if self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.type == TOKEN_BLOCK:
                tag = tok.content.split()[0]
                if tag in ("else", "empty"):
                    self.pos += 1
                    else_body = self.parse()

        if self.pos < len(self.tokens):
            end_tok = self.tokens[self.pos]
            if end_tok.type == TOKEN_BLOCK and end_tok.content == "endfor":
                self.pos += 1

        return ForNode(var_name, iterable_expr, body, else_body)

