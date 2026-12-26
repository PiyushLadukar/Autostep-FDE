"""Score a discovery version on several dataset groups. Usage (project root):
    python eval/run_all.py discover_v1 --save v1_all
    python eval/run_all.py discover    --save v2_all
Dataset groups (each folder holds data/ + answer_key.json from generate.py):
    dev        '.'                    seed 7, the data v2 was built on. NOT a fair test of v2.
    heldout    heldout/seed_*         seeds 21/33/45: used while debugging v2, so only a weak test.
    final      final_test/seed_*      seeds 101-104: generated before the last run, scored ONCE.
    hard       hard_test/seed_*       stress test (--hard): more interruptions/swaps/skips + a decoy daily ritual."""
import glob
import importlib
import json
import statistics
import sys

sys.path.insert(0, ".")
sys.path.insert(0, "eval")
from metrics import load_truth, score, score_fixes  # noqa: E402
import recommend  # noqa: E402

mod = importlib.import_module(sys.argv[1])
save = sys.argv[sys.argv.index("--save") + 1] if "--save" in sys.argv else None
groups = {"dev": ["."], "heldout": sorted(glob.glob("heldout/seed_*")),
          "final": sorted(glob.glob("final_test/seed_*")), "hard": sorted(glob.glob("hard_test/seed_*"))}
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(groups)
out, summ = {}, {}
for gname in only:
    rows = []
    for r in groups[gname]:
        found = mod.discover(mod.load_events(f"{r}/data/events.csv"))
        labels, key = load_truth(r)
        s = score(found, labels, key)
        s["n_discovered"] = len(found)
        if found and "tokens" in found[0]:
            recommend.apply(found)
            s.update(score_fixes(found, labels, key))
        out[r] = s
        rows.append(s)
        print(f"{gname:8s}{r:22s} recall {s['task_recall']:.3f}  precision {s['task_precision']:.3f}  cost_err {s['median_cost_error']}  top3 {s['top3_overlap']}  found {''.join(t[1] for t in s['tasks_matched'])}  discovered {len(found)}"
              + (f"  | fix_acc {s['fix_accuracy']}  over_auto {s['over_automation']}  false_agent {s['false_agent_tasks']}" if "fix_accuracy" in s else ""))
    if rows:
        summ[gname] = {"n_datasets": len(rows),
                       "recall_mean": round(statistics.mean(v["task_recall"] for v in rows), 3),
                       "precision_mean": round(statistics.mean(v["task_precision"] for v in rows), 3),
                       "cost_err_median": round(statistics.median(v["median_cost_error"] for v in rows if v["median_cost_error"] is not None), 3),
                       "top3_mean": round(statistics.mean(int(v["top3_overlap"][0]) for v in rows), 2)}
        if "fix_accuracy" in rows[0]:
            summ[gname].update({"fix_accuracy_mean": round(statistics.mean(v["fix_accuracy"] for v in rows), 3),
                                "over_automation_mean": round(statistics.mean(v["over_automation"] for v in rows), 3),
                                "false_agent_tasks_total": sum(v["false_agent_tasks"] for v in rows)})
        print("  ->", gname, summ[gname])
if save:
    json.dump({"run": save, "module": sys.argv[1], "per_dataset": out, "summary": summ}, open(f"results/{save}.json", "w"), indent=2)
