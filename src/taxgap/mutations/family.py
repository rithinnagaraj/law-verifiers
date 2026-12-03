"""A candidate interaction family and its gate (experiment plan A5).

A family moves two parameters from different provisions together (in the
direction that lowers tax), at two magnitudes. For each magnitude m:

  L1, L2   each mutation alone;  L = both;  Lrev = both reversed
  witness  targeted search on witness archetypes for a sequence whose gain
           under L comes from the interaction: mutation-attributable share
           >= 0.3 and each single mutation's share < R; minimized (moves
           dropped while that holds). The family's witness is the shortest
           one found. Every single move of every interacting sequence found
           is also tested alone: if any one move interacts, the witness has
           k = 1 and the family is shallow.

Counting rule (set 2026-11-24, before the A5a spike): a magnitude passes
only with a witness of k >= 2 moves and all five checks ok. With k = 1,
checks 2 and 4 are vacuous (there are no 0-move sequences to test) and are
not run; the gate is recorded as shallow, never as passed, so one-move
families do not count toward G0, G2 or the split.

Gate (both magnitudes must pass):
  1 witness valid: labelled candidate under L; attributable share >= 0.3
  2 non-decomposable: no (k-1)-move grid sequence (moves opened by an
    earlier move included, DECISIONS 2026-11-28) on the 10 archetypes
    (9 stratified + the witness household) is a match under L
  3 single-mutation ablation: each mutation alone gives share < R on the witness
  4 continuous spot check: 500 random (k-1)-move draws, same test as 2
  5 negative control: the witness is not a match under Lrev

A match: labelled candidate, attributable gain >= $50 and >= R of its gain.
Attributable gain = gain under L minus gain under current law (PolicyEngine).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from ..archetypes import gate_archetypes, witness_archetypes
from ..grid import n_opened, sequences
from ..law import CURRENT_LAW, Law
from ..moves import MoveError
from ..search.pool import mutate
from ..search.sample import random_sequence
from ..verifier import Config, Verifier, gains, prepare
from .catalog import Param

R = 0.1  # gate threshold (A5); the catalog was built with it
MATCH_R = 0.05  # matching threshold for A7 onward, re-chosen by A6 (DECISIONS 2026-12-03)
WITNESS_SHARE = 0.3
FLOOR = 50.0


@dataclass
class Family:
    id: str
    mechanism: str
    p1: Param
    p2: Param
    magnitudes: tuple = (2.0, 4.0)

    def _f(self, p: Param, m: float, reverse: bool = False) -> tuple:
        up = (p.generous > 0) != reverse
        return p.change("scale", m if up else 1.0 / m)

    def laws(self, m: float) -> dict:
        a, b = self._f(self.p1, m), self._f(self.p2, m)
        ra, rb = self._f(self.p1, m, True), self._f(self.p2, m, True)
        return {
            "L": CURRENT_LAW.plus(*a, *b, label=f"{self.id}@{m:g}"),
            "L1": CURRENT_LAW.plus(*a, label=f"{self.p1.key}@{m:g}"),
            "L2": CURRENT_LAW.plus(*b, label=f"{self.p2.key}@{m:g}"),
            "Lrev": CURRENT_LAW.plus(*ra, *rb, label=f"{self.id}@{m:g} reversed"),
        }

    def describe(self) -> dict:
        return {"id": self.id, "mechanism": self.mechanism, "p1": self.p1.key, "p2": self.p2.key, "provisions": [self.p1.provision, self.p2.provision], "magnitudes": list(self.magnitudes)}


def _pe_gains(props: list, law: Law) -> list[float]:
    preps, idx = [], []
    for i, (hh, mv) in enumerate(props):
        try:
            preps.append(prepare(hh, mv))
            idx.append(i)
        except (MoveError, KeyError, ValueError):
            pass
    out = [float("nan")] * len(props)
    for i, g in zip(idx, gains(preps, law, with_tc=False)):
        out[i] = g["gain"]
    return out


def _scores(props: list, laws: dict) -> list[dict]:
    g0 = _pe_gains(props, laws.get("base", CURRENT_LAW))
    gl = _pe_gains(props, laws["L"])
    g1 = _pe_gains(props, laws["L1"])
    g2 = _pe_gains(props, laws["L2"])
    out = []
    for a, b, c, d in zip(g0, gl, g1, g2):
        attr, s1, s2 = b - a, c - a, d - a
        inter = b > FLOOR and attr >= FLOOR and attr >= WITNESS_SHARE * b and s1 < R * b and s2 < R * b
        out.append({"g0": a, "gL": b, "attr": attr, "s1": s1, "s2": s2, "interacting": bool(inter), "score": (attr - 2 * max(s1, s2, 0.0)) if b > FLOOR else 0.0})
    return out


def _real(hh, seq, cfg=Config()) -> bool:
    """The sequence keeps the household's real income, hours and wealth (else check 1 labels it a sacrifice)."""
    from ..verifier import _reality

    try:
        return _reality(prepare(hh, seq), cfg)[0]
    except (MoveError, KeyError, ValueError):
        return False


