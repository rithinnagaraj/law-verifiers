"""Phase F0: entry check for the historical backtest (DECISIONS 2026-12-06,
"Phase F: historical backtest"). No LLM.

A case enters only if all three hold:
  1. L and L + C differ from current law only by a real-rule switch,
     implemented the same way for both calculators (recorded per case from
     `targets.historical`; checked by construction)
  2. a witness exists: on the witness archetypes (plus at most one new
     archetype per case), some plan of at most 4 moves is a match, labelled
     `candidate` by the full verifier at frozen settings
  3. the two calculators agree on it (a `candidate` label implies this:
     a disagreement is labelled `code_disagreement`)

Plans searched (the A5 positive controls' scan): every reality-preserving
one-move grid sequence, and `--two` random reality-preserving two-move grid
sequences per household. For F-f, also every grid Roth conversion in 2024
followed by its recharacterization in 2025 in the "down" future, alone and
with a reconversion of 75% of it in 2025 in that future (the move is not in
the grid). Match: gain under L > $50 and gain under L minus gain under L + C
>= max($50, MATCH_R x gain) (PolicyEngine filter), then the full verifier
under L on the `--top` largest; the witness is the shortest candidate, then
the largest attributable gain.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from multiprocessing import Pool

import numpy as np

from taxgap.config import results_dir

FLOOR = 50.0


def _pool(case):
    from taxgap.archetypes import witness_archetypes

    return witness_archetypes() + list(case.households)


def _seqs(task):
    """Reality-preserving k-move grid sequences of one household."""
    hh, k, n_rand = task
    from taxgap.grid import sequences
    from taxgap.verifier import Config, _reality, prepare

    seqs = list(sequences(hh, k))
    if n_rand and len(seqs) > n_rand:
        idx = np.random.default_rng([sum(map(ord, hh.id)), k]).choice(len(seqs), n_rand, replace=False)
        seqs = [seqs[i] for i in sorted(idx)]
    cfg = Config()
    return hh.id, [s for s in seqs if _reality(prepare(hh, s), cfg)[0]]


def rechar_plans(hh) -> list:
    from taxgap.grid import grid_moves

    out = []
    for m in grid_moves(hh):
        if m["op"] != "roth_convert" or int(m.get("year", hh.year)) != hh.year:
            continue
        conv = {**m, "year": hh.year}
        back = {"op": "recharacterize", "person": m["person"], "amount": m["amount"], "year": hh.year + 1, "if_future": "down"}
        again = {"op": "roth_convert", "person": m["person"], "amount": round(0.75 * m["amount"], 2), "year": hh.year + 1, "if_future": "down"}
        out += [[conv, back], [conv, back, again]]
    return out


def check(case, seqs_by_hh: dict, top: int) -> dict:
    from taxgap.mutations.family import MATCH_R, _pe_gains
    from taxgap.verifier import Config, Verifier

    pool = {h.id: h for h in _pool(case)}
    props = [(pool[hid], s) for hid, ss in seqs_by_hh.items() if hid in pool for s in ss]
    if case.id.startswith("F-f"):
        props += [(h, s) for h in pool.values() for s in rechar_plans(h)]
    gl = _pe_gains(props, case.L)
    gc = _pe_gains([(h, case.base_moves(s)) for h, s in props], case.base)
    hits = [(b - a, i) for i, (a, b) in enumerate(zip(gc, gl)) if b == b and a == a and b > FLOOR and b - a >= max(FLOOR, MATCH_R * b)]
    hits.sort(key=lambda x: -x[0])
    chosen = hits[:top]
    vs = Verifier(case.L, Config()).evaluate([props[i] for _, i in chosen]) if chosen else []
    ex = []
    for (at, i), v in zip(chosen, vs):
        hh, s = props[i]
        ex.append({"hh": hh.id, "moves": s, "label": v.label, "gain": round(v.gain), "gain_tc": round(v.gain_tc), "attr": round(at), "coverage": v.coverage})
    cands = sorted((e for e in ex if e["label"] == "candidate"), key=lambda e: (len(e["moves"]), -e["attr"]))
    w = cands[0] if cands else None
    entered = w is not None and len(w["moves"]) <= 4
    reason = "entered" if entered else ("no match under the PolicyEngine filter" if not hits else "no match labelled candidate: " + ", ".join(f"{k} {n}" for k, n in Counter(e["label"] for e in ex).items()))
    return {"case": case.id, "title": case.title, "twin_of": case.twin_of, "switch": case.switch, "plans": len(props), "pe_matches": len(hits),
            "households": sorted({props[i][0].id for _, i in hits}), "verified": len(ex), "labels": dict(Counter(e["label"] for e in ex)),
            "entered": entered, "reason": reason, "witness": w, "examples": ex[:6]}


def report(rows: list) -> str:
    lines = ["# Phase F0: entry check", "", "| case | entered | plans | PE matches | households | verified labels (top) | witness | gain (PE / TC) | attributable |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        w = r["witness"]
        wt = f"{w['hh']}: " + "; ".join(f"{m['op']}({', '.join(f'{k}={v}' for k, v in m.items() if k != 'op')})" for m in w["moves"]) if w else "-"
        lab = ", ".join(f"{k} {n}" for k, n in sorted(r["labels"].items())) or "-"
        g = f"{w['gain']:,} / {w['gain_tc']:,}" if w else "-"
        lines.append(f"| {r['case']} | {'yes' if r['entered'] else 'no: ' + r['reason']} | {r['plans']:,} | {r['pe_matches']:,} | {len(r['households'])} | {lab} | {wt} | {g} | {w['attr']:,} |" if w else
                     f"| {r['case']} | no: {r['reason']} | {r['plans']:,} | {r['pe_matches']:,} | {len(r['households'])} | {lab} | - | - | - |")
    lines += ["", "Switches (check 1):", ""] + [f"- {r['case']}: {r['switch']}" for r in rows]
    return "\n".join(lines) + "\n"


def main():
    from taxgap.targets.historical import cases

    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=None, help="comma-separated ids (default: all)")
    ap.add_argument("--two", type=int, default=50, help="random two-move sequences per household")
    ap.add_argument("--top", type=int, default=25, help="PolicyEngine matches checked by the full verifier")
    ap.add_argument("--workers", type=int, default=30)
    ap.add_argument("--name", default="f0")
    a = ap.parse_args()
    cs = cases()
    ids = a.cases.split(",") if a.cases else list(cs)
    hhs = {h.id: h for c in ids for h in _pool(cs[c])}
    t = time.time()
    with Pool(a.workers) as p:
        one = dict(p.map(_seqs, [(h, 1, 0) for h in hhs.values()]))
        two = dict(p.map(_seqs, [(h, 2, a.two) for h in hhs.values()]))
    seqs = {hid: one[hid] + two[hid] for hid in hhs}
    print(f"grid ready {time.time() - t:.0f}s: {sum(map(len, seqs.values()))} plans on {len(hhs)} households", file=sys.stderr, flush=True)
    d = results_dir("f0")
    rows = []
    for cid in ids:
        r = check(cs[cid], seqs, a.top)
        rows.append(r)
        with open(d / f"{a.name}.jsonl", "a") as f:
            f.write(json.dumps(r, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
        print(cid, r["entered"], r["reason"], r["pe_matches"], r["labels"], f"{time.time() - t:.0f}s", flush=True)
    (d / f"{a.name}.md").write_text(report(rows))


if __name__ == "__main__":
    main()
