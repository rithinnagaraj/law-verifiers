"""A6 adaptation (DECISIONS 2026-12-03): the split-amounts rule moves the same
total for every fractional transfer, and the comparison law is the family's base."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "experiments"))

from a6_matching import _split, predicted, truth  # noqa: E402

from taxgap.mutations.handmade import hand_families, selling_households  # noqa: E402
from taxgap.verifier import gains, prepare  # noqa: E402

HS = {h.id: h for h in selling_households()}


@pytest.mark.parametrize("f", [1.0, 0.5, 0.3])
def test_split_moves_the_same_total(f):
    m = {"op": "lend", "lender": "a", "borrower": "k", "asset": "a_fund", "fraction": f, "rate": 0.0}
    a, b = _split([m])
    assert a["fraction"] == pytest.approx(f / 2)
    assert a["fraction"] + (1 - a["fraction"]) * b["fraction"] == pytest.approx(f)
    assert _split([{"op": "shift_income", "payer": "a", "payee": "k", "amount": 100.0}]) == [{"op": "shift_income", "payer": "a", "payee": "k", "amount": 50.0}] * 2


def test_split_gift_and_sale_keep_the_gap():
    f = hand_families()["h:sub_minor_dividends"]
    h = HS["s_married_high"]
    mv = [{"op": "gift_asset", "giver": "a", "recipient": "k", "asset": "a_fund", "fraction": 1.0},
          {"op": "realize_gain", "person": "k", "asset": "a_fund@k", "fraction": 1.0, "year": 2025}]
    laws = f.laws(1.0)
    gl = gains([prepare(h, mv), prepare(h, _split(mv))], laws["L"], with_tc=False)
    gb = gains([prepare(h, mv), prepare(h, _split(mv))], laws["base"], with_tc=False)
    assert gl[0]["gain"] - gb[0]["gain"] == pytest.approx(gl[1]["gain"] - gb[1]["gain"], abs=1)


def test_truth_and_prediction():
    r = {"label": "candidate", "gain": 1000.0, "gain0": 900.0}
    assert truth(r) and predicted(r, 0.1) and not predicted(r, 0.2)
    assert not truth({"label": "candidate", "gain": 1000.0, "gain0": 960.0})
    assert not predicted({"label": "code_disagreement", "gain": 1000.0, "gain0": 0.0}, 0.1)