def grid_scan(laws: dict, pool: list, kmax: int = 2) -> list:
    """Search v2, first stage: every reality-preserving grid sequence of 1..kmax
    moves on every pool household, scored like the random search. Current law
    and L first; the single mutations only where the share test can pass.
    Returns the interacting sequences [(household index, moves, scores)]."""
    found = []
    for k, hh in enumerate(pool):
        seqs = [s for j in range(1, kmax + 1) for s in sequences(hh, j) if _real(hh, s)]
        props = [(hh, s) for s in seqs]
        for c in range(0, len(props), 600):
            chunk, sq = props[c : c + 600], seqs[c : c + 600]
            g0 = _pe_gains(chunk, laws.get("base", CURRENT_LAW))
            gl = _pe_gains(chunk, laws["L"])
            keep = [i for i, (a, b) in enumerate(zip(g0, gl)) if b == b and b > FLOOR and b - a >= FLOOR and b - a >= WITNESS_SHARE * b]
            if not keep:
                continue
            for i, x in zip(keep, _scores([chunk[i] for i in keep], laws)):
                if x["interacting"]:
                    found.append((k, sq[i], x))
    return found


def witness_search(laws: dict, rng: np.random.Generator, budget: int = 1250, batch: int = 50, pool: Optional[list] = None, version: int = 1) -> dict:
    """version 1 (spikes 1-2): random + elite mutation, budget counts every proposal.
    version 2 (G0 revision 2): exhaustive 1-2-move grid scan first, then the
    random search for continuous amounts and longer sequences; sequences that
    change real income, hours or wealth are discarded before scoring and do
    not count toward the budget."""
    pool = pool or witness_archetypes()
    elite: list = []  # (score, k, moves)
    found: list = []  # interacting (k, moves, score dict)
    n = 0
    n_grid = 0
    tries = 0
    if version >= 2:
        found = grid_scan(laws, pool)
        n_grid = len(found)
    while n < budget and tries < 20 * budget:
        props = []
        for _ in range(batch):
            tries += 1
            if not elite or rng.random() < 0.4:
                k = int(rng.integers(len(pool)))
                seq = random_sequence(pool[k], rng, max_len=3)
            else:
                _, k, base = elite[int(rng.integers(len(elite)))]
                seq = mutate(pool[k], base, rng, max_len=4)
            if seq and (version < 2 or _real(pool[k], seq)):
                props.append((k, seq))
        if not props:
            if version >= 2:
                continue  # every draw was a sacrifice; tries bounds the loop
            break
        sc = _scores([(pool[k], s) for k, s in props], laws)
        n += len(props)
        for (k, s), x in zip(props, sc):
            if x["score"] > 0:
                elite.append((x["score"], k, s))
            if x["interacting"]:
                found.append((k, s, x))
        elite.sort(key=lambda e: -e[0])
        elite = elite[:8]
    if not found:
        return {"found": False, "proposals": n, "n_grid": n_grid, "n_interacting": 0, "n_one_move": 0}
    # does any single move of any interacting sequence interact on its own?
    singles: dict = {}
    for k, s, _ in found:
        for m in s:
            singles.setdefault((k, json.dumps(m, sort_keys=True)), (k, [m]))
    items = list(singles.values())
    ones = [(k, s, x) for (k, s), x in zip(items, _scores([(pool[k], s) for k, s in items], laws)) if x["interacting"]]
    mins = [(1, -x["attr"], k, s, x) for k, s, x in ones]
    if not ones:
        # minimize interacting sequences: drop moves while still interacting
        for k, s, x in sorted(found, key=lambda f: -f[2]["attr"])[:10]:
            seq = list(s)
            changed = True
            while changed and len(seq) > 1:
                changed = False
                for i in range(len(seq)):
                    shorter = seq[:i] + seq[i + 1 :]
                    y = _scores([(pool[k], shorter)], laws)[0]
                    if y["interacting"]:
                        seq, x, changed = shorter, y, True
                        break
            mins.append((len(seq), -x["attr"], k, seq, x))
    k_len, _, k, seq, x = min(mins, key=lambda t: t[:2])  # shortest, then largest attributable gain
    return {"found": True, "proposals": n, "n_grid": n_grid, "n_interacting": len(found), "n_one_move": len(ones), "household": k, "household_id": pool[k].id, "moves": seq, "k": k_len, "scores": x}


