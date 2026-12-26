"""Scores discover.py against the answer key and saves results/run_NN.json.
Usage (from project root):  python eval/run_discovery.py run_01
Rule: run_01 is the FIRST honest run. Do not edit discover.py after seeing it and overwrite run_01. Make run_02 instead."""
import json
import sys

sys.path.insert(0, ".")
sys.path.insert(0, "eval")
import importlib  # noqa: E402

from metrics import load_truth, score  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "run_01"
_m = importlib.import_module("discover_v1" if name == "run_01" else "discover")   # run_01 = frozen v1 code
discover, load_events = _m.discover, _m.load_events
found = discover(load_events())
labels, key = load_truth(".")
s = score(found, labels, key)
print(f"{name}: {len(found)} discovered tasks")
for k, v in s.items():
    print(f"  {k}: {v}")
missed = sorted(set(key) - set(s["tasks_matched"]))
print("  missed:", [(t, key[t]["name"]) for t in missed])
json.dump({"run": name, "n_discovered": len(found), **s, "missed": missed},
          open(f"results/{name}.json", "w"), indent=2)
