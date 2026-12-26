"""Generate the synthetic work logs for the fictional company.

Outputs (all synthetic):
  data/events.csv      what the discovery code is allowed to see
  data/labels.csv      ground truth (planted task + run id per event). NEVER read this in discovery code.
  answer_key.json      the 8 planted tasks with computed true weekly cost

Run: python generate.py                      (seed 7 -> ./data and ./answer_key.json, the dataset used for run_01)
     python generate.py --seed 21 --out heldout/seed_21   (fresh dataset, same company and tasks, different randomness)
"""
import argparse
import os
import csv
import json
import random
from datetime import date, datetime, timedelta

_ap = argparse.ArgumentParser()
_ap.add_argument("--seed", type=int, default=7)
_ap.add_argument("--out", default=".")
_ap.add_argument("--hard", action="store_true",
                 help="stress test: 3x more interruptions/swaps/skips + a daily standup ritual that is NOT a planted task")
_args = _ap.parse_args()
HARD = _args.hard
P_SWAP, P_SKIP, P_INTR = (0.30, 0.25, 0.35) if HARD else (0.15, 0.10, 0.12)
SEED = _args.seed
OUT = _args.out
os.makedirs(f"{OUT}/data", exist_ok=True)
random.seed(SEED)

company = json.load(open("company.json", encoding="utf-8"))
tasks = json.load(open("tasks.json", encoding="utf-8"))["tasks"]
ROLE = {p["id"]: p["role"] for p in company["people"]}
RATE = company["hourly_rate_usd_assumed"]
WEEKS = company["window"]["working_days"] / 5

# ---------- days ----------
d = date.fromisoformat(company["window"]["start"])
DAYS = []
while len(DAYS) < company["window"]["working_days"]:
    if d.weekday() < 5:
        DAYS.append(d)
    d += timedelta(days=1)

# ---------- fillers for title placeholders ----------
VENDORS = ["Acme Pallets", "Borealis Tape", "Corvid Labels", "Delta Crates", "Ember Wrap"]
CARRIERS = ["FastShip", "RoadRunner", "Skyline Freight"]
ACCOUNTS = ["Marlow Foods", "Nexa Retail", "Orbit Cafe", "Pinewood Co", "Quill Books", "Riverbend Gym"]
NAMES = ["A. Rao", "B. Chen", "C. Okafor", "D. Silva", "E. Novak"]
ROLES = ["Warehouse Lead", "Account Exec", "Support Agent", "Buyer"]
FOLDERS = ["Pricing", "Contracts", "Vendors", "Q1"]
DOCS = ["PriceSheet", "Contract_Marlow", "VendorTerms", "RateCard"]
CHANNELS = ["sales", "ops", "finance", "support"]


def fill(t):
    return (t.replace("{n}", str(random.randint(10000, 99999)))
             .replace("{vendor}", random.choice(VENDORS))
             .replace("{carrier}", random.choice(CARRIERS))
             .replace("{account}", random.choice(ACCOUNTS))
             .replace("{name}", random.choice(NAMES))
             .replace("{role}", random.choice(ROLES))
             .replace("{folder}", random.choice(FOLDERS))
             .replace("{docname}", random.choice(DOCS))
             .replace("{k}", str(random.randint(1, 6)))
             .replace("{channel}", random.choice(CHANNELS))
             .replace("{month}", "Jan"))


# ---------- background (unplanted) activity ----------
COMMON = [  # (weight, app, title, action, dur_range_s)
    (22, "Outlook", "Inbox", "read", (30, 240)),
    (18, "Slack", "#{channel}", "type", (20, 180)),
    (10, "Zoom", "Meeting", "read", (900, 3000)),
    (14, "Chrome", "{topic} - Search", "read", (30, 400)),
    (8, "Excel", "Misc_{n}.xlsx", "type", (60, 900)),
    (6, "Word", "Notes_{n}.docx", "type", (60, 700)),
]
BY_ROLE = {
    "support": [(18, "Helpdesk", "Ticket #{n} - {issue}", "read", (60, 600))],
    "finance": [(14, "Excel", "Budget_{n}.xlsx", "type", (120, 1200)),
                (8, "AccountingApp", "Ledger - {n}", "read", (60, 500))],
    "sales_ops": [(12, "CRM", "Forecast - {n}", "read", (60, 600)),
                  (6, "Notion", "Playbook - {n}", "read", (60, 400))],
    "recruiting": [(12, "ATS", "Candidate {n} - Notes", "read", (60, 600)),
                   (6, "GoogleDocs", "Job description - {n}", "type", (120, 900))],
}
TOPICS = ["pallet sizes", "tax rate", "holiday calendar", "freight law", "excel formula", "industry news"]
ISSUES = ["Billing question", "Damaged goods", "Account access", "Bulk quote", "Return request"]


def noise_event(person):
    pool = COMMON + BY_ROLE[ROLE[person]]
    w, app, title, action, (lo, hi) = random.choices(pool, weights=[x[0] for x in pool])[0]
    title = fill(title.replace("{topic}", random.choice(TOPICS)).replace("{issue}", random.choice(ISSUES)))
    return {"app": app, "title": title, "action": action, "dur": random.randint(lo, hi), "task": "NONE", "run": ""}


# ---------- planted runs ----------
run_counter = 0


