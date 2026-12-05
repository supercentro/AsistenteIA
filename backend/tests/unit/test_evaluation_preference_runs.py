"""Runs of the preference evaluation: traceability and the guards of a forced preference.

Change student-preferences-real-model-evaluation, stage A (no provider call, no network).
"""

import json
from pathlib import Path

import pytest

from tests.evaluation.__main__ import main
from tests.evaluation.cases import golden_set_digest
from tests.evaluation.report import Header, render_markdown
from tests.evaluation.runner import describe_preference, ledger_note
from tests.unit.test_evaluation_cases import answerable, make_set
from tests.unit.test_evaluation_cli import APP_URL, KEY, OK_URL, tiny_set
from tests.unit.test_evaluation_guards_and_report import make_report as sample_report

ARGS = ["--mode", "answers", "--llm", "gemini", "--allow-real-llm", "--force-preference"]


def write_ledger(path: Path, authorised: int = 300, spent: int = 0) -> Path:
    path.write_text(
        json.dumps({"authorised_total": authorised, "spent": spent, "entries": []}),
        encoding="utf-8",
    )
    return path


def env(with_key: bool = True) -> dict[str, str]:
    values = {"TEST_DATABASE_URL": OK_URL, "DATABASE_URL": APP_URL}
    return {**values, "GOOGLE_API_KEY": KEY} if with_key else values


# --- the digest of the golden set -----------------------------------------------------------


def test_the_digest_is_stable_and_names_the_content(tmp_path: Path) -> None:
    root = make_set(tmp_path / "a", [answerable()])
    again = make_set(tmp_path / "b", [answerable()])

    assert golden_set_digest(root) == golden_set_digest(again)
    assert len(golden_set_digest(root)) == 64


def test_the_digest_changes_with_the_cases_the_version_or_a_document(tmp_path: Path) -> None:
    base = golden_set_digest(make_set(tmp_path / "base", [answerable()]))

    other_case = golden_set_digest(make_set(tmp_path / "c", [answerable("a2")]))
    other_version = golden_set_digest(make_set(tmp_path / "v", [answerable()], version="t-2"))
    edited = make_set(tmp_path / "d", [answerable()])
    (edited / "corpus" / "bio" / "plantas.md").write_text("Otro texto.\n", encoding="utf-8")

    assert len({base, other_case, other_version, golden_set_digest(edited)}) == 4


# --- what a run says it stored ----------------------------------------------------------------


def test_the_stored_option_is_described_in_a_fixed_order() -> None:
    assert describe_preference(()) == "none"
    assert describe_preference((("answer_length", "brief"),)) == "answer_length=brief"
    pair = (("explanation_style", "with_examples"), ("answer_length", "detailed"))
    assert describe_preference(pair) == "answer_length=detailed,explanation_style=with_examples"


def test_the_ledger_note_names_the_option_the_version_and_the_digest(tmp_path: Path) -> None:
    note = ledger_note("v0.2-draft", "ab" * 32, "gemini-x", (("answer_length", "brief"),))

    assert "answer_length=brief" in note
    assert "v0.2-draft" in note
    assert "abababababab" in note
    assert "gemini-x" in note
    assert "ab" * 32 not in note  # a shortened digest only


def test_the_header_and_the_markdown_carry_the_option_and_the_digest() -> None:
    base = sample_report()
    header = Header(
        **{
            **base.header.__dict__,
            "preference": "answer_length=brief",
            "golden_set_digest": "cd" * 32,
        }
    )
    text = render_markdown(type(base)(**{**base.__dict__, "header": header}))

    assert "Stored preference: answer_length=brief" in text
    assert "Golden set digest: " + "cd" * 32 in text


def test_a_header_without_the_new_fields_still_reads_as_no_preference() -> None:
    header = sample_report().header

    assert header.preference == "none"
    assert header.golden_set_digest == ""


# --- the guards of a forced preference with the real model ---------------------------------


def test_a_forced_preference_with_the_real_model_needs_the_answers_mode(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger = write_ledger(tmp_path / "ledger.json")

    code = main(
        [
            "--llm", "gemini", "--allow-real-llm", "--ledger", str(ledger),
            "--force-preference", "answer_length=brief", "--golden-set", str(tiny_set(tmp_path)),
        ],
        env(),
    )  # fmt: skip

    assert code == 2
    assert "answers mode" in capsys.readouterr().err


def test_a_forced_preference_with_the_real_model_needs_the_allow_flag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger = write_ledger(tmp_path / "ledger.json")

    code = main(
        [
            "--mode", "answers", "--llm", "gemini", "--ledger", str(ledger),
            "--force-preference", "answer_length=brief", "--golden-set", str(tiny_set(tmp_path)),
        ],
        env(),
    )  # fmt: skip

    assert code == 2
    assert "allow-real-llm" in capsys.readouterr().err


def test_a_forced_preference_with_the_real_model_needs_a_ledger(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main([*ARGS, "answer_length=brief", "--golden-set", str(tiny_set(tmp_path))], env())

    assert code == 2
    assert "--ledger is required" in capsys.readouterr().err


def test_the_independent_ledger_with_nothing_authorised_stops_every_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger = write_ledger(tmp_path / "ledger.json", authorised=0, spent=0)

    code = main(
        [
            *ARGS, "answer_length=brief", "--ledger", str(ledger),
            "--golden-set", str(tiny_set(tmp_path)),
        ],
        env(),
    )  # fmt: skip

    assert code == 2
    assert "budget" in capsys.readouterr().err
    assert json.loads(ledger.read_text(encoding="utf-8"))["spent"] == 0


def test_a_forced_preference_with_the_real_model_passes_every_guard_with_authorisation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # The run reaches its first database connection (the host of the fake URL does not exist), which
    # comes after every guard and before any model request: it proves that the guards accepted
    # the combination, and no request or ledger reservation was made.
    ledger = write_ledger(tmp_path / "ledger.json")

    code = main(
        [
            *ARGS, "explanation_style=step_by_step", "--ledger", str(ledger),
            "--golden-set", str(tiny_set(tmp_path)), "--embedder", "fake",
        ],
        env(with_key=False),
    )  # fmt: skip

    captured = capsys.readouterr().err
    assert code == 2
    assert "unexpected failure (OperationalError)" in captured
    assert "failed to resolve host" in captured  # the first connection, after every guard
    assert "refused" not in captured
    assert json.loads(ledger.read_text(encoding="utf-8"))["spent"] == 0


@pytest.mark.parametrize(
    "raw", ["answer_length=long", "style=brief", "answer_length=brief,answer_length=detailed"]
)
def test_an_option_outside_the_closed_choices_is_still_refused_with_the_real_model(
    tmp_path: Path, raw: str, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger = write_ledger(tmp_path / "ledger.json")

    code = main(
        [*ARGS, raw, "--ledger", str(ledger), "--golden-set", str(tiny_set(tmp_path))], env()
    )

    assert code == 2
    assert "--force-preference" in capsys.readouterr().err
