"""Tests for the lexer."""

import pytest

from minilang.errors import LexError
from minilang.lexer import tokenize
from minilang.tokens import TokenType


def types(source: str) -> list[TokenType]:
    return [t.type for t in tokenize(source)]


def test_empty_source_is_just_eof() -> None:
    toks = tokenize("")
    assert len(toks) == 1
    assert toks[0].type is TokenType.EOF


def test_single_char_operators() -> None:
    assert types("+ - * / ( ) { } , ;") == [
        TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH,
        TokenType.LPAREN, TokenType.RPAREN, TokenType.LBRACE, TokenType.RBRACE,
        TokenType.COMMA, TokenType.SEMICOLON, TokenType.EOF,
    ]


def test_two_char_operators() -> None:
    assert types("== != <= >= < > =") == [
        TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL, TokenType.LESS_EQUAL,
        TokenType.GREATER_EQUAL, TokenType.LESS, TokenType.GREATER,
        TokenType.EQUAL, TokenType.EOF,
    ]


def test_numbers_carry_float_value() -> None:
    toks = tokenize("42 3.14")
    assert toks[0].type is TokenType.NUMBER
    assert toks[0].literal == 42.0
    assert toks[1].literal == 3.14


def test_strings_carry_their_contents() -> None:
    toks = tokenize('"hello, world"')
    assert toks[0].type is TokenType.STRING
    assert toks[0].literal == "hello, world"


def test_keywords_versus_identifiers() -> None:
    toks = tokenize("let radius fn")
    assert toks[0].type is TokenType.LET
    assert toks[1].type is TokenType.IDENT
    assert toks[1].lexeme == "radius"
    assert toks[2].type is TokenType.FN


def test_comments_are_skipped() -> None:
    toks = tokenize("1 // this is ignored\n2")
    assert [t.type for t in toks] == [
        TokenType.NUMBER, TokenType.NUMBER, TokenType.EOF
    ]
    assert toks[0].literal == 1.0
    assert toks[1].literal == 2.0


def test_line_numbers_track_newlines() -> None:
    toks = tokenize("1\n2\n3")
    assert toks[0].line == 1
    assert toks[1].line == 2
    assert toks[2].line == 3


def test_whitespace_is_ignored() -> None:
    assert types("  \t 1   +\t2 ") == [
        TokenType.NUMBER, TokenType.PLUS, TokenType.NUMBER, TokenType.EOF
    ]


def test_a_small_program() -> None:
    assert types("let x = 2 + 3 * 4;") == [
        TokenType.LET, TokenType.IDENT, TokenType.EQUAL, TokenType.NUMBER,
        TokenType.PLUS, TokenType.NUMBER, TokenType.STAR, TokenType.NUMBER,
        TokenType.SEMICOLON, TokenType.EOF,
    ]


def test_unexpected_character_raises() -> None:
    with pytest.raises(LexError):
        tokenize("@")


def test_unterminated_string_raises() -> None:
    with pytest.raises(LexError):
        tokenize('"no closing quote')


def test_bang_without_equal_raises() -> None:
    with pytest.raises(LexError):
        tokenize("!")