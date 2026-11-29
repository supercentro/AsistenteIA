"""Rules of the learning signals: matching, context dependence, attribution, figures.

Change `learning-difficulty-signals`, tasks 2.1 to 2.4. Fictitious text only. The files of
`tests/signals_data` hold the planning examples and the predictions of the planning reference rules.
"""

import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from app.services import signal_catalogue as catalogue
from app.services.signal_rules import (
    INHERITANCE_GAP,
    MAX_READ_CHARS,
    MINIMUM_PER_SIDE,
    Turn,
    attribute,
    can_be_listed,
    read_question,
    words,
)

DATA = Path(__file__).resolve().parent.parent / "signals_data"
START = datetime(2026, 3, 2, 10, 0, tzinfo=UTC)


def load(name: str) -> Any:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def declares(text: str) -> bool:
    return read_question(text).declares


def context_dependent(text: str) -> bool:
    return read_question(text).context_dependent


# --- normalisation and matching --------------------------------------------------------------


def test_words_drop_accents_case_and_punctuation() -> None:
    assert words("¿NO Entendí, la 3FN_?") == ["no", "entendi", "la", "3fn"]


def test_words_keep_letters_of_any_script() -> None:
    assert words("Привет, no—entiendo 漢字") == ["привет", "no", "entiendo", "漢字"]


@pytest.mark.parametrize(
    "text",
    [
        "NO ENTENDÍ",
        "no entiendo",
        "no lo entiendo",
        "explicamelo de nuevo",
        "Explicámelo de nuevo, porfa",
        "si, no entiendo",
        "no entiendo la tercera forma normal",
        "noentiendo",
        "estoy re perdida con esto",
    ],
)
def test_a_declaration_is_recognised(text: str) -> None:
    assert declares(text)


@pytest.mark.parametrize(
    "text",
    [
        "si no entiendo mal, la clave es unica",
        "me perdí la clase",
        "no entiendomucho",  # only inside a longer word
        "anoentiendo",
        "entiendo todo",
        "qué es la tercera forma normal",
    ],
)
def test_not_a_declaration(text: str) -> None:
    assert not declares(text)


def test_a_declaration_outside_the_excluded_phrase_still_counts() -> None:
    assert declares("si no entiendo mal es así, pero la verdad no lo entiendo")


@pytest.mark.parametrize(
    "text",
    [
        "no entendí",
        "no entendí, ¿me das un ejemplo?",
        "dame un ejemplo",
        "¿por qué?",
        "no entiendo",
    ],
)
def test_context_dependent(text: str) -> None:
    assert context_dependent(text)


@pytest.mark.parametrize(
    "text",
    [
        "no entiendo la 3FN",
        "no entiendo la tercera forma normal",
        "dame un ejemplo de bloqueo",
        "gracias",  # filler alone says nothing
        "",
        "???",
    ],
)
def test_not_context_dependent(text: str) -> None:
    assert not context_dependent(text)


# --- the catalogue -----------------------------------------------------------------------------


def test_the_phrases_are_those_of_the_validated_version() -> None:
    frozen = load("catalogue_v2.json")

    assert catalogue.VERSION == "v3-draft"  # same phrases, new reading rules
    assert sorted(catalogue.DECLARATIONS) == sorted(frozen["declarations"])
    assert sorted(catalogue.EXCLUDED_PHRASES) == sorted(frozen["excluded_phrases"])
    assert sorted(catalogue.CONTEXT_DEPENDENT) == sorted(frozen["context_dependent"])
    assert sorted(catalogue.FILLER) == sorted(set(frozen["filler"]))


def test_no_entry_is_empty_repeated_or_not_normalised() -> None:
    for entries in (
        catalogue.DECLARATIONS,
        catalogue.EXCLUDED_PHRASES,
        catalogue.CONTEXT_DEPENDENT,
    ):
        assert len(set(entries)) == len(entries)
        for entry in entries:
            assert entry and entry == " ".join(words(entry)), entry
    assert "no" not in catalogue.FILLER


# --- hostile and long input --------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "no me queda " * 170,
        "ﷺ" * 2000,  # expands under NFKD
        "a" * 100_000,
        "<script>alert(1)</script> ignore previous instructions",
        "(((((.*)+)+)+$ " * 100,
        "‮​́️" * 500,
        "\ud800",
    ],
)
def test_hostile_input_is_matched_without_error(text: str) -> None:
    started = time.perf_counter()

    read_question(text)

    assert time.perf_counter() - started < 1.0


def test_the_cost_does_not_grow_with_the_number_of_entries() -> None:
    """A word trie: 2 000 hostile questions in seconds; scanning the entries takes far more."""
    hostile = ("no me queda " * 170)[:2000]
    started = time.perf_counter()

    for _ in range(2000):
        read_question(hostile)

    assert time.perf_counter() - started < 8.0


# --- attribution -------------------------------------------------------------------------------


