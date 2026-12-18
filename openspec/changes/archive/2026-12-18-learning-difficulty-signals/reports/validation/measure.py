"""Measure the declaration signal once on a labelled set. Written before the held-out set existed.

    python measure.py SENTENCES.json CONVERSATIONS.json [--errors]

Unit for conversations: one student, topic and conversation. Bar: precision >= 0.8 with at least
30 positive predictions (validation protocol).
"""

import collections
import hashlib
import json
import math
import pathlib
import sys

import reference_rules as r

HERE = pathlib.Path(__file__).resolve().parent


def wilson(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if not total:
        return float("nan"), float("nan")
    p, n = hits / total, total
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return middle - half, middle + half


def report(title, pairs):
    """pairs: (predicted, truth, kind, identifier)."""
    count = collections.Counter((p, t) for p, t, _, _ in pairs)
    tp, fp, fn, tn = count[True, True], count[True, False], count[False, True], count[False, False]
    positive = tp + fp
    low, high = wilson(tp, positive)
    print(f"\n== {title}")
    print(f"TP {tp}  FP {fp}  FN {fn}  TN {tn}  | positive predictions {positive}")
    precision = tp / positive if positive else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    print(f"precision {precision:.3f} (95 % Wilson {low:.2f} to {high:.2f}) | recall {recall:.3f}")
    for label, wanted in (("false positives", (True, False)), ("false negatives", (False, True))):
        kinds = collections.Counter(k for p, t, k, _ in pairs if (p, t) == wanted)
        print(f"{label} by kind: {dict(kinds)}")
        if "--errors" in sys.argv:
            print("   ", [i for p, t, _, i in pairs if (p, t) == wanted])
    return precision, positive


def main():
    sentences, conversations = (pathlib.Path(a) for a in sys.argv[1:3])
    for line in (HERE / "frozen.sha256").read_text().split("\n"):
        if line.strip():
            digest, name = line.split(" ", 1)
            actual = hashlib.sha256((HERE / name.strip().lstrip("*")).read_bytes()).hexdigest()
            print(f"frozen {name.strip().lstrip('*')}: {'unchanged' if actual == digest else 'CHANGED'}")
    items = json.loads(sentences.read_text(encoding="utf-8"))["items"]
    report(f"sentences n={len(items)}",
           [(r.declares(i["text"]), i["declares"], i.get("kind", "-"), i["id"]) for i in items])
    items = json.loads(conversations.read_text(encoding="utf-8"))["items"]
    pairs = []
    for item in items:
        _, signalled = r.student_topics([[tuple(t) for t in item["turns"]]])
        for topic in sorted(signalled | set(item["struggle"])):
            pairs.append((topic in signalled, topic in item["struggle"], item.get("kind", "-"),
                          f"{item['id']}:{topic}"))
    print("\nconversations by kind:", dict(collections.Counter(i.get("kind", "-") for i in items)))
    precision, positive = report(f"conversations n={len(items)} (student x topic x conversation)", pairs)
    stated = [p for p in pairs if p[2] != "silent"]
    report("same, without the 'silent' kind (difficulty never stated)", stated)
    verdict = "NOT SHOWN" if positive < 30 else "PASS" if precision >= 0.8 else "FAIL"
    print(f"\nPROTOCOL VERDICT (conversations): {verdict}")


main()
