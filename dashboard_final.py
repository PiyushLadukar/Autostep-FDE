"""Day 5 dashboard: what the tool outputs for one company. Runs discover + recommend live on one dataset.
Usage: python dashboard_final.py [dataset_folder] [--no-open].  Answer-key names are shown ONLY to help readers; discovery never sees them."""
import sys
import webbrowser
from collections import Counter
from html import escape
from pathlib import Path

sys.path.insert(0, "eval")
import discover as D  # noqa: E402
import recommend as R  # noqa: E402
from metrics import load_truth  # noqa: E402
from _style import CSS  # noqa: E402

root = Path(__file__).parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
folder = args[0] if args else "hard_test/seed_201"
labels, key = load_truth(folder)
tasks = R.apply(D.discover(D.load_events(f"{folder}/data/events.csv")))
CHIP = {"AGENT": "good", "EXISTING_TOOL": "good", "PROCESS": "good", "LEAVE_ALONE": "warn", "NEEDS_REVIEW": "mute"}
LABEL = {"AGENT": "Agent", "EXISTING_TOOL": "Existing tool", "PROCESS": "Process change", "LEAVE_ALONE": "Leave alone", "NEEDS_REVIEW": "Needs review"}
GLYPH = {"AGENT": "&rarr; automate", "EXISTING_TOOL": "&rarr; switch on", "PROCESS": "&rarr; change habit", "LEAVE_ALONE": "&rarr; do not automate"}


def steps(t):
    out = []
    for a, act, title in t["tokens"]:
        if a not in out:
            out.append(a)
    return " · ".join(out[:4])


by_fix = Counter()
for t in tasks:
    by_fix[t["est_fix"]] += t["est_weekly_cost"]
top = max(t["est_weekly_cost"] for t in tasks)
rows = ""
for i, t in enumerate(tasks, 1):
    c = Counter(labels[x] for x in t["event_ids"]).most_common(1)[0][0]
    nm = key[c]["name"] if c != "NONE" else "Daily standup (not waste; a decoy in the stress test)"
    rev = '<span class="chip mute">needs review: ' + escape(t["review_note"]) + "</span>" if t["needs_human_review"] else ""
    rows += (f'<tr><td class="num">{i}</td><td>{escape(nm)}<div class="sub">{escape(steps(t))} · {t["n_runs"]} runs, {t["n_people"]} people</div>'
             f'<div class="sub">{escape(t["fix_reason"])} {rev}</div></td>'
             f'<td style="width:15%"><div class="track"><div class="fill" style="width:{t["est_weekly_cost"] / top * 100:.0f}%"></div></div></td>'
             f'<td class="num">${t["est_weekly_cost"]:.0f}</td><td><span class="chip {CHIP[t["est_fix"]]}">{LABEL[t["est_fix"]]}</span></td></tr>')
total = sum(by_fix.values())
agent, nocode, leave = by_fix["AGENT"], by_fix["EXISTING_TOOL"] + by_fix["PROCESS"], by_fix["LEAVE_ALONE"]
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Task discovery (synthetic data)</title>
<style>{CSS}td{{padding:6px 8px}}</style></head><body><main>
<h1>Where the time goes, and what to do about it</h1>
<p class="sub">Kestrel Supply Co. (fictional, 10 people, 4 weeks, synthetic data). Independent exercise, not affiliated with any company.</p>
<div class="stats"><div><b>${agent:,.0f}</b><span>per week: worth an agent</span></div>
<div><b>${nocode:,.0f}</b><span>per week: fix without building anything</span></div>
<div><b>${leave:,.0f}</b><span>per week: leave alone</span></div></div>
<table><tr><th class="num">#</th><th>Repeated task found in the logs</th><th>cost / week</th><th class="num"></th><th>Recommendation</th></tr>{rows}</table>
<div class="note">Cost = tracked hours x assumed hourly rate for the role. Recommendations are hand-written rules, tested only on this fake company. The tool never saw the task names; they come from my answer key so you can read the table.</div>
</main></body></html>"""
out = root / "dashboard_final.html"
out.write_text(html, encoding="utf-8")
print("wrote", out, "| by fix:", {k: round(v) for k, v in by_fix.items()})
if "--no-open" not in sys.argv:
    webbrowser.open(out.as_uri())
