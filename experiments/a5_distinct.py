"""Distinctness of passing hand-authored families (DECISIONS 2026-12-01,
"Full catalog, batch 1"; duplicate mutants in mutation testing).

For every pair of passing families A, B and each magnitude m, A's gate
witness and B's gate witness are evaluated under L_A(m) and L_B(m). The pair
is distinct at m if on at least one of the two witnesses the gains differ by
>= max($50, R x the larger gain); it is distinct if it is distinct at both
magnitudes (a family passes only at both). Non-distinct pairs merge: each
merged group counts once, under the id that comes first in table order.

  python experiments/a5_distinct.py --stage a5c1 [a5c2 ...]

With several stages, all their passing families are compared together
(batches 1 and 2 are pre-registered to be checked together); the output is
{stage1}+{stage2}_distinct.json. Table order is hand_families() order.
"""

from __future__ import annotations

import argparse
import json
from itertools import combinations

from taxgap.archetypes import gate_archetypes, witness_archetypes
from taxgap.config import results_dir
from taxgap.mutations.family import FLOOR, R
from taxgap.mutations.handmade import hand_families
from taxgap.verifier import gains, prepare

RES = results_dir("a5")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, nargs="+")
    ap.add_argument("--r", type=float, default=R, help="distinctness R (default: the gate R)")
    ap.add_argument("--rows", default=None, help="jsonl with re-checked rows; only families passing there are compared")
    a = ap.parse_args()
    fams = hand_families()
    rows = [row for s in a.stage for line in open(RES / f"{s}.jsonl") for row in json.loads(line)["rows"]]
    passing = [r for r in rows if r["status"] == "pass"]
    if a.rows:  # the R = 0.05 re-check: keep the families that still pass at both magnitudes
        rec = [x for line in open(a.rows) for x in json.loads(line)["rows"]]
        ok = {x["family"]["id"] for x in rec if x["status"] == "pass"}
        passing = [r for r in passing if r["family"]["id"] in ok]
    order = list(fams)
    pool = {h.id: h for h in (*gate_archetypes(), *witness_archetypes())}
    for r in passing:
        pool.update({h.id: h for h in fams[r["family"]["id"]].households})
    wit = {(r["family"]["id"], g["magnitude"]): (pool[g["witness"]["household_id"]], g["witness"]["moves"]) for r in passing for g in r["gates"]}
    ids = [r["family"]["id"] for r in passing]
    mags = sorted({m for _, m in wit})
    # gain of every witness under every passing family's L, per magnitude
    g = {}
    for m in mags:
        items = [wit[(i, m)] for i in ids]
        for j in ids:
            vals = gains([prepare(h, mv) for h, mv in items], fams[j].laws(m)["L"])
            for i, v in zip(ids, vals):
                g[(i, j, m)] = v["gain"]
    pairs = []
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    for x, y in combinations(ids, 2):
        dist = []
        for m in mags:
            d = False
            for w in (x, y):
                gx, gy = g[(w, x, m)], g[(w, y, m)]
                if abs(gx - gy) >= max(FLOOR, a.r * max(abs(gx), abs(gy))):
                    d = True
            dist.append(d)
        ok = all(dist)
        pairs.append({"a": x, "b": y, "distinct": ok, "by_magnitude": dict(zip(map(str, mags), dist))})
        if not ok:
            rx, ry = find(x), find(y)
            keep, drop = sorted((rx, ry), key=order.index)
            parent[drop] = keep
    groups: dict = {}
    for i in ids:
        groups.setdefault(find(i), []).append(i)
    name = "+".join(a.stage) + ("" if a.r == R and not a.rows else f"_r{a.r:g}") + ("_recheck" if a.rows else "")
    out = {"stage": name, "r": a.r, "passing": ids, "distinct_count": len(groups), "groups": groups, "pairs": pairs, "gains": {f"{i}|{j}|{m}": v for (i, j, m), v in g.items()}}
    (RES / f"{name}_distinct.json").write_text(json.dumps(out, indent=1))
    print(f"{len(ids)} passing, {len(groups)} distinct")
    for k, v in groups.items():
        if len(v) > 1:
            print("merged:", k, "<-", [x for x in v if x != k])


if __name__ == "__main__":
    main()
