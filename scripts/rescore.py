#!/usr/bin/env python3
"""Recount every score from the answers in this repository. Standard library only, no network, no model calls.

    python3 scripts/rescore.py            prints the scores (a few seconds)
    python3 scripts/rescore.py --write    also rewrites results/summary.json

The metric functions follow utils/eval_other_utils.py and llm_based_eval/ of MemoryAgentBench (commit 477003a, MIT).
"""
import json, re, string, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICL = ["icl_trec_fine_6400shot_balance", "icl_banking77_5900shot_balance", "icl_clinic150_7050shot_balance",
       "icl_nlu_8296shot_balance", "icl_trec_coarse_6600shot_balance"]


def load(name):
    return [json.loads(line) for line in open(ROOT / "results" / f"{name}.jsonl", encoding="utf-8")]


def mean(values):
    values = list(values)
    return sum(values) / len(values)


# Text matching, as in the benchmark ---------------------------------------------------------------------------------
def normalize(text):
    text = "".join(c for c in text.lower() if c not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", text).split())


def flat(gold):
    if isinstance(gold, str):
        return [gold]
    return [g for part in gold for g in part] if gold and isinstance(gold[0], list) else gold


def exact(answer, gold):
    return any(normalize(answer) == normalize(g) for g in flat(gold))


def substring(answer, gold):
    return any(normalize(g) in normalize(answer) for g in flat(gold))


def label(answer):
    return re.sub(r"(?i)^\s*label:\s*", "", answer.strip())


def answer_field(answer):
    found = re.search(r'"answer"\s*:\s*"((?:[^"\\]|\\.)*)"', answer)
    return found.group(1) if found else ""


# Films: recall@k after matching each title to the closest one in the benchmark's list --------------------------------
def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]


def film_name(text):
    text = text.split("/")[-1].replace("_", " ").replace("-", " ").replace(">", " ")
    return re.sub(r"\s+", " ", re.sub(r"\([^()]*\)", "", text)).strip()


FILMS = {}


def films():
    if not FILMS:
        by_id = {i: film_name(n) for n, i in json.load(open(ROOT / "data" / "entity2id.json", encoding="utf-8")).items()}
        titles, lower = sorted(set(by_id.values())), {}
        for t in titles:
            lower.setdefault(t.lower(), t)
        FILMS.update(by_id=by_id, titles=titles, lower=lower)
    return FILMS


def nearest(name):
    """Closest title. Ties go to the first in alphabetical order (the benchmark's order for ties is random)."""
    f, name = films(), name.lower()
    if name in f["lower"]:
        return f["lower"][name]
    best = (10 ** 9, "")
    for t in sorted(f["titles"], key=lambda t: abs(len(t) - len(name))):
        if abs(len(t) - len(name)) > best[0]:
            break
        best = min(best, (distance(name, t.lower()), t))
    return best[1]


def film_recall(row):
    text = row["answer"]
    items = text.split("1.", 1)[1] if "1." in text else text.replace(",", "\n")
    names = []
    for item in items.split("\n")[:10]:
        item = re.sub(r"\([^()]*\)", "", item.strip())
        item = re.sub(r"^(?:\d+[\.\)、]?\s*[\-\—\–]?\s*)?", "", item)
        names.append(nearest(re.sub(r"\s+", " ", item).strip()))
    gold = [films()["by_id"][int(i)] for i in row["gold"]]
    return [mean(g in names[:k] for g in gold) for k in (1, 5, 10)]


# Novels: fluency x F1, from the judge's replies ----------------------------------------------------------------------
def parse_json(text):
    found = re.findall(r"\{.*?\}", text, re.DOTALL)
    try:
        return json.loads(found[-1])
    except (IndexError, ValueError):
        return json.loads(re.findall(r"(?:```json)(.+)(?:```)", text, re.DOTALL)[-1])


def novel(row):
    f, r, p = (parse_json(row[k]) for k in ("fluency_reply", "recall_reply", "precision_reply"))
    rec = r["recall"] / row["key_points"] if row["key_points"] else 0
    pre = p["precision"] / p["sentence_count"] if p["sentence_count"] else 0
    return f["fluency"] * 2 * rec * pre / (rec + pre) if rec + pre else 0, rec, pre, f["fluency"]


def groups(s, fc):
    g = {"accurate_retrieval": mean([s["ruler_qa1_197K"], s["ruler_qa2_421K"], s["longmemeval_s"], s["eventqa_full"]]),
         "test_time_learning": mean([mean(s[n] for n in ICL), s["recsys_redial_full"]]),
         "long_range_understanding": mean([s["infbench_sum_eng_shots2"], s["detective_qa"]]),
         "conflict_resolution": mean(fc)}
    return {**g, "overall": mean(g.values())}


