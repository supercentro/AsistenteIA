"""Disposable check of the written rules of design.md against the labelled examples. Not product code."""

import json
import pathlib
import re
import sys
import unicodedata

BASE = pathlib.Path(__file__).resolve().parents[2] / "examples"
CATALOGUE = json.loads((BASE / "catalogue.json").read_text(encoding="utf-8"))
GAP, CHAIN = 30, 4


def words(text):
    plain = unicodedata.normalize("NFKD", text)
    plain = "".join(c for c in plain if not unicodedata.combining(c)).casefold()
    return re.sub(r"[^a-z0-9]+", " ", plain).split()


def spans(tokens, entries):
    found = set()
    for entry in (e.split() for e in entries):
        for start in range(len(tokens) - len(entry) + 1):
            if tokens[start : start + len(entry)] == entry:
                found.update(range(start, start + len(entry)))
    return found


def declared(tokens):
    excluded = spans(tokens, CATALOGUE["excluded_phrases"])
    found = set()
    for entry in (e.split() for e in CATALOGUE["declarations"]):
        for start in range(len(tokens) - len(entry) + 1):
            here = set(range(start, start + len(entry)))
            if tokens[start : start + len(entry)] == entry and not here <= excluded:
                found |= here
    return found


def declares(text):
    return bool(declared(words(text)))


def context_dependent(text):
    tokens = words(text)
    covered = declared(tokens)
    phrase = spans(tokens, CATALOGUE["context_dependent"])
    rest = [t for i, t in enumerate(tokens) if i not in covered | phrase and t not in CATALOGUE["filler"]]
    return bool(tokens) and bool(covered | phrase) and not rest


def signals(turns):
    previous, previous_minute, run, result = set(), None, {}, {}
    for minute, text, cited in turns:
        close = previous_minute is not None and minute - previous_minute <= GAP
        inherited = previous if close else set()
        if context_dependent(text):
            topics = set(inherited)
        else:
            topics = set(cited)
        run = {t: (run.get(t, 0) + 1 if close and t in previous else 1) for t in topics}
        for topic in topics:
            if declares(text):
                result[topic] = "declaration"
            elif run[topic] >= CHAIN:
                result.setdefault(topic, "chain")
        previous, previous_minute = topics, minute
    return result


def rates(pairs):
    tp = sum(1 for predicted, truth in pairs if predicted and truth)
    fp = sum(1 for predicted, truth in pairs if predicted and not truth)
    fn = sum(1 for predicted, truth in pairs if not predicted and truth)
    precision = tp / (tp + fp) if tp + fp else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    return f"TP {tp} FP {fp} FN {fn} | precision {precision:.2f} recall {recall:.2f}"


def main(declaration_file, conversation_file):
    items = json.loads(pathlib.Path(declaration_file).read_text(encoding="utf-8"))["items"]
    print(f"declarations n={len(items)}:", rates([(declares(i["text"]), i["declares"]) for i in items]))
    print("  false positives:", [i["id"] for i in items if declares(i["text"]) and not i["declares"]])
    print("  false negatives:", [i["id"] for i in items if not declares(i["text"]) and i["declares"]])
    conversations = json.loads(pathlib.Path(conversation_file).read_text(encoding="utf-8"))["items"]
    mismatch, by_rule, overall = [], {"declaration": [], "chain": []}, []
    for item in conversations:
        got = signals(item["turns"])
        if "expect" in item and got != item["expect"]:
            mismatch.append((item["id"], item["expect"], got))
        topics = set(got) | set(item["struggle"])
        overall += [(t in got, t in item["struggle"]) for t in topics]
        for topic, rule in got.items():
            by_rule[rule].append((True, topic in item["struggle"]))
    print(f"conversations n={len(conversations)} | rules differ from `expect`:", mismatch)
    print("  against the human reading (student x topic):", rates(overall))
    for rule, pairs in by_rule.items():
        good = sum(truth for _, truth in pairs)
        print(f"  precision of {rule}: {good}/{len(pairs)}")


if __name__ == "__main__":
    here = sys.argv[1:]
    main(*(here or [BASE / "declarations.json", BASE / "conversations.json"]))
