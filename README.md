# Autostep-FDE: task discovery exercise

*"If I were a Forward Deployed Engineer at Autostep": a 5-day build-in-public exercise.*

**Independent exercise. Not affiliated with Autostep or any company, and I know nothing about how their product works inside. All data is synthetic; no real person's activity is tracked.** I read the problem they describe ("the bottleneck isn't tooling anymore, it's discovery") and built a small, measured version of it on a fictional company.

## TL;DR
- A fictional 10-person company, 4 weeks of fake work logs, 8 hidden repeated tasks, and a written answer key.
- A discovery tool that never sees the answer key finds the tasks, prices them, and recommends a fix: **agent, existing tool, process change, or leave alone**.
- Scored on data it was not built on: Day 3 code found **2 of 8** on fresh data, the fixed version found **8 of 8** (cost error about 6%). Same company and same tasks, so this is easy mode. Full numbers, failures and limits are below.
- Built with an AI coding assistant. I read the code and can explain it.

![tool output](docs/dashboard_final.png)

Question: can software look at raw work logs, find the repeated tasks that actually cost money, and say what to do about each one (agent, process change, existing tool, or leave alone)? And can we MEASURE whether it got that right?

## The fictional company
Kestrel Supply Co.: 10 people (3 support, 3 finance, 2 sales ops, 2 recruiting). 20 working days of logs, ~17.5k events. Hourly rates are assumed numbers, not real data.

## Ground truth
`answer_key.json` lists 8 planted tasks with true weekly cost and best fix.
Cost formula: `minutes_per_run x runs_per_week_per_person x (hourly_rate / 60)`, summed over the people who do the task.
Traps built in:
- T6 cheap per run but constant
- T3 long per session but rare (looks huge in one session, small per week)
- T5 looks repetitive but is a hiring judgment: correct answer is LEAVE_ALONE
- T7, T3 fixed by process change, not software
- T2, T6 solved by tools the company already has
Planted tasks are only ~10% of tracked time. The rest is email, chat, meetings and one-off work.

## Files
- `company.json`, `tasks.json`: definitions
- `generate.py`: builds `data/events.csv` (visible to discovery code) and `data/labels.csv` (ground truth, hidden from discovery code)
- `discover_v1.py` (frozen Day 3 code), `discover.py` (v2), `recommend.py` (what to do about each task)
- `eval/metrics.py`: scoring. `eval/run.py`: baselines. `eval/run_all.py`: scores a version on all dataset groups
- `eval/make_testsets.py`: regenerates the extra datasets (git-ignored)
- `dashboard_final.py`, `dashboard_day4.py`: viewers. `docs/`: screenshots

## Metrics (defined before running anything)
- Task recall: planted tasks matched / 8
- Task precision: matched discovered tasks / discovered tasks
- Median cost error: |estimated - true weekly cost| / true, over matched tasks
- Top-3 overlap: how many of the true top-3 by cost appear in the top-3 discovered by estimated cost
- Over-automation rate (Day 4): AGENT recommendations where the key says otherwise
Matching rule: a discovered task matches a planted task if >= 60% of its events belong to that task (purity) and it covers >= 50% of that task's events (coverage).

## Reproduce
```
python generate.py                      # seed 7 -> data/, answer_key.json
python eval/make_testsets.py            # fresh seeds + stress-test data
python eval/run.py                      # baselines
python eval/run_all.py discover_v1      # Day 3 code on every dataset
python eval/run_all.py discover         # Day 4 code (+ recommendations) on every dataset
python dashboard_final.py hard_test/seed_201
```
Python 3.10+, standard library only (Pillow is only used for the post images).

## Baselines (Day 2)
| baseline | recall | precision | top-3 overlap |
|---|---|---|---|
| A. random ranking (100 seeds) | 0.02 | 0.016 | 0.44 / 3 |
| B. rank by raw time per (app, title) | 0.0 | 0.0 | 0 / 3 |

Takeaway: grouping by window title cannot find these tasks, because every task spans 2-4 different windows. Meeting time and email dominate raw time. Discovery has to work on sequences of events, not single windows.

## Run 01 (Day 3): repeated-sequence discovery (`discover_v1.py`)
Scored once on seed 7: 3 of 8 found (T1, T3, T6), precision 0.43, cost error 9.4%, top-3 overlap 2/3.
Misses: T4/T5/T8 fused into one blob, T2 covered 49.7% (bar is 50%), T7 covered 44%.
`python eval/run_discovery.py run_01` still reproduces this exactly, because the v1 code is frozen.

## Run 02 (Day 4): fixes, recommendations, and a fairer test
Problem with "fix what broke, re-score on the same data": that only proves I can fit seed 7. So v1 and v2 are scored on four groups of data:

