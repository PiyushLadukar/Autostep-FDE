"""Recommendation step (Day 4). Label-free: reads only the features discover.py computes from the event log.
Written with an AI coding assistant. The rubric below was fixed before the recommendation scores were computed,
EXCEPT rule 1 (live meetings), added after the decoy standup showed up as a 'task' in the stress test.

Honest limits: these are keyword-and-shape rules that I wrote knowing what kinds of tasks the fake company has.
A good score here shows the rules are consistent with my own answer key, not that they work on a real company.

Rubric, first match wins:
 1. LEAVE_ALONE   >= 50% of the time is a live call (a meeting ritual, not work to automate)
 2. LEAVE_ALONE   a step scores or approves a person (resume / scorecard / rubric / approval): keep the human decision
 3. PROCESS       rare (< 1 run per person-week) and long (>= 30 min per run): a template or checklist, not software
 4. EXISTING_TOOL >= 30% of the actions are 'paste' and runs are short (< 3 min): saved replies / macros
 5. EXISTING_TOOL a PDF/document is read, then typed into another app: invoice-capture style feature
 6. PROCESS       scheduling back-and-forth (calendar + 'availability' / 'find a time'): a shared scheduling link
 7. AGENT         high volume (>= 3 runs per person-week) and >= 3 distinct steps: structured lookup/entry
 8. otherwise     NEEDS_REVIEW
Confidence is 'low' (needs a human look) when fewer than 10 runs were observed or no rule fired.
"""
JUDGMENT_WORDS = ("scorecard", "rubric", "resume", "approval", "approve", "evaluat", "assessment")
LIVE_CALL_APPS = {"Zoom"}


def recommend(task):
    titles = " | ".join(t[2] for t in task["tokens"]).lower()
    apps = {t[0] for t in task["tokens"]}
    actions = task["action_share"]
    live = sum(v for a, v in task["app_time_share"].items() if a in LIVE_CALL_APPS)

    if live >= 0.5:
        fix, why = "LEAVE_ALONE", "mostly a live call: a meeting ritual, nothing to automate"
    elif any(w in titles for w in JUDGMENT_WORDS):
        fix, why = "LEAVE_ALONE", "a person is being scored or approved: keep the human decision (fairness/legal risk)"
    elif task["runs_per_person_week"] < 1 and task["minutes_per_run"] >= 30:
        fix, why = "PROCESS", "rare but long: a template and checklist fixes most of it, no software needed"
    elif actions.get("paste", 0) >= 0.3 and task["minutes_per_run"] < 3:
        fix, why = "EXISTING_TOOL", "the same text is pasted again and again: saved replies / macros in the tool they already use"
    elif ".pdf" in titles and actions.get("type", 0) > 0:
        fix, why = "EXISTING_TOOL", "document read then typed into a form: turn on the invoice-capture feature they already pay for"
    elif "calendar" in {a.lower() for a in apps} and ("availability" in titles or "find a time" in titles):
        fix, why = "PROCESS", "scheduling ping-pong: send a shared scheduling link"
    elif task["runs_per_person_week"] >= 3 and len(task["tokens"]) >= 3:
        fix, why = "AGENT", "high-volume, multi-step lookup or data entry: an agent drafts it, a human confirms"
    else:
        fix, why = "NEEDS_REVIEW", "no rule fits"
    low = task["n_runs"] < 10 or fix == "NEEDS_REVIEW"
    return {"est_fix": fix, "fix_reason": why, "confidence": "low" if low else "ok",
            "needs_human_review": low,
            "review_note": f"only {task['n_runs']} runs observed" if task["n_runs"] < 10 else ("no rule fits" if fix == "NEEDS_REVIEW" else "")}


def apply(tasks):
    for t in tasks:
        t.update(recommend(t))
    return tasks
