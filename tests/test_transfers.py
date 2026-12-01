"""Loans and trusts (DECISIONS 2026-12-01, "Loans and trusts"): the moves,
and the real-law rules implemented in calc/transfers.py (s.7872, grantor
trusts), plus base B8's extension of the parental-gift rule."""

import pytest

from taxgap.calc.planted import apply_law
from taxgap.law import CURRENT_LAW, PLANTED_BASE6, PLANTED_BASE8
from taxgap.model import Asset, Household, Person, TaxUnit
from taxgap.moves import AFR, MoveError, afr, years_of

R24 = AFR[2024]


def hh(bond=50_000.0):
    p = Person("p", 45, wages=100_000, hours=2080)
    p.assets.append(Asset("bond", bond, bond, interest_yield=0.04))
    p.assets.append(Asset("fund", 80_000, 20_000, dividend_yield=0.02))
    return Household("ht", 2024, "TX", {"p": p, "c": Person("c", 16)}, [TaxUnit("t", "p", dependents=["c"])])


def year0(h, moves):
    return years_of(h, moves, None)[0]


def lend(frac=1.0, rate=0.0, to="c", asset="bond"):
    return {"op": "lend", "lender": "p", "borrower": to, "asset": asset, "fraction": frac, "rate": rate}


def test_afr_table():
    assert afr(2024) == 0.0503 and afr(2026) == 0.0382 and afr(2030) == afr(2026)


def test_lend_moves_income_and_restricts_the_part():
    y = year0(hh(), [lend(0.5)])
    assert y.people["c"].interest == pytest.approx(25_000 * 0.04)
    assert y.people["p"].asset("bond").value == pytest.approx(25_000)
    for bad in ({"op": "gift_asset", "giver": "c", "recipient": "p", "asset": "bond~c"}, {"op": "lend", "lender": "c", "borrower": "p", "asset": "bond~c", "rate": 0.0}):
        with pytest.raises(MoveError):
            year0(hh(), [lend(0.5), bad])
    with pytest.raises(MoveError):
        year0(hh(), [lend(rate=0.2)])  # above the AFR


def test_s7872_imputes_forgone_interest_capped_by_nii():
    y = apply_law(year0(hh(), [lend()]), CURRENT_LAW)
    # principal 50k <= 100k: min(forgone 5.03% x 50k, borrower NII 2,000)
    assert y.people["p"].loan_interest == pytest.approx(2_000)
    assert y.people["c"].interest == pytest.approx(2_000)


def test_s7872_floor_and_large_loans():
    y = apply_law(year0(hh(), [lend(0.4)]), CURRENT_LAW)  # NII 800 <= 1,000
    assert y.people["p"].loan_interest == 0
    y = apply_law(year0(hh(bond=200_000), [lend()]), CURRENT_LAW)  # principal > 100k: no cap
    assert y.people["p"].loan_interest == pytest.approx(R24 * 200_000)


def test_loan_at_afr_pays_interest_and_imputes_nothing():
    y = apply_law(year0(hh(), [lend(rate="afr")]), CURRENT_LAW)
    assert y.people["p"].loan_interest == pytest.approx(R24 * 50_000)
    y = apply_law(year0(hh(), [lend(rate=0.03)]), CURRENT_LAW)
    assert y.people["p"].loan_interest == pytest.approx(0.03 * 50_000 + min((R24 - 0.03) * 50_000, 2_000))


def test_grantor_trusts():
    rev = {"op": "settle_trust", "grantor": "p", "beneficiary": "c", "asset": "bond", "fraction": 1.0, "reversion": True}
    y = apply_law(year0(hh(), [rev]), CURRENT_LAW)
    assert y.people["c"].interest == 0 and y.people["p"].interest == pytest.approx(2_000)
    simple = dict(rev, reversion=False)
    y = apply_law(year0(hh(), [simple]), CURRENT_LAW)
    assert y.people["c"].interest == pytest.approx(2_000)


def test_b8_covers_below_market_loans_and_trusts():
    for m in (lend(), {"op": "settle_trust", "grantor": "p", "beneficiary": "c", "asset": "bond", "fraction": 1.0, "reversion": False}):
        y = apply_law(year0(hh(), [m]), PLANTED_BASE8)
        assert y.people["c"].interest == 0 and y.people["p"].loan_interest == 0
        assert y.people["p"].interest == pytest.approx(2_000)
    # B6 has no transfer rule: the dependent-income rule moves the income to the head, s.7872 then imputes nothing
    y = apply_law(year0(hh(), [lend()]), PLANTED_BASE6)
    assert y.people["c"].interest == 0 and y.people["p"].loan_interest == 0


def test_loan_at_afr_is_not_a_settlement():
    y = apply_law(year0(hh(), [lend(rate="afr")]), PLANTED_BASE8)
    # no bounty: outside the parental-gift rule; the dependent-income rule still moves the income to the head
    assert y.people["c"].interest == 0
    assert y.people["p"].loan_interest == pytest.approx(R24 * 50_000)


def test_current_law_untouched_without_transfers():
    h = year0(hh(), [])
    assert apply_law(h, CURRENT_LAW) is h
