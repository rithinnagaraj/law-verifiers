"""Catalog re-check at R = 0.05 (DECISIONS 2026-12-03): the gate re-uses a
stored witness and applies the given R; with defaults it is unchanged."""

import json
from pathlib import Path

import numpy as np
import pytest

from taxgap.mutations.family import MATCH_R, R, gate
from taxgap.mutations.handmade import hand_families

ROWS = Path(__file__).parents[1] / "results" / "a5" / "a5c3.jsonl"


def _stored(fid, m):
    for line in open(ROWS):
        for r in json.loads(line)["rows"]:
            if r["family"]["id"] == fid:
                return next(g for g in r["gates"] if g["magnitude"] == m)


def test_gate_reuses_the_stored_witness_at_the_given_r():
    fam = hand_families()["h:sub_student_dividends"]
    g0 = _stored(fam.id, 1.0)
    g = gate(fam, 1.0, np.random.default_rng(0), grid_cap=40, spot=20, search=2, r=MATCH_R, witness=g0["witness"])
    assert g["r"] == MATCH_R and g["witness"] == g0["witness"]
    assert g["checks"]["1_witness"]["gain"] == pytest.approx(g0["checks"]["1_witness"]["gain"], abs=1)
    assert g["checks"]["1_witness"]["label"] == "candidate"
    assert g["checks"]["3_ablation"]["ok"] and g["checks"]["5_reverse"]["ok"]


def test_a_mismatched_witness_is_refused():
    fam = hand_families()["h:sub_student_dividends"]
    w = dict(_stored(fam.id, 1.0)["witness"], household_id="not_a_household")
    with pytest.raises(AssertionError):
        gate(fam, 1.0, np.random.default_rng(0), grid_cap=40, spot=20, search=2, r=MATCH_R, witness=w)


def test_default_r_is_the_gate_r():
    assert R == 0.1 and MATCH_R == 0.05