| group | data | what it tells you |
|---|---|---|
| dev | seed 7 | what v2 was built on. Not a fair test. |
| heldout | seeds 21, 33, 45 | looked at while debugging, so only a weak test. |
| **final** | seeds 101-104 | generated before the last run, **scored once**. |
| hard | seeds 201-203 | stress test: 3x more interruptions, swapped and skipped steps, plus a decoy (everyone's daily standup, which is not waste). |

| | v1 recall | v2 recall | v1 precision | v2 precision | v1 cost error | v2 cost error | v1 top-3 | v2 top-3 |
|---|---|---|---|---|---|---|---|---|
| dev (seed 7) | 0.375 | 1.0 | 0.43 | 1.0 | 9.4% | 2.8% | 2/3 | 3/3 |
| **final (4 fresh seeds)** | **0.25** | **1.0** | 0.63 | 1.0 | 10.3% | 5.7% | 0.25/3 | 2.75/3 |
| hard (3 seeds) | 0.25 | 1.0 | 0.50 | **0.89** | 32% | 7.1% | 0/3 | 2/3 |

Honest reading: v1's "3 of 8" was partly luck. On fresh data it averages 2 of 8. v2 finds all 8 on every dataset, but this is a toy: same company, same eight tasks, only the randomness changes. It shows the fixes are not fitted to one random draw. It does not show the method works on a different company.

### What broke in v1, and the fix
1. **Three tasks fused into one blob.** Rare 4-step sequences that straddled two back-to-back runs acted as bridges. Fix: groups are built only from step pairs that repeat (support >= 20) AND almost always go together (confidence >= 0.75). Two tasks done by the same people back to back have a high lift but low confidence. I picked the 0.75 bar after looking at the helpdesk pairs (real ones near 1.0, bridges 0.46-0.58). Checked afterwards across datasets: the weakest kept pair has confidence 0.76 and the best rejected pair 0.49-0.53 on normal data, but **0.71 vs 0.76 in the stress test**. So the margin is thin: on noisier logs a real pair could drop under the bar, or a bridge could slip over it.
2. **Interrupted runs were lost.** v1 needed unbroken sequences. v2 counts step pairs up to two apart, so one interrupting event is tolerated.
3. **One task split into many.** "Invoice Acme" and "Invoice Borealis" were different steps. v2 learns title templates where titles share a frame and differ in a 1-2 word slot with >= 3 values.

One idea that failed first: normalising "how surprising is this pair" by each role's own activity. It made things worse (4 of 8 found), because the planted tasks are a big share of their own role's day, so the baseline swallowed the signal. Reverted.

### Recommendations (`recommend.py`)
Written rubric, first match wins: live calls -> LEAVE_ALONE; scoring/approving a person -> LEAVE_ALONE; rare and long -> PROCESS; pasted text -> EXISTING_TOOL; document read then typed into a form -> EXISTING_TOOL; scheduling ping-pong -> PROCESS; high volume with 3+ steps -> AGENT. Low confidence (under 10 runs observed, or no rule fits) is flagged "needs human review".
Result: fix accuracy 1.0 and over-automation rate 0.0 on every dataset. **Do not trust that number**: I wrote the rules knowing the answer key, so it shows the rules are consistent with my key, nothing more.
The useful failure: without the live-call rule, the tool ranked the decoy daily standup #1 (about $518/week) and recommended an AI agent, in all three stress-test seeds. I added the rule after seeing that, so it is disclosed here and in the code. Even with the rule the standup still shows up as a discovered "task" (precision 0.89). Telling a ritual from waste is not solved.

![v1 vs v2](docs/v1_vs_v2.png)
![output](docs/dashboard_final.png)

## How this would change with real data
- **Consent and scope**: record only work apps, let people pause, tell them exactly what is captured. This is the hardest part and it is not technical.
- **Redaction first**: strip names, numbers and free text on the device before anything leaves it. Titles are the only thing discovery needs.
- **Aggregate, do not surveil**: report patterns across people and roles. Never show one person's day to a manager.
- **No ground truth**: real logs have no answer key. You would sample discovered tasks and have the people who do them confirm or reject them. That confirmation rate becomes the precision metric.
- **Real titles are messier**: slot values with more words, typos, localized UIs, apps that put nothing useful in the title. My template step is the first thing that would break.
- **Recommendations**: keyword rules do not transfer. A real version would put an LLM on the step sequence and still keep a human in the loop for anything that scores or approves a person.

## Limitations
- Synthetic data is cleaner than real work, and every task is a templated sequence. Real tasks drift.
- All test data comes from one generator and one company; fresh seeds only change randomness.
- v2 was designed after reading v1's failures on seed 7 (using the answer key to diagnose). The fresh-seed scores are the fair part.
- Hourly rates are assumptions. Costs are tracked time x rate, not savings.
- The recommendation rubric is hand-written and tested on its own author's answer key.
- The pair-confidence threshold has little headroom (see above). It is the first thing I would make adaptive.

## Process disclosure
Built with an AI coding assistant. I read and can explain `discover.py`: tokens, templates, pair counting, support/lift/confidence, union-find grouping, event assignment. The data generator, answer key and metrics were written before any discovery code. The matching rule (purity >= 0.60, coverage >= 0.50) never changed.
