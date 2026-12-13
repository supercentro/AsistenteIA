"""The text of a conversation's preview (TD-066)."""

import pytest

from app.services.conversation_preview import PREVIEW_MAX_LENGTH, preview_of


def test_a_short_question_is_kept_as_it_is() -> None:
    assert preview_of("¿Qué es la fotosíntesis?") == "¿Qué es la fotosíntesis?"


def test_it_is_one_line_without_control_or_format_characters() -> None:
    assert preview_of("  uno\n\n\tdos \x00\x07 tres\u202e\u200b  ") == "uno dos tres"


def test_a_long_question_is_cut_with_an_ellipsis() -> None:
    preview = preview_of("a" * 200)

    assert preview == "a" * (PREVIEW_MAX_LENGTH - 1) + "…"
    assert PREVIEW_MAX_LENGTH == 80


def test_the_limit_counts_code_points_and_leaves_no_space_before_the_ellipsis() -> None:
    assert preview_of("é" * 80) == "é" * 80
    assert preview_of("a" * 78 + " bcd") == "a" * 78 + "…"


def test_joiners_are_kept_inside_an_emoji_sequence() -> None:
    family = "\U0001f468\u200d\U0001f469\u200d\U0001f467"

    assert preview_of(f"hola {family}") == f"hola {family}"


@pytest.mark.parametrize(
    "text", [None, "", "   \n ", "\x00\u200b", "\u3164\u3164", "\u2800", "\ufe0f\u034f", "\u200d"]
)
def test_nothing_to_show_is_none(text: str | None) -> None:
    assert preview_of(text) is None
