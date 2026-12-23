import json
from pathlib import Path

import pytest

from tests.evaluation.judge.references import load_references
from tests.evaluation.safety import HarnessRefusedError


def write(tmp_path: Path, entries: dict[str, dict[str, str]]) -> Path:
    path = tmp_path / "refs.json"
    path.write_text(json.dumps({"version": "v1", "references": entries}), encoding="utf-8")
    return path


def test_only_approved_references_are_used(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        {
            "a1": {"status": "approved", "text": "uno"},
            "a2": {"status": "pending", "text": "dos"},
            "a3": {"status": "rejected", "text": "tres"},
        },
    )
    refs = load_references(path, {"a1", "a2", "a3", "a4"})
    assert refs.version == "v1"
    assert refs.approved("a1") == "uno"
    assert refs.approved("a2") is None
    assert refs.approved("a3") is None
    assert refs.approved("a4") is None  # missing


def test_the_digest_covers_only_the_approved_texts(tmp_path: Path) -> None:
    entries = {
        "a1": {"status": "approved", "text": "uno"},
        "a2": {"status": "pending", "text": "x"},
    }
    first = load_references(write(tmp_path, entries), {"a1", "a2"}).digest
    entries["a2"]["text"] = "otro"
    assert load_references(write(tmp_path, entries), {"a1", "a2"}).digest == first
    entries["a1"]["text"] = "cambiado"
    assert load_references(write(tmp_path, entries), {"a1", "a2"}).digest != first


@pytest.mark.parametrize(
    "entries",
    [
        {"zz": {"status": "approved", "text": "uno"}},
        {"a1": {"status": "maybe", "text": "uno"}},
        {"a1": {"status": "approved", "text": "  "}},
    ],
)
def test_bad_references_are_refused(tmp_path: Path, entries: dict[str, dict[str, str]]) -> None:
    with pytest.raises(HarnessRefusedError):
        load_references(write(tmp_path, entries), {"a1"})


@pytest.mark.parametrize("content", [None, "not json", '{"version": "v1"}'])
def test_a_missing_or_unreadable_file_is_refused(tmp_path: Path, content: str | None) -> None:
    path = tmp_path / "refs.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    with pytest.raises(HarnessRefusedError, match="missing or invalid"):
        load_references(path, {"a1"})


def test_the_published_file_names_only_cases_of_the_golden_set() -> None:
    from tests.evaluation.cases import golden_set_digest, load_golden_set

    base = Path(__file__).resolve().parents[1] / "evaluation"
    golden = load_golden_set(base / "golden_set")
    wanted = {c.id for c in golden.cases if c.model and c.kind in {"answerable", "follow_up"}}
    data = json.loads((base / "references" / "v0.2.json").read_text(encoding="utf-8"))
    assert set(data["references"]) == wanted and len(wanted) == 32
    load_references(base / "references" / "v0.2.json", {c.id for c in golden.cases})
    assert golden_set_digest(golden.root).startswith("568aef76a3d0")


def test_the_standalone_question_of_a_follow_up_needs_the_same_approval(tmp_path: Path) -> None:
    entries = {"a1": {"status": "pending", "text": "uno", "standalone": "¿Qué es eso?"}}
    pending = load_references(write(tmp_path, entries), {"a1"})
    assert pending.approved_standalone("a1") is None
    entries["a1"]["status"] = "approved"
    approved = load_references(write(tmp_path, entries), {"a1"})
    assert approved.approved_standalone("a1") == "¿Qué es eso?"
    entries["a1"]["standalone"] = "¿Qué es otra cosa?"
    assert load_references(write(tmp_path, entries), {"a1"}).digest != approved.digest
    entries["a1"]["standalone"] = " "
    with pytest.raises(HarnessRefusedError):
        load_references(write(tmp_path, entries), {"a1"})


def test_a_note_of_partial_material_coverage_is_read_and_changes_no_digest(tmp_path: Path) -> None:
    entries = {"a1": {"status": "approved", "text": "uno"}}
    plain = load_references(write(tmp_path, entries), {"a1"})
    assert plain.material_note("a1") is None
    entries["a1"]["material_note"] = "The material says only part of it."
    noted = load_references(write(tmp_path, entries), {"a1"})
    assert noted.material_note("a1") == "The material says only part of it."
    assert noted.digest == plain.digest
    entries["a1"]["material_note"] = " "
    with pytest.raises(HarnessRefusedError):
        load_references(write(tmp_path, entries), {"a1"})


def test_the_owner_approved_every_published_reference_and_marked_follow_03() -> None:
    from tests.evaluation.cases import load_golden_set

    base = Path(__file__).resolve().parents[1] / "evaluation"
    ids = {c.id for c in load_golden_set(base / "golden_set").cases}
    refs = load_references(base / "references" / "v0.2.json", ids)
    assert [key for key in refs.entries if refs.approved(key) is None] == []
    assert [key for key in refs.entries if refs.material_note(key)] == ["follow-03"]
