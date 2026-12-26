"""Reads the quality results shipped with the backend (change `ai-quality-dashboard`).

A file that cannot be served is counted and left out; the log never holds any of its content.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from app.schemas.rag_quality import (
    Calibration,
    Manifest,
    ManifestRun,
    Presentation,
    StoredResult,
)

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[1] / "quality_data"
MANIFEST = "index.json"
MAX_FILE_BYTES = 2_000_000
# ValueError covers invalid JSON, encodings and Pydantic; RecursionError a deeply nested file.
_UNREADABLE = (OSError, ValueError, RecursionError)


@dataclass(frozen=True)
class StoredRun:
    result: StoredResult
    baseline: bool
    presentation: Presentation


Calibrations = dict[tuple[str, str], Calibration]  # by (series, metric)


@dataclass(frozen=True)
class StoredQuality:
    runs: list[StoredRun]
    calibrations: Calibrations
    unreadable: int


class RagQualityRepository:
    def __init__(self, folder: Path = DATA_DIR) -> None:
        self._folder = folder

    def load(self) -> StoredQuality:
        try:
            manifest = Manifest.model_validate_json(self._read(MANIFEST))
        except _UNREADABLE as error:
            logger.warning("quality manifest unreadable (%s)", type(error).__name__)
            return StoredQuality(runs=[], calibrations={}, unreadable=1)

        runs: dict[str, StoredRun] = {}
        unreadable = 0
        for position, raw in enumerate(manifest.runs):
            try:
                run = self._run(raw)
                if run.result.run_id in runs:
                    raise ValueError("duplicate run")
            except _UNREADABLE as error:
                logger.warning("quality run %d unreadable (%s)", position, type(error).__name__)
                unreadable += 1
                continue
            runs[run.result.run_id] = run
        calibrations = self._calibrations(manifest.calibrations)
        return StoredQuality(list(runs.values()), calibrations, unreadable)

    def _calibrations(self, entries: list[object]) -> Calibrations:
        """A bad or repeated entry is ignored: its series reads as uncalibrated, the safe side."""
        found: dict[tuple[str, str], list[Calibration]] = {}
        for position, raw in enumerate(entries):
            try:
                entry = Calibration.model_validate_json(json.dumps(raw))
            except _UNREADABLE as error:
                logger.warning(
                    "quality calibration %d ignored (%s)", position, type(error).__name__
                )
                continue
            found.setdefault((entry.series, entry.metric), []).append(entry)
        return {key: values[0] for key, values in found.items() if len(values) == 1}

    def _run(self, raw: object) -> StoredRun:
        entry = ManifestRun.model_validate_json(json.dumps(raw))
        if entry.file == MANIFEST:
            raise ValueError("the manifest is not a result")
        return StoredRun(
            result=StoredResult.model_validate_json(self._read(entry.file)),
            baseline=entry.baseline,
            presentation=entry.presentation,
        )

    def _read(self, name: str) -> str:
        with (self._folder / name).open("rb") as file:
            content = file.read(MAX_FILE_BYTES + 1)
        if len(content) > MAX_FILE_BYTES:
            raise ValueError("file too large")
        return content.decode("utf-8")
