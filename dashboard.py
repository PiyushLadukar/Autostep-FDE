"""Static dashboard for the exercise. Run: python dashboard.py  -> writes dashboard.html and opens it.
This is a VIEWER: it may read labels.csv (ground truth). Discovery code must not.
All data is synthetic."""
import csv
import json
import re
import sys
import webbrowser
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

root = Path(__file__).parent
key = json.load(open(root / "answer_key.json", encoding="utf-8"))["tasks"]
base = json.load(open(root / "results" / "baselines.json", encoding="utf-8"))
labels = {int(r["event_id"]): r["true_task_id"] for r in csv.DictReader(open(root / "data" / "labels.csv"))}

WEEKS, AVG = 4, 38.0
groups = defaultdict(lambda: {"secs": 0, "labs": Counter()})
n_events = planted_secs = total_secs = 0
for r in csv.DictReader(open(root / "data" / "events.csv", encoding="utf-8")):
    n_events += 1
    s = int(r["duration_s"])
    total_secs += s
    lab = labels[int(r["event_id"])]
    if lab != "NONE":
        planted_secs += s
    g = groups[(r["app"], re.sub(r"\d+", "#", r["window_title"]))]
    g["secs"] += s
    g["labs"][lab] += 1

top = sorted(groups.items(), key=lambda kv: -kv[1]["secs"])[:10]
top_rows = []
for (app, title), g in top:
    lab, n = g["labs"].most_common(1)[0]
    planted = lab != "NONE" and n / sum(g["labs"].values()) >= 0.6
    top_rows.append((f"{app} | {title}", g["secs"] / 60 / WEEKS * AVG / 60, planted, lab))

max_true = max(k["true_weekly_cost_usd"] for k in key)
max_raw = max(r[1] for r in top_rows)
FIX = {"AGENT": "Agent", "PROCESS": "Process change", "EXISTING_TOOL": "Existing tool", "LEAVE_ALONE": "Leave alone"}


def bar(pct, cls=""):
    return f'<div class="track"><div class="fill {cls}" style="width:{pct:.1f}%"></div></div>'


true_rows = "".join(
    f'<tr title="{escape(k["why"])}"><td class="rk">{k["true_cost_rank"]}</td>'
    f'<td>{escape(k["name"])}<div class="sub">{escape(", ".join(k["roles"]))}</div></td>'
    f'<td class="bar">{bar(k["true_weekly_cost_usd"] / max_true * 100, "warn" if k["best_fix"] == "LEAVE_ALONE" else "")}</td>'
    f'<td class="num">${k["true_weekly_cost_usd"]:,.0f}</td>'
    f'<td><span class="chip {"warn" if k["best_fix"] == "LEAVE_ALONE" else ""}">{FIX[k["best_fix"]]}</span></td></tr>'
    for k in key)

raw_rows = "".join(
    f'<tr title="{"planted task " + lab if planted else "unplanted background activity"}">'
    f'<td>{escape(n)}</td><td class="bar">{bar(v / max_raw * 100, "" if planted else "mute")}</td>'
    f'<td class="num">${v:,.0f}</td><td>{"planted " + lab if planted else "background"}</td></tr>'
    for n, v, planted, lab in top_rows)

