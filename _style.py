"""Shared dark style for the dashboards (viewer code only)."""
CSS = """
:root{--bg:#000;--ink:#fafafa;--head:#f1f7ff;--mute:#a1a1a1;--line:#262626;--accent:#1c7696;--warn:#f82533;--card:#0a0a0a}
html{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1100px 380px at 85% -80px,rgba(28,118,150,.55),transparent 70%),radial-gradient(900px 360px at -10% 105%,rgba(28,118,150,.35),transparent 70%),var(--bg);background-attachment:fixed;color:var(--ink);font:15px/1.45 'Geist',system-ui,'Segoe UI',Arial,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 24px 30px}
h1{font-size:28px;margin:0 0 6px;color:var(--head);letter-spacing:-.02em}h2{font-size:17px;margin:24px 0 4px;color:var(--head)}
.sub{color:var(--mute);font-size:12.5px;margin:0;font-family:'Geist Mono',ui-monospace,Consolas,monospace}
.stats{display:flex;gap:34px;flex-wrap:wrap;margin:16px 0}.stats b{display:block;font-size:32px;color:var(--head)}.stats span{color:var(--mute);font-size:13px}
table{width:100%;border-collapse:collapse}td,th{padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:middle;text-align:left}
th{color:var(--mute);font-weight:400;font-size:12.5px;font-family:'Geist Mono',ui-monospace,Consolas,monospace}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.track{height:12px;position:relative;background:#171717;border-radius:0 4px 4px 0}.fill{height:12px;background:var(--accent);border-radius:0 4px 4px 0;min-width:2px}.fill.warn{background:var(--warn)}.fill.mute{background:#6b6b6b}
.chip{font-size:11.5px;border:1px solid var(--line);border-radius:2px;padding:1px 7px;white-space:nowrap}
.chip.warn{border-color:var(--warn);color:#ff6a73}.chip.good{border-color:var(--accent);color:#6cc3e0}.chip.mute{color:var(--mute)}
.note{border:1px solid var(--line);background:var(--card);border-radius:2px;padding:10px 14px;margin:14px 0;color:var(--mute);font-size:13px}
.hl td{color:var(--head);font-weight:600}
.legend{display:flex;gap:18px;font-size:12.5px;color:var(--mute);margin:8px 0}.legend i{display:inline-block;width:10px;height:10px;margin-right:6px;border-radius:2px;vertical-align:-1px}
"""
