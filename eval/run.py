"""Baselines for Day 2. Run from the project root:  python eval/run.py

Baseline A: random ranking of (app, normalised title) groups, averaged over 100 seeds.
Baseline B: rank those same groups by total raw time (what a naive time-tracker would show).
Both treat the top 10 groups as their 'discovered tasks'.
"""
import csv
import json
import random
import re
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, "eval")
from metrics import WEEKS, load_truth, score  # noqa: E402

AVG_RATE = 38.0  # blended $/h used by the dumb baselines to turn minutes into dollars


def norm(title):
    t = re.sub(r"\d+", "#", title)
    return t


def load_groups():
    groups = defaultdict(lambda: {"event_ids": set(), "secs": 0})
    with open("data/events.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            g = groups[(r["app"], norm(r["window_title"]))]
            g["event_ids"].add(int(r["event_id"]))
            g["secs"] += int(r["duration_s"])
    out = []
    for (app, title), g in groups.items():
        out.append({"name": f"{app} | {title}", "event_ids": g["event_ids"],
                    "est_weekly_cost": g["secs"] / 60 / WEEKS * AVG_RATE / 60})
    return out


def main():
    labels, key = load_truth(".")
    groups = load_groups()
    print(f"{len(groups)} (app, title) groups from events.csv\n")

    by_time = sorted(groups, key=lambda g: -g["est_weekly_cost"])[:10]
    b = score(by_time, labels, key)

    rec, prec, ov = [], [], []
    for seed in range(100):
        random.seed(seed)
        pick = random.sample(groups, 10)
        s = score(pick, labels, key)
        rec.append(s["task_recall"]); prec.append(s["task_precision"]); ov.append(int(s["top3_overlap"][0]))
    a = {"task_recall": round(statistics.mean(rec), 3), "task_precision": round(statistics.mean(prec), 3),
         "median_cost_error": None, "top3_overlap": f"{statistics.mean(ov):.2f}/3 (mean of 100 seeds)"}

    print(f"{'baseline':34} {'recall':>7} {'precision':>10} {'cost err':>9} {'top-3 overlap':>16}")
    print(f"{'A. random ranking':34} {a['task_recall']:>7} {a['task_precision']:>10} {'n/a':>9} {a['top3_overlap']:>16}")
    print(f"{'B. rank by raw time':34} {b['task_recall']:>7} {b['task_precision']:>10} "
          f"{str(b['median_cost_error']) if b['median_cost_error'] is not None else 'n/a':>9} {b['top3_overlap']:>16}")
    print("\nB top 10 groups:")
    for g in by_time:
        print(f"  ${g['est_weekly_cost']:7.0f}/wk  {g['name']}")
    json.dump({"A_random": a, "B_raw_time": b}, open("results/baselines.json", "w"), indent=2, default=list)


if __name__ == "__main__":
    main()
