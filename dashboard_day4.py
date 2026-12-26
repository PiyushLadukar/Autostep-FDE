"""Day 4 dashboard: v1 vs v2 recall on data each version was NOT built on. Reads results/v1_all.json + run_02.json. Synthetic data."""
import json
import sys
import webbrowser
from pathlib import Path
from _style import CSS

root = Path(__file__).parent
v1 = json.load(open(root / "results/v1_all.json"))["per_dataset"]
v2 = json.load(open(root / "results/run_02.json"))["per_dataset"]
S1 = json.load(open(root / "results/v1_all.json"))["summary"]
S2 = json.load(open(root / "results/run_02.json"))["summary"]


def bars(keys, label):
    out = f'<tr><th>{label}</th><th class="num">v1</th><th style="width:34%"></th><th class="num">v2</th><th style="width:34%"></th></tr>'
    for k in keys:
        a, b = v1[k]["task_recall"], v2[k]["task_recall"]
        name = k.replace("\\", "/").split("/")[-1].replace("seed_", "seed ")
        if k == ".":
            name = "seed 7 (built on)"
        out += (f'<tr><td>{name}</td><td class="num">{a * 8:.0f}/8</td>'
                f'<td><div class="track"><div class="fill warn" style="width:{a * 100:.1f}%"></div></div></td>'
                f'<td class="num">{b * 8:.0f}/8</td><td><div class="track"><div class="fill" style="width:{b * 100:.1f}%"></div></div></td></tr>')
    return out


fin = [k for k in v2 if k.startswith("final")]
hard = [k for k in v2 if k.startswith("hard")]
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Day 4 (synthetic data)</title>
<style>{CSS}td{{padding:9px 8px}}</style></head><body><main>
<h1>Same 8 tasks, data neither version was built on</h1>
<p class="sub">Fictional company, synthetic data. Independent exercise, not affiliated with any company.</p>
<div class="stats"><div><b>{S1["final"]["recall_mean"] * 8:.0f} &rarr; {S2["final"]["recall_mean"] * 8:.0f} of 8</b><span>tasks found, average over 4 fresh datasets</span></div>
<div><b>{S2["final"]["cost_err_median"] * 100:.0f}%</b><span>median cost error (was {S1["final"]["cost_err_median"] * 100:.0f}%)</span></div>
<div><b>{S2["hard"]["precision_mean"]:.2f}</b><span>precision in the stress test (1 decoy)</span></div></div>
<div class="legend"><span><i style="background:#f82533"></i>v1 (Day 3 code)</span><span><i style="background:#1c7696"></i>v2 (Day 4 code)</span></div>
<table>{bars(["."], "tuned-on data")}</table>
<h2>Fresh data, scored once</h2><table>{bars(fin, "4 new seeds")}</table>
<h2>Stress test: more interruptions, swapped and skipped steps</h2><table>{bars(hard, "3 hard seeds")}</table>
<div class="note">Stress test also hides a decoy: everyone's daily standup. Not waste, but v2 finds it as a task (precision 0.89). Without my live-call rule the tool ranked it #1 and recommended an AI agent.</div>
<h2>What I changed in v2</h2>
<table>
<tr><td class="num">1</td><td>Build a task only from step pairs that repeat a lot <b>and</b> almost always go together. Before, two tasks done back to back by the same people fused into one blob.</td></tr>
<tr><td class="num">2</td><td>Let one interrupting event sit between two steps, so a quick Slack ping no longer breaks a run.</td></tr>
<tr><td class="num">3</td><td>Learn title templates, so "Invoice Acme" and "Invoice Borealis" count as the same step.</td></tr>
</table>
</main></body></html>"""
out = root / "dashboard_day4.html"
out.write_text(html, encoding="utf-8")
print("wrote", out)
if "--no-open" not in sys.argv:
    webbrowser.open(out.as_uri())
