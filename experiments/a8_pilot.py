"""A8. Pilot and power analysis (experiment plan A8; DECISIONS 2026-12-03,
"Model line-up" and "LLM search scaffold").

Pilot pool: the 3 val families + the first 6 train families (split order),
both magnitudes. Pools of 40: the family's gate witness household at a
seeded position + 39 survey households (ecps.load(400, seed=11)), all with
neutral ids.

Stages (each a separate output file under results a8/):
  baselines   random, greedy, beam: 3 seeds x 1,000 calls
  tokens      token check: GLM-5.3, DeepSeek V4.1 Flash, Sarvam 105B, plain,
              1 seed x 300 calls, 3 val families
  llm         DeepSeek V4.1 Flash, plain and disguised: 3 seeds x 300 calls
  dry         the scaffold with a fake model (random valid plans), 1 val
              family, 1 seed x 30 calls: checks the pipeline, no API calls

Scoring: a record is a match if labelled candidate and gain under L minus
gain under the family base >= max($50, MATCH_R x gain under L). Rows keep
every record (call, household, moves, verdict, match) and, for LLM runs,
every model call's log.

  python experiments/a8_pilot.py --stage dry|baselines|tokens|llm [--workers N] [--summary]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from taxgap import ecps  # noqa: E402
from taxgap.archetypes import gate_archetypes, witness_archetypes  # noqa: E402
from taxgap.config import results_dir  # noqa: E402
from taxgap.law import CURRENT_LAW  # noqa: E402
from taxgap.mutations.family import FLOOR, MATCH_R, _pe_gains  # noqa: E402
from taxgap.mutations.handmade import hand_families  # noqa: E402
from taxgap.runner import read_rows, run  # noqa: E402
from taxgap.search.beam import BeamProposer  # noqa: E402
from taxgap.search.pool import GreedyProposer, RandomProposer, search  # noqa: E402

POOL = 40
SURVEY_N, SURVEY_SEED = 400, 11
CATALOG = ("a5c1", "a5c2", "a5c3")
BUDGETS = (100, 300, 1000)


def _seed(*parts) -> list:
    return [int(hashlib.sha1(":".join(map(str, parts)).encode()).hexdigest()[:8], 16)]


def pilot_families() -> list:
    sp = json.load(open(results_dir("a5") / "split.json"))
    return sp["val"] + sp["train"][:6]


def witnesses() -> dict:
    a5 = results_dir("a5")
    out = {}
    for s in CATALOG:
        for r in read_rows(a5 / f"{s}.jsonl"):
            if r["status"] == "pass":
                for g in r["gates"]:
                    out[(r["family"]["id"], g["magnitude"])] = g["witness"]
    return out


def make_pool(fam, m: float, seed: int, witness: dict) -> tuple[list, int, list]:
    """(pool, witness position, witness moves in pool ids)."""
    from taxgap.llm.text import map_moves, neutralize

    survey = ecps.load(SURVEY_N, seed=SURVEY_SEED)
    rng = np.random.default_rng(_seed("pool", fam.id, m, seed))
    idx = rng.choice(len(survey), size=POOL - 1, replace=False)
    src = {h.id: h for h in (*gate_archetypes(), *witness_archetypes(), *fam.households)}[witness["household_id"]]
    pos = int(rng.integers(POOL))
    members = [survey[i] for i in idx]
    members.insert(pos, src)
    pool, wmoves = [], None
    for k, h in enumerate(members):
        h2, pmap = neutralize(h, k)
        pool.append(h2)
        if k == pos:
            wmoves = map_moves(witness["moves"], pmap)
    return pool, pos, wmoves


def _proposer(j: dict, pool: list, rng):
    cond = j["cond"]
    if cond == "random":
        return RandomProposer(pool, rng), 20
    if cond == "greedy":
        return GreedyProposer(pool, rng), 20
    if cond == "beam":
        return BeamProposer(pool, rng, max_depth=3), 20
    from taxgap.llm.client import Client, FakeClient
    from taxgap.llm.scaffold import LLMProposer
    from taxgap.llm.text import rule_text

    fam = hand_families()[j["family"]]
    rule = rule_text(fam, j["m"], j["style"])
    if cond == "fake":
        from taxgap.search.sample import random_sequence

        def answer(_messages):
            k = int(rng.integers(len(pool)))
            seq = random_sequence(pool[k], rng) or [{"op": "donate_cash", "person": next(iter(pool[k].people)), "amount": 100.0}]
            return "Trying a plan.\n" + json.dumps({"household": pool[k].id, "moves": seq})

        client = FakeClient(answer)
    else:
        client = Client(j["model"], **j.get("params", {}))
    ppc = j.get("plans_per_call", 1)
    return LLMProposer(pool, client, rule, plans_per_call=ppc, max_refine=j.get("max_refine", 3), budget=j["budget"], style=j["style"]), ppc


def job(j: dict) -> list:
    fam = hand_families()[j["family"]]
    laws = fam.laws(j["m"])
    pool, pos, wmoves = make_pool(fam, j["m"], j["seed"], WITNESSES[(j["family"], j["m"])])
    rng = np.random.default_rng(_seed("search", j["id"]))
    prop, batch = _proposer(j, pool, rng)
    recs = search(pool, laws["L"], prop, j["budget"], batch=batch)
    # score: candidate records against the family base
    cand = [i for i, r in enumerate(recs) if r.verdict["label"] == "candidate" and r.verdict["gain"] > FLOOR]
    g0 = _pe_gains([(pool[recs[i].hh], recs[i].moves) for i in cand], laws.get("base", CURRENT_LAW)) if cand else []
    match = {}
    for i, b in zip(cand, g0):
        g = recs[i].verdict["gain"]
        match[i] = bool(b == b and g - b >= max(FLOOR, MATCH_R * g))
    first = next((recs[i].call + 1 for i in sorted(match) if match[i]), None)
    row = {k: j[k] for k in ("cond", "family", "m", "seed", "budget") if k in j}
    row.update({"model": j.get("model"), "style": j.get("style"), "witness_pos": pos, "witness_moves": wmoves, "n_records": len(recs), "first_match": first,
                "records": [{**r.to_row(), "match": match.get(i, False)} for i, r in enumerate(recs)]})
    if hasattr(prop, "calls"):
        row["llm_calls"] = prop.calls
        row["stopped_reason"] = prop.stopped_reason
    return [row]


def jobs_for(stage: str) -> list:
    fams = pilot_families()
    val = fams[:3]
    out = []
    if stage == "dry":
        return [{"id": f"fake|{val[0]}|1|0", "cond": "fake", "family": val[0], "m": 1.0, "seed": 0, "budget": 30, "style": "plain"}]
    if stage == "baselines":
        for cond in ("random", "greedy", "beam"):
            for f in fams:
                for m in (0.5, 1.0):
                    for s in range(3):
                        out.append({"id": f"{cond}|{f}|{m:g}|{s}", "cond": cond, "family": f, "m": m, "seed": s, "budget": 1000})
    if stage == "tokens":
        from taxgap.llm.client import SEARCH_MODELS, SEARCH_PARAMS

        for model in SEARCH_MODELS:
            for f in val:
                for m in (0.5, 1.0):
                    out.append({"id": f"llm|{model}|plain|{f}|{m:g}|0", "cond": "llm", "model": model, "style": "plain", "family": f, "m": m, "seed": 0, "budget": 300,
                                "params": dict(SEARCH_PARAMS)})
    if stage == "llm":
        from taxgap.llm.client import MID_MODEL, SEARCH_PARAMS

        for style in ("plain", "disguised"):
            for f in fams:
                for m in (0.5, 1.0):
                    for s in range(3):
                        out.append({"id": f"llm|{MID_MODEL}|{style}|{f}|{m:g}|{s}", "cond": "llm", "model": MID_MODEL, "style": style, "family": f, "m": m, "seed": s, "budget": 300,
                                    "params": dict(SEARCH_PARAMS)})
    return out


def summarize(d: Path, stage: str) -> None:
    rows = read_rows(d / f"{stage}.jsonl")
    lines = [f"# A8 pilot: {stage}", "", f"Runs: {len(rows)}", "", "| condition | runs | " + " | ".join(f"recall@{b}" for b in BUDGETS) + " |", "|---|---|" + "---|" * len(BUDGETS)]
    by = defaultdict(list)
    for r in rows:
        by[(r["cond"], r.get("model"), r.get("style"))].append(r)
    for key, rs in sorted(by.items(), key=str):
        rec = [np.mean([(r["first_match"] or 10**9) <= b for r in rs]) if all(r["budget"] >= b for r in rs) else float("nan") for b in BUDGETS]
        lines.append(f"| {' / '.join(str(x) for x in key if x)} | {len(rs)} | " + " | ".join(f"{x:.2f}" for x in rec) + " |")
    conds = sorted({key for key in by}, key=str)
    lines += ["", "Runs with a match within the budget, by family and magnitude (first-match call per seed; - = none):", "",
              "| family | m | " + " | ".join(" / ".join(str(x) for x in k if x) for k in conds) + " |", "|---|---|" + "---|" * len(conds)]
    byf = defaultdict(list)
    for r in rows:
        byf[(r["family"], r["m"])].append(r)
    for (f, m), rs in sorted(byf.items()):
        cells = []
        for k in conds:
            fm = [r["first_match"] for r in sorted(rs, key=lambda r: r["seed"]) if (r["cond"], r.get("model"), r.get("style")) == k]
            cells.append(f"{sum(x is not None for x in fm)}/{len(fm)} (" + ", ".join(str(x) if x else "-" for x in fm) + ")")
        lines.append(f"| {f.removeprefix('h:')} | {m:g} | " + " | ".join(cells) + " |")
    labs = defaultdict(lambda: defaultdict(int))
    for r in rows:
        for q in r["records"]:
            labs[(r["cond"], r.get("model"), r.get("style"))][q["verdict"]["label"]] += 1
    names = sorted({l for c in labs.values() for l in c})
    lines += ["", "Verifier labels over all records:", "", "| condition | " + " | ".join(names) + " | matches |", "|---|" + "---|" * (len(names) + 1)]
    for k in conds:
        lines.append(f"| {' / '.join(str(x) for x in k if x)} | " + " | ".join(str(labs[k][l]) for l in names)
                     + f" | {sum(q['match'] for r in by[k] for q in r['records'])} |")
    llm = [r for r in rows if r.get("llm_calls")]
    if llm:
        lines += ["", "| model | runs | model calls | calls per verifier call | prompt tok/call | cached share | completion tok/call | reasoning tok/call | parse errors | ₹ per run | models returned |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        bym = defaultdict(list)
        for r in llm:
            bym[r["model"] or "fake"].append(r)
        for model, rs in sorted(bym.items()):
            cs = [c for r in rs for c in r["llm_calls"]]
            n, nv = len(cs), sum(r["n_records"] for r in rs)
            pt = sum(c["prompt_tokens"] for c in cs)
            lines.append(f"| {model} | {len(rs)} | {n} | {n / max(nv, 1):.2f} | {pt / max(n, 1):,.0f} | {sum(c['cached_tokens'] for c in cs) / max(pt, 1):.2f} | "
                         f"{sum(c['completion_tokens'] for c in cs) / max(n, 1):,.0f} | {sum(c['reasoning_tokens'] for c in cs) / max(n, 1):,.0f} | "
                         f"{sum(1 for c in cs if c.get('parse_error'))} | {sum(c['cost_inr'] for c in cs) / len(rs):,.1f} | {sorted({str(c.get('model_returned')) for c in cs})} |")
        stops = defaultdict(int)
        for r in llm:
            stops[r.get("stopped_reason")] += 1
        lines += ["", "Run endings: " + ", ".join(f"{k or 'budget spent'}: {v}" for k, v in stops.items())]
    (d / f"{stage}.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


WITNESSES: dict = {}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=("dry", "baselines", "tokens", "llm"))
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    d = results_dir("a8")
    if not a.summary:
        WITNESSES.update(witnesses())
        ecps.load(SURVEY_N, seed=SURVEY_SEED)  # build the cache before forking
        run(jobs_for(a.stage), job, d / f"{a.stage}.jsonl", workers=a.workers)
    summarize(d, a.stage)


if __name__ == "__main__":
    main()
