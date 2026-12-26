"""FROZEN COPY of discover.py as scored in run_01 (Day 3). Do not edit; kept so v1 and v2 can be compared on the same data.
Original header: Day 3 discovery, v1 (run_01). Reads data/events.csv and company.json (role -> hourly rate) ONLY.
Never touches labels.csv or answer_key.json. Written with an AI coding assistant.

Method (deliberately simple):
 1. Make each window title a template: digits -> '#', then merge titles that differ in one word
    (vendor / account / name slots) so "Invoice Acme - Inbox" and "Invoice Borealis - Inbox" are one step.
 2. Step token = (app, action, title template). Per person, order events by time.
 3. Count every run of 2-4 consecutive tokens. Keep sequences that repeat MORE than chance predicts
    (lift = observed / expected if tokens were independent).
 4. Claim events for the strongest sequences first (longest first), then merge sequences that share a rare token.
 4b. A longer sequence counts only if it is nearly as common as its parts (drops 'planted pair + random neighbour').
 5. Cost = tracked hours x the person's role rate / 4 weeks.

Thresholds were fixed BEFORE the first scored run (see CONFIG).
"""
import csv
import json
import re
from collections import Counter, defaultdict

WEEKS = 4
CONFIG = {
    "ngram_sizes": (4, 3, 2),
    "min_support_common": 20,      # frequent sequences: seen at least this often...
    "min_lift_common": 8,          # ...and at least 8x more often than chance
    "min_support_rare": 2,         # rare sequences: seen at least twice...
    "min_lift_rare": 500,          # ...but wildly more often than chance
    "common_token_share": 0.03,    # tokens above 3% of all events don't link groups
    "min_slot_values": 3,          # titles merge into a template only if the varying word has >= 3 values
    "closure_ratio": 0.6,          # a longer sequence must be at least 60% as common as its sub-sequences
}


def load_events(path="data/events.csv"):
    with open(path, encoding="utf-8") as f:
        return [dict(r, event_id=int(r["event_id"]), duration_s=int(r["duration_s"])) for r in csv.DictReader(f)]


def load_rates(path="company.json"):
    c = json.load(open(path, encoding="utf-8"))
    return c["hourly_rate_usd_assumed"]


# ---------- step 1: title templates ----------
def norm_title(t):
    return re.sub(r"\d+", "#", t.strip().lower())


def build_templates(events):
    """Map (app, action, normalised title) -> template string, merging titles that differ in exactly one word."""
    by_group = defaultdict(set)
    for e in events:
        by_group[(e["app"], e["action"])].add(norm_title(e["window_title"]))
    mapping = {}
    for (app, action), titles in by_group.items():
        titles = sorted(titles)
        parent = {t: t for t in titles}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        words = {t: t.split() for t in titles}
        for i, a in enumerate(titles):
            for b in titles[i + 1:]:
                wa, wb = words[a], words[b]
                if len(wa) == len(wb) and len(wa) > 1 and sum(x != y for x, y in zip(wa, wb)) == 1:
                    parent[find(a)] = find(b)
        clusters = defaultdict(list)
        for t in titles:
            clusters[find(t)].append(t)
        for members in clusters.values():
            if len(members) < CONFIG["min_slot_values"]:      # a real slot (vendor, name...) has many values
                for m in members:
                    mapping[(app, action, m)] = m
                continue
            ws = [words[m] for m in members]
            tpl = " ".join(w[0] if all(x[k] == w[0] for x in ws) else "*" for k, w in enumerate(zip(*ws)))
            for m in members:
                mapping[(app, action, m)] = tpl
    return mapping