a, b = base["A_random"], base["B_raw_time"]
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Task discovery exercise (synthetic data)</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--bg:#000;--ink:#fafafa;--head:#f1f7ff;--mute:#a1a1a1;--line:#262626;--accent:#1c7696;--gray:#404040;--warn:#f82533;--card:#0a0a0a}}
html{{color-scheme:dark}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(1100px 380px at 85% -80px,rgba(28,118,150,.55),transparent 70%),radial-gradient(900px 360px at -10% 105%,rgba(28,118,150,.35),transparent 70%),var(--bg);background-attachment:fixed;color:var(--ink);font:15px/1.45 'Geist',system-ui,'Segoe UI',Arial,sans-serif}}
main{{max-width:980px;margin:0 auto;padding:32px 24px 56px}}
h1{{font-size:28px;margin:0 0 6px;color:var(--head);letter-spacing:-.02em}}h2{{font-size:17px;margin:36px 0 4px;color:var(--head)}}p.sub,.sub{{color:var(--mute);font-size:12.5px;margin:0;font-family:'Geist Mono',ui-monospace,Consolas,monospace}}
.note{{border:1px solid var(--line);background:var(--card);border-radius:2px;padding:10px 14px;margin:16px 0;color:var(--mute);font-size:13px}}
.stats{{display:flex;gap:28px;flex-wrap:wrap;margin:18px 0}}.stats div b{{display:block;font-size:30px;color:var(--head)}}.stats div span{{color:var(--mute);font-size:13px}}
table{{width:100%;border-collapse:collapse}}td{{padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:middle}}
td.rk{{width:28px;color:var(--mute)}}td.num{{text-align:right;width:70px;font-variant-numeric:tabular-nums}}td.bar{{width:34%}}
.track{{height:12px}}.fill{{height:12px;background:var(--accent);border-radius:0 4px 4px 0;min-width:2px}}
.fill.mute{{background:var(--gray)}}.fill.warn{{background:var(--warn)}}
.chip{{font-size:12px;border:1px solid var(--line);border-radius:2px;padding:1px 8px;white-space:nowrap}}.chip.warn{{border-color:var(--warn);color:var(--warn)}}
tr:hover td{{background:rgba(255,255,255,.04)}}
.legend{{display:flex;gap:16px;font-size:12px;color:var(--mute);margin:6px 0}}.sw{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}}
</style></head><body><main>
<h1>Task discovery exercise</h1>
<p class="sub">Fictional company: 10 people, 20 working days. Synthetic data only. Independent exercise, not affiliated with any company.</p>
<div class="stats"><div><b>{n_events:,}</b><span>events</span></div><div><b>8</b><span>planted tasks</span></div>
<div><b>{planted_secs / total_secs:.0%}</b><span>of tracked time is planted tasks</span></div></div>

<h2>1. The answer key: what the work really costs per week</h2>
<p class="sub">Red = the correct answer is "leave alone". Hover a row for the reasoning.</p>
<table>{true_rows}</table>

<h2>2. What a time tracker shows instead</h2>
<p class="sub">Top 10 (app, window title) groups by raw time, priced at a blended $38/h. Dollar scale is its own, not comparable to the chart above.</p>
<div class="legend"><span><i class="sw" style="background:var(--accent)"></i>planted task</span><span><i class="sw" style="background:var(--gray)"></i>background activity</span></div>
<table>{raw_rows}</table>
<div class="note">No planted task appears in the top 10 by raw time. Every task spans 2 to 4 windows, so grouping by window title splits it into pieces too small to rank. Discovery has to work on sequences.</div>

<h2>3. Baselines</h2>
<table>
<tr><td></td><td class="num" style="width:auto">recall</td><td class="num" style="width:auto">precision</td><td class="num" style="width:auto">top-3 overlap</td></tr>
<tr><td>A. random ranking (100 seeds)</td><td class="num">{a["task_recall"]}</td><td class="num">{a["task_precision"]}</td><td class="num" style="width:auto">{escape(str(a["top3_overlap"]))}</td></tr>
<tr><td>B. rank by raw time</td><td class="num">{b["task_recall"]}</td><td class="num">{b["task_precision"]}</td><td class="num" style="width:auto">{b["top3_overlap"]}</td></tr>
</table>
<p class="sub" style="margin-top:10px">Matching rule: a discovered task counts if at least 60% of its events belong to one planted task and it covers at least 50% of that task's events.</p>
</main></body></html>"""

out = root / "dashboard.html"
out.write_text(html, encoding="utf-8")
print("wrote", out)
if "--no-open" not in sys.argv:
    webbrowser.open(out.as_uri())
