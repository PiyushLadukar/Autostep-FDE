"""Scoring for task discovery. Reads ground truth. Discovery code must never import this module's label loaders.

A discovered task is a dict: {"name": str, "event_ids": set[int], "est_weekly_cost": float, "est_fix": str (optional)}

Matching rule (decided BEFORE running anything, do not tune it to make scores look better):
  discovered task g matches planted task T if
    purity(g, T)   = events of g labelled T / events in g          >= 0.60
    coverage(g, T) = events of g labelled T / all events labelled T >= 0.50
"""
import csv
import json
import statistics
from collections import Counter, defaultdict

PURITY, COVERAGE = 0.60, 0.50
WEEKS = 4


def load_truth(root="."):
    labels = {}
    with open(f"{root}/data/labels.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            labels[int(r["event_id"])] = r["true_task_id"]
    key = json.load(open(f"{root}/answer_key.json", encoding="utf-8"))["tasks"]
    return labels, {k["task_id"]: k for k in key}


def majority_task(g_ids, labels):
    c = Counter(labels[i] for i in g_ids)
    task, n = c.most_common(1)[0]
    return task, n / len(g_ids)


def score(discovered, labels, key, top_k=3):
    task_sizes = Counter(labels.values())
    matched = {}                       # planted task -> discovered task index
    good_groups = 0
    for gi, g in enumerate(discovered):
        ids = g["event_ids"]
        if not ids:
            continue
        t, purity = majority_task(ids, labels)
        if t == "NONE" or purity < PURITY:
            continue
        coverage = sum(1 for i in ids if labels[i] == t) / task_sizes[t]
        if coverage >= COVERAGE and t not in matched:
            matched[t] = gi
            good_groups += 1

    recall = len(matched) / len(key)
    precision = good_groups / len(discovered) if discovered else 0.0

    errs = []
    for t, gi in matched.items():
        true = key[t]["true_weekly_cost_usd"]
        errs.append(abs(discovered[gi]["est_weekly_cost"] - true) / true)
    cost_err = statistics.median(errs) if errs else None

    # top-k overlap: take the discovered tasks ranked by estimated cost, map each by majority label (purity only)
    ranked = sorted(discovered, key=lambda g: -g["est_weekly_cost"])[:top_k]
    found = set()
    for g in ranked:
        if g["event_ids"]:
            t, p = majority_task(g["event_ids"], labels)
            if t != "NONE" and p >= PURITY:
                found.add(t)
    true_top = {t for t, k in key.items() if k["true_cost_rank"] <= top_k}
    overlap = len(found & true_top)

    return {"task_recall": round(recall, 3), "task_precision": round(precision, 3),
            "median_cost_error": None if cost_err is None else round(cost_err, 3),
            f"top{top_k}_overlap": f"{overlap}/{top_k}", "tasks_matched": sorted(matched)}


def score_fixes(discovered, labels, key):
    """Recommendation quality (Day 4). Needs each discovered task to carry est_fix (recommend.apply).
    fix_accuracy      = matched tasks whose recommended fix equals the answer key's best_fix
    over_automation   = of matched tasks whose best fix is NOT 'AGENT', how many were recommended AGENT
    false_agent_tasks = unmatched discovered groups (not a planted task) that were recommended AGENT"""
    task_sizes = Counter(labels.values())
    matched = {}
    for g in discovered:
        ids = g["event_ids"]
        if not ids:
            continue
        t, purity = majority_task(ids, labels)
        if t == "NONE" or purity < PURITY or t in matched:
            continue
        if sum(1 for i in ids if labels[i] == t) / task_sizes[t] >= COVERAGE:
            matched[t] = g
    ok = sum(1 for t, g in matched.items() if g["est_fix"] == key[t]["best_fix"])
    non_agent = [t for t in matched if key[t]["best_fix"] != "AGENT"]
    over = sum(1 for t in non_agent if matched[t]["est_fix"] == "AGENT")
    unmatched = [g for g in discovered if all(g is not m for m in matched.values())]
    return {"fix_accuracy": round(ok / len(matched), 3) if matched else None,
            "over_automation": round(over / len(non_agent), 3) if non_agent else None,
            "false_agent_tasks": sum(1 for g in unmatched if g["est_fix"] == "AGENT"),
            "wrong_fixes": {t: [matched[t]["est_fix"], key[t]["best_fix"]] for t in matched if matched[t]["est_fix"] != key[t]["best_fix"]}}