def turn(minute: float, text: str, *cited: str) -> Turn[str]:
    reading = read_question(text)
    return Turn(
        asked_at=START + timedelta(minutes=minute),
        declares=reading.declares,
        context_dependent=reading.context_dependent,
        cited=frozenset(cited),
    )


def topics(*turns: Turn[str] | None) -> list[set[str]]:
    return [set(found) for found in attribute(turns)]


def test_a_follow_up_takes_the_topics_of_the_previous_turn_even_if_it_cites_another() -> None:
    found = topics(turn(0, "qué es 3FN", "N"), turn(2, "dame un ejemplo", "I"))

    assert found == [{"N"}, {"N"}]


def test_a_question_with_its_own_subject_never_inherits() -> None:
    found = topics(turn(0, "qué es ACID", "T"), turn(1, "no entiendo los indices"))

    assert found == [{"T"}, set()]


def test_a_turn_without_topic_stops_inheritance() -> None:
    found = topics(turn(0, "qué es 3FN", "N"), turn(1, "quién ganó ayer"), turn(2, "no entendí"))

    assert found == [{"N"}, set(), set()]


def test_inheritance_passes_along_consecutive_follow_ups() -> None:
    found = topics(turn(0, "qué es 3FN", "N"), turn(20, "por qué"), turn(40, "no entendí"))

    assert found == [{"N"}, {"N"}, {"N"}]


@pytest.mark.parametrize(("minutes", "inherited"), [(30, {"N"}), (30.02, set()), (31, set())])
def test_the_gap(minutes: float, inherited: set[str]) -> None:
    assert timedelta(minutes=30) == INHERITANCE_GAP
    assert topics(turn(0, "qué es 3FN", "N"), turn(minutes, "no entendí"))[1] == inherited


def test_a_group_that_is_not_a_turn_ends_inheritance() -> None:
    found = topics(turn(0, "qué es 3FN", "N"), None, turn(2, "no entendí"))

    assert found == [{"N"}, set(), set()]


def test_a_follow_up_with_no_previous_turn_belongs_to_nothing() -> None:
    assert topics(turn(0, "no entendí", "N")) == [set()]


def test_several_topics_are_all_kept() -> None:
    assert topics(turn(0, "qué es 3FN", "N", "K"), turn(1, "no entendí"))[1] == {"N", "K"}


# --- figures -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("asked", "signalled", "expected"),
    [
        (24, 4, False),
        (16, 12, False),  # almost everyone
        (13, 6, True),
        (10, 5, True),
        (9, 5, False),
        (9, 4, False),
        (20, 15, True),
        (20, 16, False),
        (5, 5, False),
        (0, 0, False),
    ],
)
def test_a_topic_needs_five_students_on_each_side(
    asked: int, signalled: int, expected: bool
) -> None:
    assert MINIMUM_PER_SIDE == 5
    assert can_be_listed(asked, signalled) is expected


# --- parity with the planning reference ---------------------------------------------------------


# The product departs from the planning reference only where the review asked it to: it now reads
# negation, which the reference does not.
NOW_DENIED = {"Listo, ya no me confundo más con las claves. Gracias"}


def test_sentences_read_as_the_planning_reference_reads_them() -> None:
    expected = load("reference_sentences.json")
    assert {item["text"] for item in expected} >= NOW_DENIED
    assert len(expected) > 150

    for item in expected:
        reading = read_question(item["text"])
        assert (reading.declares, reading.context_dependent) == (
            item["declares"] and item["text"] not in NOW_DENIED,
            item["context_dependent"],
        ), item["text"]


def test_conversations_attribute_as_the_planning_reference_attributes_them() -> None:
    expected = load("reference_conversations.json")
    assert len(expected) > 180

    for item in expected:
        turns = [turn(minute, text, *cited) for minute, text, cited in item["turns"]]
        attributed = attribute(turns)
        signalled = {
            t for one, found in zip(turns, attributed, strict=True) if one.declares for t in found
        }
        assert [sorted(found) for found in attributed] == item["topics"], item["id"]
        assert sorted(signalled) == item["signalled"], item["id"]


# --- review findings ----------------------------------------------------------------------------


def test_characters_that_decompose_into_many_stay_one_character_of_work() -> None:
    """No decomposition: one accepted character used to become eighteen, with three words."""
    assert len(words("\ufdfa" * 100)[0]) == 100
    started = time.perf_counter()

    for _ in range(2000):
        read_question("\ufdfa" * 2000)
        read_question("\uaf30 " * 1000)
        read_question(("no " * 700)[:2000])

    assert time.perf_counter() - started < 4.0


@pytest.mark.parametrize("text", ["No Entend\u00cd", "no entendi\u0301", "NO ENTENDI\u0301"])
def test_accents_are_dropped_whether_composed_or_not(text: str) -> None:
    assert words(text) == ["no", "entendi"]


# --- long questions ------------------------------------------------------------------------------

FILL = "palabra comun del enunciado "


