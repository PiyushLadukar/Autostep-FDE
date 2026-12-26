"""Regenerate the extra datasets (they are git-ignored because they are big and fully reproducible).
Run from the project root:  python eval/make_testsets.py"""
import subprocess
import sys

jobs = ([(s, f"heldout/seed_{s}", False) for s in (21, 33, 45)]
        + [(s, f"final_test/seed_{s}", False) for s in (101, 102, 103, 104)]
        + [(s, f"hard_test/seed_{s}", True) for s in (201, 202, 203)])
for seed, out, hard in jobs:
    subprocess.run([sys.executable, "generate.py", "--seed", str(seed), "--out", out] + (["--hard"] if hard else []), check=True)
