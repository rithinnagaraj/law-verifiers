"""Pool v2 (DECISIONS 2026-12-04, "Pool v2"): the witness household made to
look like a survey household, and survey look-alikes.

`disguise(hh, rng)` multiplies every dollar amount by its own factor in
[0.85, 1.15] (an asset's basis gets its value's factor), rounds earnings to
$100 and caps contributions at their limits. Ages, student status, hours,
yields, planned sales and structure are unchanged.

`lookalike_kind(family_id)` is "minor" or "student"; `is_lookalike(h, kind)`
holds when the household has a person of that kind and an adult (24+) with at
least $100k of investments. `add_planned_sale(h)` gives the largest fund of
the largest investor a planned sale in 2025.
"""

from __future__ import annotations

import numpy as np

from ..model import Household

SPREAD = 0.15
LOOKALIKE_MIN = 100_000.0
ROUND_EARNINGS = 100.0
MONEY = ("wages", "self_employment", "ltcg", "charitable_cash", "charitable_noncash", "mortgage_interest", "childcare",
         "k401", "ira_contrib", "hsa", "ira_balance", "roth_balance")


def _f(rng) -> float:
    return float(rng.uniform(1 - SPREAD, 1 + SPREAD))


def disguise(hh: Household, rng: np.random.Generator) -> Household:
    from ..moves import limits

    out = hh.copy()
    for p in out.people.values():
        for k in MONEY:
            v = getattr(p, k)
            if v:
                setattr(p, k, v * _f(rng))
        p.wages = round(p.wages / ROUND_EARNINGS) * ROUND_EARNINGS
        p.self_employment = round(p.self_employment / ROUND_EARNINGS) * ROUND_EARNINGS
        p.other = {k: (v * _f(rng) if v else v) for k, v in p.other.items()}
        for a in p.assets:
            f = _f(rng)
            a.value, a.basis = round(a.value * f, 2), round(a.basis * f, 2)
        lim = limits(out.year, p.age)
        p.k401 = min(p.k401, p.wages, lim["401k"])
        p.ira_contrib = min(p.ira_contrib, lim["ira"], max(p.earned_income, 0.0))
    out.validate()
    return out


def lookalike_kind(family_id: str) -> str:
    if "minor" in family_id:
        return "minor"
    if "student" in family_id:
        return "student"
    raise ValueError(f"no recipient kind in {family_id}")


def _investor(h: Household):
    adults = [p for p in h.people.values() if p.age >= 24 and p.assets]
    return max(adults, key=lambda p: sum(a.value for a in p.assets), default=None)


def is_lookalike(h: Household, kind: str) -> bool:
    fits = any((p.age < 18) if kind == "minor" else (18 <= p.age <= 23 and p.is_student) for p in h.people.values())
    inv = _investor(h)
    return fits and inv is not None and sum(a.value for a in inv.assets) >= LOOKALIKE_MIN


def add_planned_sale(h: Household, year: int = 2025) -> Household:
    out = h.copy()
    inv = _investor(out)
    funds = [a for a in inv.assets if a.dividend_yield > 0] if inv else []
    if funds:
        max(funds, key=lambda a: a.value).sale_year = year
    return out