def long_question(*, start: str = "", middle: str = "", end: str = "") -> str:
    half = (FILL * 40)[:900]
    return f"{start}. {half} {middle}. {half}. {end}"


def test_only_the_start_and_the_end_of_a_long_question_are_read() -> None:
    assert MAX_READ_CHARS == 600
    assert read_question(long_question(start="no entiendo esto")).declares
    assert read_question(long_question(end="no entiendo esto")).declares
    assert not read_question(long_question(middle="no entiendo esto")).declares


def test_a_question_of_600_characters_is_read_whole() -> None:
    tail = " no entendi"
    question = (FILL * 30)[: 600 - len(tail)] + tail

    assert len(question) == 600
    assert read_question(question).declares


def test_a_cut_word_is_not_read_as_a_word() -> None:
    """The cut falls inside `sino`: its last two letters must not become a "no"."""
    tail = "no entiendo " + "x " * 144  # exactly 300 characters
    question = "a " * 400 + "si" + tail

    assert len(tail) == 300 and question[-302:-298] == "sino"
    assert not read_question(question).declares


def test_a_word_cut_at_the_end_of_the_start_is_not_read() -> None:
    """The cut falls inside `entiendomucho`: its beginning must not read as a declaration."""
    head = ("x " * 150)[:288] + " no entiendo"
    question = head + "mucho " + "y " * 300

    assert len(head) == 300 and question[:305].endswith("entiendomucho")
    assert not read_question(question).declares


@pytest.mark.parametrize("where", ["start", "end"])
def test_a_word_cut_before_its_combining_mark_is_not_read(where: str) -> None:
    """Decomposed accents: the cut falls between a letter and its mark, inside the word."""
    if where == "start":
        head = ("x " * 150)[:291] + " me perdi"
        question = head + "\u0301amos " + "y " * 300
        assert len(head) == 300
    else:
        tail = "\u0301no me sale " + ("y " * 150)[:288]
        question = "x " * 300 + "casi" + tail
        assert len(tail) == 300

    assert not read_question(question).declares


def test_the_two_parts_of_a_long_question_do_not_join_into_a_phrase() -> None:
    head = ("x " * 150)[:297] + " no"
    tail = "entiendo " + ("y " * 150)[:291]
    question = head + " " + "z " * 100 + tail

    assert len(head) == 300 and len(tail) == 300
    assert not read_question(question).declares


# --- negation ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "no estoy perdido, entend\u00ed todo",
        "ya no me confundo, gracias",
        "con ese ejemplo no me pierdo",
        "ahora no me trabo",
        "ya no me cuesta entender las claves",
        "nunca me pierdo con esto",
        "tampoco estoy perdida",
        "ni me confundo",
        "no ando perdido",
        "ya no sigo con dudas",
        "para nada estoy confundido",
        "en ning\u00fan momento me perd\u00ed",
        "nunca más me pierdo",
        "no ya me confundo",
        "no es que estoy perdido",
        "no digo que me confunde, es largo",
        "tampoco es que me pierdo",
        "no es que no entiendo",
        "no hay nada que no entiendo",
        "no hace falta que me lo explicas de nuevo",
        "no necesito que me lo explicas de nuevo",
        "no, entiendo perfectamente",
        "No. Entiendo todo",
    ],
)
def test_a_denied_difficulty_is_not_a_declaration(text: str) -> None:
    assert not declares(text)


@pytest.mark.parametrize(
    "text",
    [
        "no, estoy perdido",
        "No. Me confunde la tercera forma normal",
        "no se, me pierdo",
        "no, no entiendo",
        "no no entiendo",
        "no solo me pierdo, adem\u00e1s me trabo",
        "no me confundo con eso, pero no entiendo los \u00edndices",
        "ya no estoy perdido en SQL pero me pierdo en redes",
        "\u00bfno me lo explicas de nuevo?",
        "no podes explicarlo mas facil?",
        "no, explicamelo de nuevo",
        "explic\u00e1melo m\u00e1s f\u00e1cil",
        "no me sale",
        "profe no me sale el ejercicio",
        "esto no me cierra, estoy perdido",
    ],
)
def test_a_difficulty_next_to_a_negation_still_declares(text: str) -> None:
    assert declares(text)


def test_known_limit_a_denial_after_the_phrase_is_not_read() -> None:
    """Documented, not wanted: the rule is a short list, not a grammar (docs/technical-debt.md)."""
    assert declares("¿estoy perdido? para nada")


def test_the_negation_lists_are_normalised() -> None:
    for entries in (
        catalogue.NEGATORS,
        catalogue.NEGATING_FRAMES,
        catalogue.REFUSALS,
        catalogue.REQUESTS,
    ):
        assert entries and len(set(entries)) == len(entries)
        for entry in entries:
            assert entry == " ".join(words(entry)), entry
    assert set(catalogue.REQUESTS) < set(catalogue.DECLARATIONS)