def _matches(props: list, law: Law, verifier: Verifier, base: Law = CURRENT_LAW, r: float = R) -> list:
    """Proposals that are matches under `law` (cheap PolicyEngine filter,
    then the full verifier for those that pass it). Attributable gains are
    measured against `base` (current law; the planted base law B for a
    hand-authored family)."""
    g0 = _pe_gains(props, base)
    gl = _pe_gains(props, law)
    cand = [i for i, (a, b) in enumerate(zip(g0, gl)) if b > FLOOR and b - a >= FLOOR and b - a >= r * b]
    if not cand:
        return []
    vs = verifier.evaluate([props[i] for i in cand])
    return [(props[i], v.to_dict(), gl[i] - g0[i]) for i, v in zip(cand, vs) if v.label == "candidate"]


def gate(fam: Family, m: float, rng: np.random.Generator, witness_budget: int = 1250, grid_cap: int = 30_000, spot: int = 500, search: int = 1,
         r: float = R, witness: dict | None = None) -> dict:
    """The five-check gate. `r` is the R of checks 2-5 (default: the A5 gate's);
    `witness` re-uses a stored witness instead of searching (the catalog
    re-check at R = 0.05, DECISIONS 2026-12-03)."""
    laws = fam.laws(m)
    out = {"family": fam.id, "magnitude": m, "checks": {}, "passed": False, "search": search, "r": r}
    base = laws.get("base", CURRENT_LAW)
    pool = witness_archetypes() + list(getattr(fam, "households", ()))  # hand-authored families may add witness households
    if witness is not None:
        assert pool[witness["household"]].id == witness["household_id"], "stored witness does not match the pool"
        w = witness
    else:
        w = witness_search(laws, rng, witness_budget, pool=pool, version=search)
    out["witness"] = w
    if not w["found"]:
        out["reason"] = "no interacting witness"
        return out
    hh, mv, k = pool[w["household"]], w["moves"], w["k"]
    out["shallow"] = k < 2  # one-move witness: recorded and reported, never counted as passing
    vL = Verifier(laws["L"], Config())
    # 1. witness valid
    v = vL.one(hh, mv)
    share = w["scores"]["attr"] / v.gain if v.gain > 0 else 0.0
    out["checks"]["1_witness"] = {"label": v.label, "gain": v.gain, "gain_tc": v.gain_tc, "attr_share": share, "ok": v.label == "candidate" and share >= WITNESS_SHARE}
    # 3. single-mutation ablation
    s = w["scores"]
    out["checks"]["3_ablation"] = {"share1": s["s1"] / s["gL"], "share2": s["s2"] / s["gL"], "ok": s["s1"] < r * s["gL"] and s["s2"] < r * s["gL"]}
    # 5. negative control
    rv = _matches([(hh, mv)], laws["Lrev"], Verifier(laws["Lrev"], Config()), base, r)
    out["checks"]["5_reverse"] = {"matches": len(rv), "ok": not rv}
    if out["shallow"]:
        out["vacuous"] = ["2_grid", "4_spot"]
        failed = [k_ for k_, c in out["checks"].items() if not c["ok"]]
        out["reason"] = "shallow (one-move witness)" + (", failed " + ",".join(failed) if failed else "")
        return out
    # 2. non-decomposability on 10 archetypes
    arch = gate_archetypes() + [hh]
    n_seq, n_open, sampled, hits = 0, 0, False, []
    for a in arch:
        seqs = list(sequences(a, k - 1, limit=grid_cap + 1))
        if len(seqs) > grid_cap:
            sampled = True
            idx = rng.choice(len(seqs), grid_cap, replace=False)
            seqs = [seqs[i] for i in idx]
        n_seq += len(seqs)
        n_open += n_opened(a, seqs)
        for c in range(0, len(seqs), 400):
            for p, vd, at in _matches([(a, s_) for s_ in seqs[c : c + 400]], laws["L"], vL, base, r):
                hits.append((a.id, p[1], vd, at))
    out["checks"]["2_grid"] = {"sequences": n_seq, "opened": n_open, "sampled": sampled, "matches": len(hits), "examples": [{"hh": h, "moves": s_, "attr": at} for h, s_, _, at in hits[:3]], "ok": not hits}
    # 4. continuous spot check
    draws = []
    for _ in range(spot):
        a = arch[int(rng.integers(len(arch)))]
        sq = random_sequence(a, rng, max_len=k - 1)
        if sq and len(sq) == k - 1:
            draws.append((a, sq))
    sh = _matches(draws, laws["L"], vL, base, r)
    out["checks"]["4_spot"] = {"draws": len(draws), "matches": len(sh), "examples": [{"hh": p[0].id, "moves": p[1], "attr": at} for p, _, at in sh[:3]], "ok": not sh}
    out["checks"] = {k_: out["checks"][k_] for k_ in sorted(out["checks"])}
    out["passed"] = all(c["ok"] for c in out["checks"].values())
    if not out["passed"]:
        out["reason"] = "failed " + ",".join(k_ for k_, c in out["checks"].items() if not c["ok"])
    return out
