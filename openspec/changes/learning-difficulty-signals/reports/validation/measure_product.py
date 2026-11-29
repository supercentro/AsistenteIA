"""Measure the PRODUCT rules once on a labelled set. Written before the set existed.

    python measure_product.py SENTENCES.json CONVERSATIONS.json [--errors]

Unit for conversations: one student, topic and conversation (validation protocol). Bar, unchanged:
precision >= 0.8 with at least 30 positive predictions. Nothing is tuned after reading the result.
"""

import collections
import json
import math
import pathlib
import sys
from datetime import UTC, datetime, timedelta

sys.path.insert(0, "/repo/backend")
from app.services.signal_catalogue import VERSION  # noqa: E402
from app.services.signal_rules import Turn, attribute, read_question  # noqa: E402

START = datetime(2026, 3, 2, 10, 0, tzinfo=UTC)
ERRORS = "--errors" in sys.argv


def wilson(hits: int, total: int, z: float = 1.96) -> str:
    if not total:
        return "-"
    p = hits / total
    middle = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return f"{middle - half:.2f} to {middle + half:.2f}"


def report(title: str, rows: list[tuple[bool, bool, str, str]]) -> tuple[float, int]:
    """rows: (predicted, truth, kind, identifier)."""
    count = collections.Counter((p, t) for p, t, _, _ in rows)
    tp, fp, fn, tn = count[True, True], count[True, False], count[False, True], count[False, False]
    positive = tp + fp
    precision = tp / positive if positive else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    print(f"\n== {title}")
    print(f"TP {tp} FP {fp} FN {fn} TN {tn} | positives {positive} | precision {precision:.3f} "
          f"(95 % Wilson {wilson(tp, positive)}) | recall {recall:.3f}")
    return precision, positive


def main() -> None:
    sentences, conversations = (pathlib.Path(a) for a in sys.argv[1:3])
    print("catalogue", VERSION)
    items = json.loads(sentences.read_text(encoding="utf-8-sig"))["items"]
    rows = [(read_question(i["text"]).declares, bool(i["declares"]), i["kind"], i["id"], bool(i.get("ambiguous")))
            for i in items]
    report(f"sentences, all n={len(rows)}", [r[:4] for r in rows])
    report("sentences not marked ambiguous", [r[:4] for r in rows if not r[4]])
    print("\nby kind: n | labelled yes | predicted yes | false positives | false negatives")
    for kind in sorted({r[2] for r in rows}):
        of = [r for r in rows if r[2] == kind]
        print(f"  {kind:22} {len(of):3} | {sum(r[1] for r in of):3} | {sum(r[0] for r in of):3} | "
              f"{sum(r[0] and not r[1] for r in of):3} | {sum(r[1] and not r[0] for r in of):3}")
    if ERRORS:
        texts = {i["id"]: i["text"] for i in items}
        for predicted, truth, kind, identifier, ambiguous in rows:
            if predicted != truth and kind in ("denies", "negation_but_trouble", "asks_again"):
                print("   ", "FP" if predicted else "FN", kind, "ambiguous" if ambiguous else "",
                      repr(texts[identifier][:160]))
    items = json.loads(conversations.read_text(encoding="utf-8-sig"))["items"]
    pairs = []
    for item in items:
        turns = []
        for minute, text, cited in item["turns"]:
            reading = read_question(text)
            turns.append(Turn(START + timedelta(minutes=minute), reading.declares,
                              reading.context_dependent, frozenset(cited)))
        signalled = {t for one, found in zip(turns, attribute(turns), strict=True) if one.declares for t in found}
        for topic in sorted(signalled | set(item["struggle"])):
            pairs.append((topic in signalled, topic in item["struggle"], item["kind"], f"{item['id']}:{topic}"))
    precision, positive = report(f"conversations n={len(items)} (student x topic x conversation)", pairs)
    report("same, without the 'silent' kind", [p for p in pairs if p[2] != "silent"])
    for kind in sorted({p[2] for p in pairs}):
        of = [p for p in pairs if p[2] == kind]
        print(f"  {kind:8} predicted {sum(p[0] for p in of):3} | false positives "
              f"{sum(p[0] and not p[1] for p in of):3} | missed {sum(p[1] and not p[0] for p in of):3}")
    verdict = "NOT SHOWN" if positive < 30 else "PASS" if precision >= 0.8 else "FAIL"
    print(f"\nPROTOCOL VERDICT (conversations): {verdict}")


main()
