"""Post-hoc analysis of a discovery run (uses ground truth; for explaining results, NOT for tuning).
Usage: python eval/explain.py run_01   -> results/run_01_detail.json"""
import json
import sys
from collections import Counter

sys.path.insert(0, ".")
sys.path.insert(0, "eval")
import importlib  # noqa: E402

from metrics import COVERAGE, PURITY, load_truth  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "run_01"
_m = importlib.import_module("discover_v1" if name == "run_01" else "discover")   # run_01 = frozen v1 code
discover, load_events = _m.discover, _m.load_events
labels, key = load_truth(".")
found = discover(load_events())
size = Counter(labels.values())
owner = {i: gi for gi, g in enumerate(found) for i in g["event_ids"]}
res = json.load(open(f"results/{name}.json"))

groups = []
for gi, g in enumerate(found):
    c = Counter(labels[i] for i in g["event_ids"])
    groups.append({"group": gi, "est_weekly_cost": g["est_weekly_cost"], "events": len(g["event_ids"]),
                   "composition": dict(c.most_common(4))})

tasks = []
for t, k in sorted(key.items()):
    ids = [i for i, l in labels.items() if l == t]
    where = Counter(owner[i] for i in ids if i in owner)
    cap = sum(where.values()) / len(ids)
    best = where.most_common(1)[0][0] if where else None
    best_cov = (where[best] / len(ids)) if best is not None else 0
    comp = Counter(labels[i] for i in found[best]["event_ids"]) if best is not None else Counter()
    purity = comp[t] / sum(comp.values()) if comp else 0
    matched = t in res["tasks_matched"]
    if matched:
        why = "found"
    elif best is None:
        why = "no pattern found"
    elif purity < PURITY:
        why = f"merged with other tasks (group is only {purity:.0%} this task)"
    else:
        why = f"covered {best_cov:.1%}, needed {COVERAGE:.0%}"
    tasks.append({"task_id": t, "name": k["name"], "true_cost": k["true_weekly_cost_usd"], "matched": matched,
                  "events_captured": round(cap, 3), "best_group_coverage": round(best_cov, 3),
                  "best_group_purity": round(purity, 3), "why": why})
json.dump({"run": name, "metrics": {k: v for k, v in res.items() if k.startswith(("task_", "median", "top3"))},
           "tasks": tasks, "groups": groups}, open(f"results/{name}_detail.json", "w"), indent=2)
for t in tasks:
    print(f"{t['task_id']} {'FOUND ' if t['matched'] else 'missed'}  {t['why']}")