def make_run(task, person):
    """Return list of events for one run of a planted task, with realistic deviations."""
    global run_counter
    run_counter += 1
    rid = f"R{run_counter:05d}"
    total = task["minutes_per_run"] * 60 * random.uniform(0.7, 1.3)
    steps = [dict(s) for s in task["steps"]]
    if len(steps) > 2 and random.random() < P_SWAP:          # two adjacent steps swapped
        i = random.randrange(1, len(steps) - 1)
        steps[i], steps[i + 1] = steps[i + 1], steps[i]
    if len(steps) > 2 and random.random() < P_SKIP:          # a step skipped
        steps.pop(random.randrange(1, len(steps)))
    shares = sum(s["share"] for s in steps)
    out = []
    for s in steps:
        app = s["app"]
        if s.get("alt_app") and random.random() < 0.25:     # same step, different app
            app = s["alt_app"]
        out.append({"app": app, "title": fill(s["title"]), "action": s["action"],
                    "dur": max(5, int(total * s["share"] / shares)), "task": task["task_id"], "run": rid})
    if random.random() < P_INTR:                              # interruption in the middle
        ev = noise_event(person)
        ev["dur"] = random.randint(20, 120)
        out.insert(random.randint(1, len(out)), ev)
    return out


def runs_for_day(task, person, day_index, day):
    if task.get("schedule") == "month_end":
        # exactly one run per assigned person, in the last 3 working days of the window
        last3 = DAYS[-3:]
        if day in last3 and last3.index(day) == (int(person[1:]) % 3):
            return 1
        return 0
    lam = task["runs_per_week_per_person"] / 5
    n = int(random.gauss(lam, max(0.3, lam ** 0.5 * 0.6)) + 0.5)
    return max(0, n)


# ---------- build events ----------
rows, labels = [], []
eid = 0
for day_index, day in enumerate(DAYS):
    for p in company["people"]:
        person = p["id"]
        blocks = []
        planted_total = 0
        for t in tasks:
            if person in t["people"]:
                for _ in range(runs_for_day(t, person, day_index, day)):
                    run = make_run(t, person)
                    planted_total += sum(e["dur"] for e in run)
                    blocks.append(run)
        if HARD:                                           # decoy: everyone's daily standup ritual (NOT waste)
            blocks.append([{"app": "Calendar", "title": "Daily standup", "action": "click", "dur": 20, "task": "NONE", "run": ""},
                           {"app": "Zoom", "title": "Standup", "action": "read", "dur": random.randint(600, 900), "task": "NONE", "run": ""},
                           {"app": "Notion", "title": "Standup notes", "action": "type", "dur": random.randint(120, 300), "task": "NONE", "run": ""}])
        target = random.randint(24000, 27000)               # ~7 tracked hours
        filled = planted_total
        while filled < target:
            chunk = [noise_event(person) for _ in range(random.randint(1, 3))]
            filled += sum(e["dur"] for e in chunk)
            blocks.append(chunk)
        random.shuffle(blocks)
        t0 = datetime.combine(day, datetime.min.time()) + timedelta(hours=9, minutes=random.randint(0, 20))
        for block in blocks:
            for e in block:
                eid += 1
                rows.append([eid, person, ROLE[person], t0.isoformat(timespec="seconds"), e["dur"],
                             e["app"], e["title"], e["action"]])
                labels.append([eid, e["task"], e["run"]])
                t0 += timedelta(seconds=e["dur"] + random.randint(1, 20))

with open(f"{OUT}/data/events.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["event_id", "person_id", "role", "ts_start", "duration_s", "app", "window_title", "action"])
    w.writerows(rows)
with open(f"{OUT}/data/labels.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["event_id", "true_task_id", "run_id"])
    w.writerows(labels)

# ---------- answer key with true weekly cost ----------
key = []
for t in tasks:
    n = len(t["people"])
    mins_week = t["minutes_per_run"] * t["runs_per_week_per_person"] * n
    cost = sum(t["minutes_per_run"] * t["runs_per_week_per_person"] * RATE[ROLE[p]] / 60 for p in t["people"])
    key.append({"task_id": t["task_id"], "name": t["name"], "roles": sorted({ROLE[p] for p in t["people"]}),
                "people": t["people"], "minutes_per_run": t["minutes_per_run"],
                "runs_per_week_per_person": t["runs_per_week_per_person"],
                "true_weekly_minutes": round(mins_week, 1), "true_weekly_cost_usd": round(cost, 2),
                "best_fix": t["best_fix"], "why": t["why"]})
key.sort(key=lambda k: -k["true_weekly_cost_usd"])
for rank, k in enumerate(key, 1):
    k["true_cost_rank"] = rank
json.dump({"formula": "minutes_per_run x runs_per_week_per_person x (hourly_rate/60), summed over people",
           "tasks": key}, open(f"{OUT}/answer_key.json", "w", encoding="utf-8"), indent=2)

planted_s = sum(r[4] for r, l in zip(rows, labels) if l[1] != "NONE")
all_s = sum(r[4] for r in rows)
print(f"events={len(rows)}  people={len(company['people'])}  days={len(DAYS)}")
print(f"planted share of tracked time = {planted_s / all_s:.1%}")
print("true cost ranking:", [(k['task_id'], k['true_weekly_cost_usd']) for k in key])
