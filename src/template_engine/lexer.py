"""Lexical scanner for Jinja/Mustache-style template engine."""

import re
from typing import List, Tuple

TOKEN_TEXT = "TEXT"
TOKEN_VAR = "VAR"
TOKEN_BLOCK = "BLOCK"

TAG_REGEX = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?\#\})", re.DOTALL)


class Token:
    __slots__ = ("type", "content")

    def __init__(self, token_type: str, content: str) -> None:
        self.type = token_type
        self.content = content if token_type == TOKEN_TEXT else content.strip()

    def __repr__(self) -> str:
        return f"Token({self.type}, {self.content!r})"


def tokenize(source: str) -> List[Token]:
    """Splits template source into raw text, variables {{ ... }}, and block tags {% ... %}, stripping comments {# ... #}."""
    tokens: List[Token] = []
    parts = TAG_REGEX.split(source)

    for part in parts:
        if not part:
            continue
        if part.startswith("{#") and part.endswith("#}"):
            # Strip template comment entirely
            continue
        elif part.startswith("{{") and part.endswith("}}"):
            content = part[2:-2].strip()
            tokens.append(Token(TOKEN_VAR, content))
        elif part.startswith("{%") and part.endswith("%}"):
            content = part[2:-2].strip()
            tokens.append(Token(TOKEN_BLOCK, content))
        else:
            tokens.append(Token(TOKEN_TEXT, part))

    return tokens
