"""Reference answers: only those the owner approved are ever used."""

import hashlib
import json
from collections.abc import Mapping, Set
from dataclasses import dataclass, field
from pathlib import Path

from tests.evaluation.safety import HarnessRefusedError

STATUSES = {"approved", "pending", "rejected"}


@dataclass(frozen=True)
class References:
    version: str
    entries: Mapping[str, tuple[str, str]]  # case id -> (status, text)
    # case id -> a follow-up rewritten to be understood alone; approved with its reference
    standalone: Mapping[str, str] = field(default_factory=dict)
    # case id -> why the material covers the question only partly; shown, never judged
    material_notes: Mapping[str, str] = field(default_factory=dict)

    def material_note(self, case_id: str) -> str | None:
        return self.material_notes.get(case_id)

    def approved(self, case_id: str) -> str | None:
        status, text = self.entries.get(case_id, ("pending", ""))
        return text if status == "approved" else None

    def approved_standalone(self, case_id: str) -> str | None:
        return None if self.approved(case_id) is None else self.standalone.get(case_id)

    @property
    def digest(self) -> str:
        """Fingerprint of the approved texts: judged figures compare only when it is the same."""
        approved = {key: self.approved(key) for key in self.entries if self.approved(key)}
        approved |= {
            f"{key} standalone": text
            for key in self.entries
            if (text := self.approved_standalone(key))
        }
        body = json.dumps(approved, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(body.encode("utf-8")).hexdigest()


def load_references(path: Path, known_ids: Set[str]) -> References:
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        version = str(body["version"])
        entries = {
            str(key): (str(item["status"]), str(item["text"]))
            for key, item in body["references"].items()
        }
        standalone = {
            str(key): str(item["standalone"])
            for key, item in body["references"].items()
            if "standalone" in item
        }
        notes = {
            str(key): str(item["material_note"])
            for key, item in body["references"].items()
            if "material_note" in item
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise HarnessRefusedError(f"the references {path.name!r} are missing or invalid") from None
    for case_id, (status, text) in entries.items():
        if case_id not in known_ids:
            raise HarnessRefusedError(f"reference of an unknown case: {case_id}")
        if status not in STATUSES or not text.strip():
            raise HarnessRefusedError(f"reference of {case_id}: unknown status or empty text")
    for case_id, text in standalone.items():
        if not text.strip():
            raise HarnessRefusedError(f"reference of {case_id}: empty standalone question")
    for case_id, text in notes.items():
        if not text.strip():
            raise HarnessRefusedError(f"reference of {case_id}: empty material note")
    return References(version, entries, standalone, notes)
