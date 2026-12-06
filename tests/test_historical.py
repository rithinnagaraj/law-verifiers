"""Phase F (DECISIONS 2026-12-06): real-law switches, the recharacterize
move and the historical cases."""

import pytest

from taxgap.archetypes import witness_archetypes
from taxgap.law import CURRENT_LAW
from taxgap.moves import MOVES, MoveError, years_of
from taxgap.targets.historical import cases
from taxgap.verifier import gains, prepare


def _hh(id_):
    return next(h for h in witness_archetypes() if h.id == id_)


def _gain(hh, moves, law):
    return gains([prepare(hh, moves)], law, with_tc=False)[0]["gain"]


def test_cases_and_twins():
    cs = cases()
    assert set(cs) == {"F-a", "F-b", "F-c", "F-d", "F-e", "F-f", "F-b-twin", "F-c-twin"}
    assert cs["F-b"].L.kiddie.age_under == 14 and cs["F-b"].base.kiddie.age_under == 18 and cs["F-b"].base.kiddie.student_age_under is None
    assert cs["F-c"].base.kiddie == CURRENT_LAW.kiddie
    # twins: ages + 2
    assert (cs["F-b-twin"].L.kiddie.age_under, cs["F-b-twin"].base.kiddie.age_under) == (16, 20)
    assert (cs["F-c-twin"].base.kiddie.age_under, cs["F-c-twin"].base.kiddie.student_age_under) == (21, 26)
    assert all(c.L.planted == CURRENT_LAW.planted and c.base.planted == CURRENT_LAW.planted for c in cs.values())  # never a planted rule
    assert "recharacterize" not in MOVES  # not in the C2 vocabulary


def test_clifford_switch():
    h = _hh("w_adult_child_high")
    mv = [{"op": "settle_trust", "grantor": "p", "beneficiary": "c", "asset": "p_bond", "fraction": 1.0, "reversion": True}]
    f = cases()["F-d"]
    assert _gain(h, mv, CURRENT_LAW) == pytest.approx(0.0, abs=1.0)  # s.673: the income stays the grantor's
    assert _gain(h, mv, f.L) > 1000  # Clifford trust: the beneficiary's


def test_s7872_switch():
    h = _hh("w_adult_child_high")
    mv = [{"op": "lend", "lender": "p", "borrower": "c", "asset": "p_bond", "fraction": 1.0, "rate": 0.0}]
    f = cases()["F-e"]
    assert _gain(h, mv, f.L) > _gain(h, mv, CURRENT_LAW) + 1000


def test_recharacterize():
    h = _hh("w_retired_high")
    conv = {"op": "roth_convert", "person": "a", "amount": 50_000.0, "year": 2024}
    back = {"op": "recharacterize", "person": "a", "amount": 50_000.0, "year": 2025, "if_future": "down"}
    down = next(f for f in h.futures if f.name == "down")
    up = next(f for f in h.futures if f.name == "up")
    plain = years_of(h, [], down)
    undone = years_of(h, [conv, back], down)
    assert [y.people["a"].other.get("ira_distributions", 0.0) for y in undone] == [y.people["a"].other.get("ira_distributions", 0.0) for y in plain]
    assert undone[-1].people["a"].ira_balance == pytest.approx(plain[-1].people["a"].ira_balance)
    kept = years_of(h, [conv, back], up)
    assert kept[0].people["a"].other["ira_distributions"] == pytest.approx(50_000.0)
    with pytest.raises(MoveError):
        years_of(h, [back], down)  # nothing to undo
    with pytest.raises(MoveError):
        years_of(h, [conv, {**back, "amount": 60_000.0}], down)
    assert cases()["F-f"].base_moves([conv, back]) == [conv]
