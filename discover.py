"""Task discovery, v2 (run_02). Reads the event log and company.json (role -> hourly rate) ONLY.
Never touches labels.csv or answer_key.json. Written with an AI coding assistant.

What changed from v1 (discover_v1.py, frozen) and why. All three came from reading run_01 failures on the
seed-7 data. The result is judged on fresh seeds (heldout/) that were not used while building v2.
 1. v1 merged unrelated tasks (T4/T5/T8) because rare 4-sequences that straddled two back-to-back runs
    acted as bridges. v2 builds groups ONLY from step pairs that repeat a lot (support >= 20) AND are
    reliable (one step goes with the other >= 75% of the time, lift >= 3). Two tasks done by the same people
    back to back have a high lift but a low confidence, so they no longer fuse.
    Rare sequences (support >= 2, lift >= 500) can only start a NEW group out of steps nobody else uses.
 2. v1 lost events when runs were interrupted or steps swapped/skipped, because it needed unbroken
    sequences. v2 counts step pairs up to 2 apart (one interrupting event allowed).
 3. v1 split one task into many pieces because slot values (vendor, account, role) were different
    tokens. v2 learns templates from titles that share a frame and differ in a 1-2 word slot (>= 3 values).

Method: step token = (app, action, title template) -> count ordered token pairs (distance 1 or 2) per person
-> keep pairs that repeat, are far above chance and are reliable -> connect tokens through kept pairs -> each connected group is
a task; an event belongs to it if it takes part in a kept pair -> cost = tracked hours x role rate / 4 weeks.
"""
import csv
import json
import re
from collections import Counter, defaultdict

WEEKS = 4
CONFIG = {
    "max_gap": 2,                  # pair distance: next event, or skip one interrupting event
    "min_support": 20,             # a repeating pair is seen at least this often...
    "min_lift": 3,                 # ...at least 3x more often than chance (just a sanity floor)...
    "min_conf": 0.75,              # ...and one of the two steps goes with the other >= 75% of the time
    "min_support_rare": 2,         # a rare pair is seen at least twice...
    "min_lift_rare": 500,          # ...but wildly more often than chance, and only starts NEW groups
    "min_slot_values": 3,          # a title slot needs >= 3 distinct values to become '*'
    "max_slot_words": 2,           # a slot is at most 2 words (vendor name, account name, role)
    "min_frame_words": 2,          # the literal part of a template needs >= 2 words
    "run_gap": 3,                  # events of one task more than 3 positions apart = a new run
}


def load_events(path="data/events.csv"):
    with open(path, encoding="utf-8") as f:
        return [dict(r, event_id=int(r["event_id"]), duration_s=int(r["duration_s"])) for r in csv.DictReader(f)]


def load_rates(path="company.json"):
    return json.load(open(path, encoding="utf-8"))["hourly_rate_usd_assumed"]


# ---------- step 1: title templates ----------
def norm_title(t):
    return re.sub(r"\d+", "#", t.strip().lower())


def _affixes(wa, wb):
    p = 0
    while p < min(len(wa), len(wb)) and wa[p] == wb[p]:
        p += 1
    s = 0
    while s < min(len(wa), len(wb)) - p and wa[-1 - s] == wb[-1 - s]:
        s += 1
    return p, s


def build_templates(events):
    """(app, action, normalised title) -> template. Titles that share a frame and differ only in a short slot are merged."""
    by_group = defaultdict(set)
    for e in events:
        by_group[(e["app"], e["action"])].add(norm_title(e["window_title"]))
    mapping = {}
    for (app, action), titles in by_group.items():
        titles = sorted(titles)
        words = {t: t.split() for t in titles}
        parent = {t: t for t in titles}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i, a in enumerate(titles):
            for b in titles[i + 1:]:
                wa, wb = words[a], words[b]
                p, s = _affixes(wa, wb)
                da, db = len(wa) - p - s, len(wb) - p - s
                if p + s >= CONFIG["min_frame_words"] and da <= CONFIG["max_slot_words"] \
                        and db <= CONFIG["max_slot_words"] and da + db > 0:
                    parent[find(a)] = find(b)
        clusters = defaultdict(list)
        for t in titles:
            clusters[find(t)].append(t)
        for members in clusters.values():
            ws = [words[m] for m in members]
            p = min(_affixes(ws[0], w)[0] for w in ws[1:]) if len(ws) > 1 else len(ws[0])
            s = min(_affixes(ws[0], w)[1] for w in ws[1:]) if len(ws) > 1 else 0
            slot_vals = {" ".join(w[p:len(w) - s]) for w in ws}
            if len(slot_vals) >= CONFIG["min_slot_values"] and p + s >= CONFIG["min_frame_words"]:
                tpl = " ".join(ws[0][:p] + ["*"] + (ws[0][len(ws[0]) - s:] if s else []))
                for m in members:
                    mapping[(app, action, m)] = tpl
            else:
                for m in members:
                    mapping[(app, action, m)] = m
    return mapping


