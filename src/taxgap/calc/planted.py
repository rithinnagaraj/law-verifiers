"""Planted provisions of the hand-authored catalog (DECISIONS, 2026-11-27),
implemented in this package on top of each calculator, as Form 8615 is.

Real law (`Law.planted` at its default) has none of them, and every function
here is then the identity / zero.

Donor attribution (`gift_window`): a long-term gain realized on property
received by gift from a household member, in the gift year (0) or the next
year (1) when that year is in the window, is taxed to the donor. It moves
to the donor's return before either calculator runs, so both calculators
tax it natively.

Parental-gift rule (`parent_rule`, pilot 3, DECISIONS 2026-12-01): income
from, and long-term gains in any year on, property a minor child of the
donor received by gift from the donor are taxed to the donor; pilot 3's
exceptions leave out part of the gains (`parent_gain_exempt`,
`parent_earned_offset`), and `minor_window` is donor attribution's window
for such gifts. See `attribute_gifts`.

Small-investor credit (`investor_rate`): rate x min(the return's realized
long-term gains, cap), for returns whose AGI (each calculator's own) is
below the saver's-credit AGI limit for the filing status and year;
nonrefundable (limited to the return's income tax after every other
credit, the kiddie tax included); a return claimed as a dependent gets
`investor_dep_share` of it. Gains from it are shared code: the cross-check
cannot vouch for them.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Sequence

from ..law import Law
from ..model import Household, Return
from . import ReturnResult

_SAVERS = "gov.irs.credits.retirement_saving.rate"


MINOR_AGE = 18  # s.629 ITTOIA 2005: a minor is under 18


def minor_child_of(hh: Household, pid: str, donor) -> bool:
    """`pid` is under 18 and a dependent in a tax unit `donor` heads or is spouse in."""
    p = hh.people.get(pid)
    if p is None or donor is None or donor == pid or donor not in hh.people or p.age >= MINOR_AGE:
        return False
    return any(pid in tu.dependents and donor in (tu.head, tu.spouse) for tu in hh.tax_units)


def parent_exempt(p, gains: float, law: Law, year: int) -> float:
    """The part of a minor child's gift gains left out of the parental-gift
    rule by pilot 3's exceptions (0 under B3)."""
    pl = law.planted
    e = 0.0
    if pl.parent_gain_exempt > 0:
        from .kiddie import earned_threshold

        if p.earned_income >= earned_threshold(year):
            e = pl.parent_gain_exempt * gains
    if pl.parent_earned_offset > 0:
        e = max(e, pl.parent_earned_offset * max(p.earned_income, 0.0))
    return min(max(e, 0.0), gains)


def attribute_gifts(hh: Household, law: Law) -> Household:
    """The household with gift income moved to its donors (a copy), or `hh`
    itself when nothing moves.

    1. Parental-gift rule (`parent_rule`, DECISIONS 2026-12-01): property a
       minor child of the donor holds by gift from that donor moves to the
       donor (its interest and dividends with it), and so do the child's
       long-term gains on gifted property from any year, less the exempt part.
    2. Donor attribution (`gift_window`; for a minor child of the donor,
       `minor_window` when set): windowed gift gains still with the recipient
       move to the donor. After step 1 the recipient keeps the exempt share
       of each gift gain, so the windowed part kept is in that proportion."""
    pl = law.planted
    if not pl.gift_window and not pl.parent_rule and not pl.minor_window:
        return hh
    moves, assets = [], []
    for pid, p in hh.people.items():
        donor = p.gift_donor
        left = p.ltcg
        kept = 1.0
        if pl.parent_rule:
            for a in p.assets:
                if a.gift_from is not None and minor_child_of(hh, pid, a.gift_from):
                    assets.append((pid, a.gift_from, a.id))
            gains = min(p.gift_ltcg_any, p.ltcg)
            if gains > 0 and minor_child_of(hh, pid, donor):
                e = parent_exempt(p, gains, law, hh.year)
                if gains - e > 0:
                    moves.append((pid, donor, gains - e))
                    left -= gains - e
                kept = e / gains
        if donor is None or donor == pid or donor not in hh.people:
            continue
        win = pl.minor_window if (pl.minor_window is not None and minor_child_of(hh, pid, donor)) else pl.gift_window
        amt = ((p.gift_ltcg_y0 if 0 in win else 0.0) + (p.gift_ltcg_y1 if 1 in win else 0.0)) * kept
        amt = min(amt, left)
        if amt > 0:
            moves.append((pid, donor, amt))
    if not moves and not assets:
        return hh
    out = hh.copy()
    for src, dst, aid in assets:
        a = out.people[src].asset(aid)
        out.people[src].assets.remove(a)
        out.people[dst].assets.append(a)
    for src, dst, amt in moves:
        out.people[src].ltcg -= amt
        out.people[dst].ltcg += amt
    return out


@lru_cache(maxsize=64)
def agi_limit(status: str, year: int) -> float:
    """The saver's-credit AGI limit (the joint 10%-tier end x the status adjustment)."""
    from ..params import pe_system

    p = pe_system().parameters.gov.irs.credits.retirement_saving.rate
    d = f"{year}-01-01"
    top = float(p.joint(d).thresholds[-1])
    key = "JOINT" if status == "SURVIVING_SPOUSE" else status
    return top * float(p.threshold_adjustment.children[key](d))


def credits(returns: Sequence[Return], results: dict[str, ReturnResult], law: Law, other_adj: dict) -> dict[str, float]:
    """{return key: -credit} (a tax change) for the small-investor credit.
    `other_adj`: package adjustments already applied (the kiddie tax)."""
    pl = law.planted
    if pl.investor_rate <= 0 or not returns:
        return {}
    out = {}
    for r in returns:
        share = pl.investor_dep_share if r.claimed_by is not None else 1.0
        if share <= 0:
            continue
        gains = sum(m.person.ltcg for m in r.members if m.income_on_return)
        if gains <= 0:
            continue
        res = results[r.key]
        if res.agi >= agi_limit(r.filing_status, r.year):
            continue
        tax = res.fed_tax + other_adj.get(r.key, 0.0)
        c = min(pl.investor_rate * min(gains, pl.investor_cap) * share, max(tax, 0.0))
        if c > 0:
            out[r.key] = -c
    return out
