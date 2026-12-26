"""Day 3 dashboard (run_01 results). Run: python dashboard_day3.py [--no-open]. Viewer only; reads results/*.json. Synthetic data."""
import json
import sys
import webbrowser
from html import escape
from pathlib import Path

root = Path(__file__).parent
d = json.load(open(root / "results" / "run_01_detail.json", encoding="utf-8"))
base = json.load(open(root / "results" / "baselines.json", encoding="utf-8"))
m = d["metrics"]
a, b = base["A_random"], base["B_raw_time"]
found_n = sum(t["matched"] for t in d["tasks"])


def row(t):
    cov = t["best_group_coverage"] * 100
    ok = t["matched"]
    chip = f'<span class="chip {"good" if ok else "warn"}">{"Found" if ok else "Missed"}</span>'
    return (f'<tr title="{escape(t["why"])}"><td>{escape(t["name"])}<div class="sub">{escape(t["why"])}</div></td>'
            f'<td class="bar"><div class="track"><div class="fill {"" if ok else "warn"}" style="width:{cov:.1f}%"></div>'
            f'<div class="mark"></div></div></td><td class="num">{cov:.1f}%</td><td>{chip}</td></tr>')


rows = "".join(row(t) for t in d["tasks"])
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Run 01 (synthetic data)</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--bg:#000;--ink:#fafafa;--head:#f1f7ff;--mute:#a1a1a1;--line:#262626;--accent:#1c7696;--warn:#f82533;--good:#1c7696;--card:#0a0a0a}}
html{{color-scheme:dark}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(1100px 380px at 85% -80px,rgba(28,118,150,.55),transparent 70%),radial-gradient(900px 360px at -10% 105%,rgba(28,118,150,.35),transparent 70%),var(--bg);background-attachment:fixed;color:var(--ink);font:15px/1.45 'Geist',system-ui,'Segoe UI',Arial,sans-serif}}
main{{max-width:980px;margin:0 auto;padding:32px 24px 40px}}
h1{{font-size:28px;margin:0 0 6px;color:var(--head);letter-spacing:-.02em}}h2{{font-size:17px;margin:30px 0 4px;color:var(--head)}}
.sub{{color:var(--mute);font-size:12.5px;margin:0;font-family:'Geist Mono',ui-monospace,Consolas,monospace}}
.stats{{display:flex;gap:34px;flex-wrap:wrap;margin:18px 0}}.stats b{{display:block;font-size:34px;color:var(--head)}}.stats span{{color:var(--mute);font-size:13px}}
table{{width:100%;border-collapse:collapse}}td{{padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:middle}}
td.num{{text-align:right;width:68px;font-variant-numeric:tabular-nums}}td.bar{{width:30%}}
.track{{height:12px;position:relative;background:#171717}}.fill{{height:12px;background:var(--accent);border-radius:0 4px 4px 0;min-width:2px}}.fill.warn{{background:var(--warn)}}
.mark{{position:absolute;left:50%;top:-4px;height:20px;border-left:2px dashed #fafafa}}
.chip{{font-size:12px;border:1px solid var(--line);border-radius:2px;padding:1px 8px}}.chip.warn{{border-color:var(--warn);color:var(--warn)}}.chip.good{{border-color:var(--accent);color:#6cc3e0}}
.note{{border:1px solid var(--line);background:var(--card);border-radius:2px;padding:10px 14px;margin:14px 0;color:var(--mute);font-size:13px}}
.hl td{{color:var(--head);font-weight:600}}
</style></head><body><main>
<h1>Run 01: first real attempt</h1>
<p class="sub">Fictional company, synthetic data. Independent exercise, not affiliated with any company.</p>
<div class="stats"><div><b>{found_n} of 8</b><span>tasks found (baseline: 0)</span></div>
<div><b>{m["median_cost_error"] * 100:.0f}%</b><span>median cost error</span></div>
<div><b>{m["top3_overlap"]}</b><span>of the true top 3 in my top 3</span></div></div>

<h2>Against the baselines</h2>
<table>
<tr class="sub"><td></td><td class="num">recall</td><td class="num">precision</td><td class="num" style="width:auto">top-3 overlap</td></tr>
<tr><td>A. random ranking</td><td class="num">{a["task_recall"]}</td><td class="num">{a["task_precision"]}</td><td class="num" style="width:auto">0.44/3</td></tr>
<tr><td>B. rank by raw time</td><td class="num">{b["task_recall"]}</td><td class="num">{b["task_precision"]}</td><td class="num" style="width:auto">{b["top3_overlap"]}</td></tr>
<tr class="hl"><td>Run 01: repeated sequences</td><td class="num">{m["task_recall"]}</td><td class="num">{m["task_precision"]}</td><td class="num" style="width:auto">{m["top3_overlap"]}</td></tr>
</table>

<h2>Task by task</h2>
<p class="sub">Bar = share of the task events captured by one group. To count as found, a group must cover at least 50% of the task (dashed line) AND be at least 60% that task.</p>
<table>{rows}</table>
<div class="note">Three tasks (resume screening, price-sheet hunting, CRM updates) were swallowed into one blob, because they share rare steps. Invoice copying missed by 0.3 points. Matching rule and thresholds were fixed before the first scored run.</div>
</main></body></html>"""
out = root / "dashboard_day3.html"
out.write_text(html, encoding="utf-8")
print("wrote", out)
if "--no-open" not in sys.argv:
    webbrowser.open(out.as_uri())