# ---------- main ----------
def discover(events, rates=None):
    rates = rates or load_rates()
    tpl = build_templates(events)
    for e in events:
        e["token"] = (e["app"], e["action"], tpl[(e["app"], e["action"], norm_title(e["window_title"]))])

    seqs = defaultdict(list)
    for e in events:
        seqs[e["person_id"]].append(e)
    for p in seqs:
        seqs[p].sort(key=lambda e: (e["ts_start"], e["event_id"]))

    # ---- count ordered token pairs at distance 1..max_gap ----
    pair_count = Counter()
    pair_occ = defaultdict(list)                   # pair -> [(event_id_a, event_id_b)]
    for person, evs in seqs.items():
        for i, a in enumerate(evs):
            for d in range(1, CONFIG["max_gap"] + 1):
                if i + d >= len(evs):
                    break
                b = evs[i + d]
                if a["token"] == b["token"]:
                    continue
                k = (a["token"], b["token"])
                pair_count[k] += 1
                pair_occ[k].append((a["event_id"], b["event_id"]))

    n_all = len(events)
    tok_all = Counter(e["token"] for e in events)

    def lift(k):
        exp = n_all * (tok_all[k[0]] / n_all) * (tok_all[k[1]] / n_all) * CONFIG["max_gap"]
        return pair_count[k] / exp if exp > 0 else float("inf")

    def conf(k):                                   # how often does one step go with the other (best direction)
        return min(1.0, max(pair_count[k] / tok_all[k[0]], pair_count[k] / tok_all[k[1]]))

    stable = {k for k, c in pair_count.items()
              if c >= CONFIG["min_support"] and lift(k) >= CONFIG["min_lift"] and conf(k) >= CONFIG["min_conf"]}

    # ---- connect tokens into groups ----
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in stable:
        parent[find(a)] = find(b)
    in_stable = {t for pr in stable for t in pr}
    # rare pairs: allowed only when BOTH tokens are unused so far, so they start new groups and can't bridge
    rare = {k for k, c in pair_count.items()
            if c >= CONFIG["min_support_rare"] and k[0] not in in_stable and k[1] not in in_stable
            and lift(k) >= CONFIG["min_lift_rare"]}
    for a, b in rare:
        parent[find(a)] = find(b)
    kept = stable | rare

    # ---- events of each group = endpoints of its kept pairs ----
    group_events = defaultdict(set)
    group_tokens = defaultdict(Counter)
    for k in kept:
        g = find(k[0])
        for ea, eb in pair_occ[k]:
            group_events[g].update((ea, eb))
        group_tokens[g][k[0]] += pair_count[k]
        group_tokens[g][k[1]] += pair_count[k]

    # ---- price + describe ----
    by_id = {e["event_id"]: e for e in events}
    pos = {}
    for person, evs in seqs.items():
        for i, e in enumerate(evs):
            pos[e["event_id"]] = (person, i)
    tasks = []
    for g, ids in group_events.items():
        cost = sum(by_id[i]["duration_s"] / 3600 * rates[by_id[i]["role"]] for i in ids) / WEEKS
        per_person = defaultdict(list)
        for i in ids:
            person, idx = pos[i]
            per_person[person].append(idx)
        n_runs = 0
        for idxs in per_person.values():
            idxs.sort()
            n_runs += 1 + sum(1 for x, y in zip(idxs, idxs[1:]) if y - x > CONFIG["run_gap"])
        secs = sum(by_id[i]["duration_s"] for i in ids)
        toks = group_tokens[g]
        app_secs = Counter()
        for i in ids:
            app_secs[by_id[i]["app"]] += by_id[i]["duration_s"]
        name = " > ".join(f"{a}:{ttl}" for (a, act, ttl), _ in toks.most_common(3))
        tasks.append({
            "name": name, "event_ids": ids, "est_weekly_cost": round(cost, 2), "n_events": len(ids),
            "n_people": len(per_person), "n_runs": n_runs,
            "runs_per_person_week": round(n_runs / len(per_person) / WEEKS, 2),
            "minutes_per_run": round(secs / 60 / max(n_runs, 1), 1),
            "tokens": [t for t, _ in toks.most_common()],
            "app_time_share": {a: round(c / secs, 2) for a, c in app_secs.most_common(4)},
            "action_share": {a: round(c / len(ids), 2) for a, c in Counter(by_id[i]["action"] for i in ids).items()},
        })
    tasks.sort(key=lambda t: -t["est_weekly_cost"])
    return tasks


if __name__ == "__main__":
    found = discover(load_events())
    print(f"{len(found)} tasks discovered (label-free diagnostics)")
    for t in found:
        print(f"  ${t['est_weekly_cost']:7.0f}/wk  {t['n_events']:5d} events  {t['n_runs']:4d} runs  {t['name'][:90]}")
