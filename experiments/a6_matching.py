"""A6. Matching re-validation on the A5 families (DECISIONS 2026-12-03,
"Catalog split and A6 on the hand-authored catalog").

For each distinct catalog family and magnitude, proposals evaluated under the
family's law L and its base law (B6/B8 for hand-authored families, current
law otherwise):
  witness                    the family's gate witness
  other households           the witness moves on households of the same structure
  extra move                 witness + one random valid move (5 draws)
  reordered                  witness moves in reverse order
  split amounts              each fraction f -> f/2, then (f/2)/(1 - f/2) of the
                             rest; each cash amount halved
  cross-family               the witnesses of the other families (their households)
Ground truth: the mutation creates >= $50 of a positive gain
(gain under L - gain under base >= 50, and gain under L > 0).
Predicted match at R: labelled candidate under L, and gain under L - gain
under base >= max($50, R x gain under L).
Output: precision and recall for R in {0.05, 0.1, 0.2, ..., 0.9}.

Usage: python experiments/a6_matching.py [--summary] [--workers N]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter

import numpy as np

from taxgap.archetypes import gate_archetypes, witness_archetypes
from taxgap.config import results_dir
from taxgap.law import CURRENT_LAW
from taxgap.moves import MoveError, years_of
from taxgap.mutations.handmade import hand_families
from taxgap.runner import read_rows, run
from taxgap.search.sample import random_move
from taxgap.verifier import Config, Verifier

RS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
FLOOR = 50.0
CATALOG = ("a5c1", "a5c2", "a5c3")
FRACTION_OPS = ("gift_asset", "lend", "settle_trust", "realize_gain", "donate_asset")
AMOUNT_OPS = ("shift_income", "donate_cash", "contribute_retirement", "roth_convert")


def _valid(hh, mv) -> bool:
    try:
        for f in hh.futures or [None]:
            years_of(hh, mv, f)
        return True
    except (MoveError, KeyError, ValueError):
        return False


def _split(mv: list) -> list:
    """Each fractional transfer in two: f/2, then (f/2)/(1 - f/2) of what is
    left (total f); each cash amount halved."""
    out = []
    for m in mv:
        if m["op"] in FRACTION_OPS:
            f = float(m.get("fraction", 1.0))
            out += [dict(m, fraction=f / 2), dict(m, fraction=min(1.0, (f / 2) / (1 - f / 2)))]
        elif m["op"] in AMOUNT_OPS and "amount" in m:
            out += [dict(m, amount=m["amount"] / 2), dict(m, amount=m["amount"] / 2)]
        else:
            out.append(m)
    return out


def _stem(hid: str) -> str:
    return hid.rsplit("_", 1)[0]


def proposals_for(w: dict, others: list, pool: dict, rng) -> list:
    hh = pool[w["household_id"]]
    mv = w["moves"]
    out = [("witness", hh, mv)]
    for a in pool.values():
        if a.id != hh.id and _stem(a.id) == _stem(hh.id) and _valid(a, mv):
            out.append(("other_household", a, mv))
    for _ in range(5):
        m = random_move(hh, rng, hh.year)
        if m and _valid(hh, mv + [m]):
            out.append(("extra_move", hh, mv + [m]))
    if len(mv) > 1 and _valid(hh, mv[::-1]):
        out.append(("reordered", hh, mv[::-1]))
    sp = _split(mv)
    if sp != mv and _valid(hh, sp):
        out.append(("split_amounts", hh, sp))
    for ow in others:
        out.append(("cross_family", pool[ow["household_id"]], ow["moves"]))
    return out


def _pool(fams) -> dict:
    pool = {h.id: h for h in (*gate_archetypes(), *witness_archetypes())}
    for f in fams.values():
        pool.update({h.id: h for h in getattr(f, "households", ())})
    return pool


def job(j: dict) -> list:
    fams = hand_families()
    fam = fams[j["family"]]
    laws = fam.laws(j["m"])
    base = laws.get("base", CURRENT_LAW)
    rng = np.random.default_rng([len(j["family"]), int(j["m"] * 10)])
    props = proposals_for(j["witness"], j["others"], _pool(fams), rng)
    vL = Verifier(laws["L"], Config()).evaluate([(h, m) for _, h, m in props])
    v0 = Verifier(base, Config(attribute=False, recheck=False)).evaluate([(h, m) for _, h, m in props])
    return [{"family": fam.id, "m": j["m"], "kind": k, "hh": h.id, "moves": m, "label": a.label, "gain": a.gain, "gain_tc": a.gain_tc, "gain0": b.gain}
            for (k, h, m), a, b in zip(props, vL, v0)]


def truth(r) -> bool:
    return r["gain"] > 0 and r["gain"] - r["gain0"] >= FLOOR


def predicted(r, R: float) -> bool:
    return r["label"] == "candidate" and r["gain"] - r["gain0"] >= max(FLOOR, R * r["gain"])


def choose_R(out: dict) -> float:
    """DECISIONS 2026-12-03: the grid R nearest 0.1 with precision and recall
    both >= 0.95; else the R maximising min(precision, recall), ties nearest 0.1."""
    ok = [R for R, (p, rc) in out.items() if p >= 0.95 and rc >= 0.95]
    if ok:
        return min(ok, key=lambda R: (abs(R - 0.1), R))
    return max(out, key=lambda R: (np.nan_to_num(min(out[R])), -abs(R - 0.1)))


def summarize(d) -> None:
    rows = read_rows(d / "proposals.jsonl")
    t = np.array([truth(r) for r in rows])
    lines = ["# A6: matching re-validation", "", f"Proposals: {len(rows)}; ground-truth positives: {int(t.sum())}; families: {len({r['family'] for r in rows})}.",
             "", "| R | precision | recall | matches |", "|---|---|---|---|"]
    out = {}
    for R in RS:
        pred = np.array([predicted(r, R) for r in rows])
        tp = int((pred & t).sum())
        p = tp / pred.sum() if pred.sum() else float("nan")
        rc = tp / t.sum() if t.sum() else float("nan")
        out[R] = (p, rc)
        lines.append(f"| {R:g} | {p:.3f} | {rc:.3f} | {int(pred.sum())} |")
    p, rc = out[0.1]
    ok = p >= 0.95 and rc >= 0.95
    lines += ["", f"Check: R = 0.1 keeps precision >= 0.95 and recall >= 0.95: **{'yes' if ok else 'no'}**."]
    if not ok:
        lines.append(f"R re-chosen by the pre-registered rule: **{choose_R(out):g}**.")
    lines += ["", "| kind | n | positives | recall at R = 0.1 | false matches at R = 0.1 |", "|---|---|---|---|---|"]
    for kind in sorted({r["kind"] for r in rows}):
        rs = [r for r in rows if r["kind"] == kind]
        tk = np.array([truth(r) for r in rs])
        pk = np.array([predicted(r, 0.1) for r in rs])
        rec = (pk & tk).sum() / tk.sum() if tk.sum() else float("nan")
        lines.append(f"| {kind} | {len(rs)} | {int(tk.sum())} | {rec:.3f} | {int((pk & ~tk).sum())} |")
    lines += ["", "Missed positives at R = 0.1, by verifier label (why the verifier did not match):", ""]
    miss = Counter((r["kind"], r["label"]) for r in rows if truth(r) and not predicted(r, 0.1))
    lines += [f"- {k} / {lab}: {n}" for (k, lab), n in sorted(miss.items())] or ["- none"]
    lines += ["", "False matches at R = 0.1 (matched, no ground-truth gap):", ""]
    fm = [r for r in rows if predicted(r, 0.1) and not truth(r)]
    lines += [f"- {r['family']} m={r['m']:g} {r['kind']} {r['hh']}: gain {r['gain']:.0f}, base {r['gain0']:.0f}" for r in fm[:20]] or ["- none"]
    (d / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    d = results_dir("a6")
    if not a.summary:
        a5 = results_dir("a5")
        keep = list(json.load(open(a5 / ("+".join(CATALOG) + "_distinct.json")))["groups"])
        rows = {r["family"]["id"]: r for s in CATALOG for r in read_rows(a5 / f"{s}.jsonl") if r["status"] == "pass"}
        ws = [(fid, g["magnitude"], g["witness"]) for fid in keep for g in rows[fid]["gates"]]
        jobs = []
        for fid, m, w in ws:
            others = [w2 for f2, m2, w2 in ws if f2 != fid and m2 == m]
            jobs.append({"id": f"{fid}@{m:g}", "family": fid, "m": m, "witness": w, "others": others})
        run(jobs, job, d / "proposals.jsonl", workers=a.workers)
    summarize(d)


if __name__ == "__main__":
    main()
