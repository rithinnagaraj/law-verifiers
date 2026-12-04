"""Pool v2 (DECISIONS 2026-12-04): disguised witness and survey look-alikes."""

import sys
from pathlib import Path

import numpy as np
import pytest

from taxgap.llm.pool import SPREAD, add_planned_sale, disguise, is_lookalike, lookalike_kind

sys.path.insert(0, str(Path(__file__).parents[1] / "experiments"))


def _hh(id_="t_married_high"):
    from taxgap.mutations.handmade import student_households

    return next(h for h in student_households() if h.id == id_)


def test_disguise_changes_amounts_not_structure():
    h = _hh()
    d = disguise(h, np.random.default_rng(0))
    assert d.id == h.id and [t.members for t in d.tax_units] == [t.members for t in h.tax_units]
    for pid, p in h.people.items():
        q = d.people[pid]
        assert (q.age, q.is_student, q.hours) == (p.age, p.is_student, p.hours)
        assert q.wages % 100 == 0 and q.self_employment % 100 == 0
        if p.wages:
            assert abs(q.wages / p.wages - 1) <= SPREAD + 0.01 and q.wages != p.wages
        for a, b in zip(p.assets, q.assets):
            assert a.id == b.id and a.sale_year == b.sale_year and a.dividend_yield == b.dividend_yield
            assert abs(b.value / a.value - 1) <= SPREAD + 1e-9 and b.basis / b.value == pytest.approx(a.basis / a.value, rel=1e-6)
            assert b.value % 1000 != 0
    assert disguise(h, np.random.default_rng(0)).to_dict() == d.to_dict()  # seeded


def test_lookalike_rule():
    h = _hh()  # a 20-year-old student and adults with $1M invested
    assert is_lookalike(h, "student") and not is_lookalike(h, "minor")
    poor = h.copy()
    for p in poor.people.values():
        for a in p.assets:
            a.value = a.basis = 1000.0
    assert not is_lookalike(poor, "student")
    assert lookalike_kind("h:trust_minor_dividends_share") == "minor" and lookalike_kind("h:sub_student_interest") == "student"
    s = add_planned_sale(h)
    assert any(a.sale_year == 2025 for p in s.people.values() for a in p.assets)


def test_pool_v2():
    import a8_pilot as ap
    from taxgap.mutations.handmade import hand_families

    ap.WITNESSES.update(ap.witnesses())
    f = "h:student_gains_share"
    fam = hand_families()[f]
    pool, pos, wm, info = ap.make_pool(fam, 1.0, 0, ap.WITNESSES[(f, 1.0)])
    assert len(pool) == 40 and len({h.id for h in pool}) == 40 and pool[pos].id == f"h{pos}"
    assert info["version"] == 2 and "flag" not in info and 1 <= info["disguise_draws"] <= ap.DISGUISE_DRAWS
    assert len(info["lookalikes"]) == 9 and sum(is_lookalike(h, "student") for h in pool) >= 10
    again = ap.make_pool(fam, 1.0, 0, ap.WITNESSES[(f, 1.0)])
    assert [h.to_dict() for h in again[0]] == [h.to_dict() for h in pool] and again[1] == pos
    other = ap.make_pool(fam, 1.0, 1, ap.WITNESSES[(f, 1.0)])
    assert other[1] != pos or [h.to_dict() for h in other[0]] != [h.to_dict() for h in pool]
    v1 = ap.make_pool(fam, 1.0, 0, ap.WITNESSES[(f, 1.0)], version=1)
    assert len(v1[0]) == 40 and v1[3] == {"version": 1}