# ---------- main ----------
def discover(events):
    rates = load_rates()
    tpl = build_templates(events)
    for e in events:
        e["token"] = (e["app"], e["action"], tpl[(e["app"], e["action"], norm_title(e["window_title"]))])

    seqs = defaultdict(list)                       # person -> events in time order
    for e in events:
        seqs[e["person_id"]].append(e)
    for p in seqs:
        seqs[p].sort(key=lambda e: (e["ts_start"], e["event_id"]))

    n_events = len(events)
    tok_freq = Counter(e["token"] for e in events)
    p_tok = {t: c / n_events for t, c in tok_freq.items()}

    # ---- count n-grams ----
    counts = {n: Counter() for n in CONFIG["ngram_sizes"]}
    positions = 0
    for evs in seqs.values():
        toks = [e["token"] for e in evs]
        for n in CONFIG["ngram_sizes"]:
            for i in range(len(toks) - n + 1):
                counts[n][tuple(toks[i:i + n])] += 1
        positions += len(toks)

    def lift(gram, obs):
        exp = positions
        for t in gram:
            exp *= p_tok[t]
        return obs / exp if exp > 0 else float("inf")

    cands = []
    for n, c in counts.items():
        for gram, obs in c.items():
            if len(set(gram)) < n:                 # skip sequences that repeat the same token (A,A,...)
                continue
            if n > 2:
                sub = max(counts[n - 1][gram[:-1]], counts[n - 1][gram[1:]])
                if obs < CONFIG["closure_ratio"] * sub:
                    continue
            lf = lift(gram, obs)
            if (obs >= CONFIG["min_support_common"] and lf >= CONFIG["min_lift_common"]) or \
               (obs >= CONFIG["min_support_rare"] and lf >= CONFIG["min_lift_rare"]):
                cands.append((n, lf, obs, gram))
    cands.sort(key=lambda x: (-x[0], -x[1]))

    # ---- claim events, longest/strongest first ----
    owner = {}                                     # event_id -> candidate index
    cand_events = defaultdict(set)
    for ci, (n, lf, obs, gram) in enumerate(cands):
        for evs in seqs.values():
            i = 0
            while i <= len(evs) - n:
                window = evs[i:i + n]
                if tuple(e["token"] for e in window) == gram and all(e["event_id"] not in owner for e in window):
                    for e in window:
                        owner[e["event_id"]] = ci
                        cand_events[ci].add(e["event_id"])
                    i += n
                else:
                    i += 1
    live = [ci for ci in range(len(cands)) if cand_events[ci]]

    # ---- merge candidates that share a non-common token ----
    common = {t for t, c in tok_freq.items() if c / n_events > CONFIG["common_token_share"]}
    parent = {ci: ci for ci in live}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    by_token = defaultdict(list)
    for ci in live:
        for t in cands[ci][3]:
            if t not in common:
                by_token[t].append(ci)
    for members in by_token.values():
        for other in members[1:]:
            parent[find(other)] = find(members[0])
    groups = defaultdict(list)
    for ci in live:
        groups[find(ci)].append(ci)

    # ---- build tasks + price them ----
    role_of = {e["person_id"]: e["role"] for e in events}
    dur = {e["event_id"]: (e["duration_s"], role_of[e["person_id"]]) for e in events}
    tasks = []
    for members in groups.values():
        ids = set().union(*(cand_events[ci] for ci in members))
        toks = Counter(t for ci in members for t in cands[ci][3])
        name = " > ".join(f"{a}:{ttl}" for (a, act, ttl), _ in toks.most_common(3))
        cost = sum(dur[i][0] / 3600 * rates[dur[i][1]] for i in ids) / WEEKS
        tasks.append({"name": name, "event_ids": ids, "est_weekly_cost": round(cost, 2),
                      "n_events": len(ids), "n_patterns": len(members)})
    tasks.sort(key=lambda t: -t["est_weekly_cost"])
    return tasks


if __name__ == "__main__":
    found = discover(load_events())
    print(f"{len(found)} tasks discovered (label-free diagnostics)")
    for t in found:
        print(f"  ${t['est_weekly_cost']:7.0f}/wk  {t['n_events']:5d} events  {t['n_patterns']:2d} patterns  {t['name'][:90]}")
