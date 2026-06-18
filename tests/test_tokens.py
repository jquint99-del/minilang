"""Tests for token types and the Token value object."""

from minilang.tokens import KEYWORDS, Token, TokenType


def test_token_value_equality() -> None:
    a = Token(TokenType.NUMBER, "42", 1, 42.0)
    b = Token(TokenType.NUMBER, "42", 1, 42.0)
    assert a == b  # frozen dataclass gives value equality
    assert a.literal == 42.0
    assert a.line == 1


def test_token_defaults_literal_to_none() -> None:
    t = Token(TokenType.IDENT, "radius", 3)
    assert t.type is TokenType.IDENT
    assert t.lexeme == "radius"
    assert t.line == 3
    assert t.literal is None


def test_keywords_map_to_token_types() -> None:
    assert KEYWORDS["let"] is TokenType.LET
    assert KEYWORDS["fn"] is TokenType.FN
    assert KEYWORDS["return"] is TokenType.RETURN


def test_identifier_is_not_a_keyword() -> None:
    assert "radius" not in KEYWORDS


def test_eof_token_exists() -> None:
    assert TokenType.EOF in TokenType


def test_token_type_values_are_unique() -> None:
    values = [t.value for t in TokenType]
    assert len(values) == len(set(values))