def main():
    s, n = {}, {}
    for name in ["ruler_qa1_197K", "ruler_qa2_421K", "eventqa_full", "factconsolidation_sh_262k", "factconsolidation_mh_262k"]:
        rows = load(name)
        ok = (lambda r: all(g.lower() in r["answer"].lower() for g in flat(r["gold"]))) if "eventqa" in name else \
             (lambda r: substring(r["answer"], r["gold"]))
        s[name], n[name] = 100 * mean(ok(r) for r in rows), len(rows)
    for name in ICL:
        rows = load(name)
        s[name], n[name] = 100 * mean(exact(label(r["answer"]), r["gold"]) for r in rows), len(rows)
    rows = load("detective_qa")
    s["detective_qa"], n["detective_qa"] = 100 * mean(exact(answer_field(r["answer"]), r["gold"]) for r in rows), len(rows)
    raw = 100 * mean(exact(r["answer"], r["gold"]) for name in ICL for r in load(name)), 100 * mean(exact(r["answer"], r["gold"]) for r in rows)
    rows = load("judge_longmemeval")
    assert {r["id"] for r in rows} == {r["id"] for r in load("longmemeval_s")}
    s["longmemeval_s"], n["longmemeval_s"] = 100 * mean("yes" in r["reply"].lower() for r in rows), len(rows)
    rows = load("judge_infbench")
    assert {r["id"] for r in rows} == {r["id"] for r in load("infbench_sum_eng_shots2")}
    f1, rec, pre, flu = (100 * mean(c) for c in zip(*map(novel, rows)))
    s["infbench_sum_eng_shots2"], n["infbench_sum_eng_shots2"] = f1, len(rows)
    rows = load("recsys_redial_full")
    with ProcessPoolExecutor(4) as pool:
        r1, r5, r10 = (100 * mean(c) for c in zip(*pool.map(film_recall, rows, chunksize=10)))
    s["recsys_redial_full"], n["recsys_redial_full"] = r5, len(rows)
    latest = json.load(open(ROOT / "data" / "factconsolidation_latest_answers.json", encoding="utf-8"))
    audit = [100 * mean(substring(r["answer"], latest[r["qa_pair_id"]] or r["gold"]) for r in load(f"factconsolidation_{h}_262k")) for h in ("sh", "mh")]

    fc = [s["factconsolidation_sh_262k"], s["factconsolidation_mh_262k"]]
    main_table = groups(s, fc)
    raw_table = groups({**s, **{k: raw[0] for k in ICL}, "detective_qa": raw[1]}, fc)
    summary = {
        "questions": sum(n.values()),
        "groups": {k: round(v, 2) for k, v in main_table.items()},
        "sources": {k: {"questions": n[k], "score": round(v, 2)} for k, v in s.items()},
        "recsys_recall": {"@1": round(r1, 2), "@5": round(r5, 2), "@10": round(r10, 2)},
        "infbench": {"f1": round(f1, 2), "recall": round(rec, 2), "precision": round(pre, 2), "fluency": round(flu, 2)},
        "factconsolidation_latest_answers": {"single_hop": audit[0], "multi_hop": audit[1]},
        "overall_with_raw_exact_match": round(raw_table["overall"], 2)}
    print(json.dumps(summary, indent=2))
    path = ROOT / "results" / "summary.json"
    if "--write" in sys.argv:
        path.write_text(json.dumps(summary, indent=2) + "\n")
    assert json.loads(path.read_text()) == summary, "results/summary.json does not match the answers"
    print("\nresults/summary.json matches the answers.\n")
    print(f"{'System':24s}{'AR':>7s}{'TTL':>7s}{'LRU':>7s}{'CR':>7s}{'Overall':>9s}")
    keys = ["accurate_retrieval", "test_time_learning", "long_range_understanding", "conflict_resolution", "overall"]
    table = [("SAWM & Basira", main_table)] + [(c["system"], c["groups"]) for c in json.load(open(ROOT / "comparison" / "published.json"))["systems"]]
    for name, g in table:
        print(f"{name:24s}" + "".join(f"{g[k]:{w}.1f}" if g[k] is not None else " " * (w - 1) + "-" for k, w in zip(keys, (7, 7, 7, 7, 9))))


if __name__ == "__main__":
    main()
