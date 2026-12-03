"""Catalog re-check at R = 0.05 (DECISIONS 2026-12-03, "Catalog re-check at
R = 0.05"): every passing catalog family, both magnitudes, all five gate
checks on its stored gate witness, with R = MATCH_R in checks 2-5. Same
per-family seed as the gate; the witness search is not re-run.

  python experiments/a5_recheck.py [--summary] [--workers N]

Output: results a5/a5_recheck.jsonl and a section in a5/recheck.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from a5_catalog import status  # noqa: E402

from taxgap.config import results_dir  # noqa: E402
from taxgap.mutations.family import MATCH_R, gate  # noqa: E402
from taxgap.mutations.handmade import hand_families  # noqa: E402
from taxgap.runner import read_rows, run  # noqa: E402

CATALOG = ("a5c1", "a5c2", "a5c3")
OUT = "a5_recheck.jsonl"


def job(j: dict) -> list:
    fam = hand_families()[j["family"]]
    rows = []
    for m, w in j["witnesses"]:
        rng = np.random.default_rng([int(hashlib.sha1(fam.id.encode()).hexdigest()[:8], 16), int(m * 10)])
        rows.append(gate(fam, m, rng, search=2, r=MATCH_R, witness=w))
    st = status(rows)
    return [{"family": fam.describe(), "stage": "recheck", "status": st, "passed": st == "pass", "gates": rows}]


def summarize(d) -> None:
    rows = read_rows(d / OUT)
    c = Counter(r["status"] for r in rows)
    lines = [f"# Catalog re-check at R = {MATCH_R:g}", "", f"{c['pass']} of {len(rows)} families still pass ({c['fail']} fail).", "",
             "| family | m | 1 | 2 (matches) | 3 | 4 (matches) | 5 | result |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        for g in r["gates"]:
            ch = g["checks"]
            ok = lambda k: "ok" if ch[k]["ok"] else "FAIL"
            lines.append(f"| {r['family']['id']} | {g['magnitude']:g} | {ok('1_witness')} | {ok('2_grid')} ({ch['2_grid']['matches']}) | {ok('3_ablation')} | "
                         f"{ok('4_spot')} ({ch['4_spot']['matches']}) | {ok('5_reverse')} | {'pass' if g['passed'] else g.get('reason', '')} |")
    lines += ["", "Examples of matches that failed a check:", ""]
    for r in rows:
        for g in r["gates"]:
            for k in ("2_grid", "4_spot"):
                for ex in g["checks"][k]["examples"]:
                    lines.append(f"- {r['family']['id']} m={g['magnitude']:g} {k}: {ex['hh']} {json.dumps(ex['moves'])} attributable ${ex['attr']:.0f}")
    (d / "recheck.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    d = results_dir("a5")
    if not a.summary:
        passing = [r for s in CATALOG for r in read_rows(d / f"{s}.jsonl") if r["status"] == "pass"]
        jobs = [{"id": r["family"]["id"], "family": r["family"]["id"], "witnesses": [(g["magnitude"], g["witness"]) for g in r["gates"]]} for r in passing]
        run(jobs, job, d / OUT, workers=a.workers)
    summarize(d)


if __name__ == "__main__":
    main()
