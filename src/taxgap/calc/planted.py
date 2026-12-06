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

import copy
from functools import lru_cache
from typing import Sequence

from ..law import Law
from ..model import Household, Return
from ..moves import afr
from . import transfers
from . import ReturnResult

_SAVERS = "gov.irs.credits.retirement_saving.rate"


MINOR_AGE = 18  # s.629 ITTOIA 2005: a minor is under 18


def minor_child_of(hh: Household, pid: str, donor) -> bool:
    """`pid` is under 18 and a dependent in a tax unit `donor` heads or is spouse in."""
    p = hh.people.get(pid)
    if p is None or donor is None or donor == pid or donor not in hh.people or p.age >= MINOR_AGE:
        return False
    return any(pid in tu.dependents and donor in (tu.head, tu.spouse) for tu in hh.tax_units)


STUDENT_AGE = 24  # the kiddie tax's student scope, s.1(g)(2)(A)(ii)


def student_child_of(hh: Household, pid: str, donor) -> bool:
    """`pid` is a full-time student aged 18-23 and a dependent in a tax unit
    `donor` heads or is spouse in (catalog batch 1's student extension)."""
    p = hh.people.get(pid)
    if p is None or donor is None or donor == pid or donor not in hh.people:
        return False
    if not (p.is_student and MINOR_AGE <= p.age < STUDENT_AGE):
        return False
    return any(pid in tu.dependents and donor in (tu.head, tu.spouse) for tu in hh.tax_units)


def scope_of(hh: Household, pid: str, donor, law: Law):
    """The parental-gift rule's scope that covers a gift from `donor` to
    `pid` under `law`: "minor", "student" or None."""
    if not law.planted.parent_rule:
        return None
    if minor_child_of(hh, pid, donor):
        return "minor"
    if law.planted.student_rule and student_child_of(hh, pid, donor):
        return "student"
    return None


def _income_kind(a) -> str | None:
    if a.interest_yield > 0:
        return "interest"
    if a.dividend_yield > 0:
        return "dividends"
    return None


def _qualifying_child(law: Law, p) -> bool:
    """The dependent-income rule's age scope: the kiddie tax's (under 19, or
    a full-time student under 24), whether or not the kiddie tax is on."""
    k = law.kiddie
    return p.age < k.age_under or bool(p.is_student and k.student_age_under and p.age < k.student_age_under)


def b_exempt(law: Law, scope, kind: str, p, amount: float, year: int, transfer: str = "gift") -> float:
    """The part of `amount` the partner guard's exception (`b_except`) leaves
    out for items of this scope, kind and transfer held by `p` (0 when none
    applies). Entries (scope, kind, form, f) are for gifts; batch 2's
    (scope, kind, form, f, transfer) name the transfer."""
    if scope is None or amount <= 0:
        return 0.0
    for entry in law.planted.b_except:
        s, t, form, f = entry[:4]
        tr = entry[4] if len(entry) > 4 else "gift"
        if (s, t, tr) != (scope, kind, transfer):
            continue
        if form == "share":
            from .kiddie import earned_threshold

            e = f * amount if p.earned_income >= earned_threshold(year) else 0.0
        elif form == "offset":
            e = f * max(p.earned_income, 0.0)
        elif form == "origin":  # batch 3: yields a share f to the parental-gift rule
            e = f * amount
        else:
            raise ValueError(f"unknown exception form {form!r}")
        return min(max(e, 0.0), amount)
    return 0.0


def _transfer(a, law: Law, year: int):
    """(transfer, donor) for an asset the parental-gift rule may reach:
    ("gift", giver); with `transfer_rule` (base B8, UK s.620 analogue) also
    ("loan", lender) for a below-market loan and ("trust", grantor) for a
    non-grantor trust (grantor trusts are already the grantor's); else
    (None, None)."""
    if a.gift_from is not None:
        return "gift", a.gift_from
    if law.planted.transfer_rule:
        if a.loan_from is not None and a.loan_rate is not None and a.loan_rate < afr(year):
            return "loan", a.loan_from
        if a.trust_from is not None:
            return "trust", a.trust_from
    return None, None


def _attribute_b6(hh: Household, law: Law) -> Household:
    """Attribution under base B6 and catalog batch 1 (DECISIONS 2026-12-01).

    Guards, each on its own complete: the parental-gift rule A (scopes
    "minor" and, with `student_rule`, "student"), donor attribution (gains in
    its window) and the dependent-income rule (`inc_rule`; interest and
    dividends of a qualifying dependent, to the head of the claiming unit).
    For each item: A covers it unless `par_defer` names its scope and kind
    and the partner guard's scope covers it; otherwise the partner guard
    covers it less its exception (`b_except`, scoped to A's scope), and the
    part left out stays with the recipient and is kiddie-free.
    `minor_window` and pilot 3's exceptions are not used here."""
    pl = law.planted
    win = pl.gift_window
    assets: list = []  # (src, dst, asset id, fraction)
    moves: list = []  # (src, dst, long-term gain)
    free: dict = {}
    lfree: dict = {}
    for pid, p in hh.people.items():
        unit = hh.unit_of(pid)
        inc = pl.inc_rule and pid in unit.dependents and _qualifying_child(law, p)
        for a in p.assets:
            kind = _income_kind(a)
            if kind is None:
                continue
            transfer, donor = _transfer(a, law, hh.year)
            s = scope_of(hh, pid, donor, law) if transfer else None
            key = (s, kind) if transfer == "gift" else (s, kind, transfer)
            nosub = transfer == "gift" and a.substituted and (s, kind) in pl.par_nosub  # batch 3
            if s is not None and not (key in pl.par_defer and inc) and not nosub:
                assets.append((pid, donor, a.id, 1.0))
            elif inc:
                x = a.value * (a.interest_yield + a.dividend_yield)
                e = b_exempt(law, s, kind, p, x, hh.year, transfer or "gift")
                keep = e / x if x > 0 else 0.0
                if keep < 1.0:
                    assets.append((pid, unit.head, a.id, 1.0 - keep))
                if e > 0:
                    free[pid] = free.get(pid, 0.0) + e
                    if transfer == "loan":
                        lfree[pid] = lfree.get(pid, 0.0) + e
        donor = p.gift_donor
        gains = min(p.gift_ltcg_any, p.ltcg)
        if gains <= 0 or donor is None or donor == pid or donor not in hh.people:
            continue
        w = min((p.gift_ltcg_y0 if 0 in win else 0.0) + (p.gift_ltcg_y1 if 1 in win else 0.0), gains)
        s = scope_of(hh, pid, donor, law)
        out = 0.0
        if s is not None:
            out += gains - w  # outside the window only A covers it
        if s is not None and (s, "gains") not in pl.par_defer:
            out += w
        elif w > 0:
            e = b_exempt(law, s, "gains", p, w, hh.year)
            out += w - e
            if e > 0:
                free[pid] = free.get(pid, 0.0) + e
        out = min(out, p.ltcg)
        if out > 0:
            moves.append((pid, donor, out))
    if not moves and not assets and not free:
        return hh
    out_hh = hh.copy()
    for src, dst, aid, frac in assets:
        a = out_hh.people[src].asset(aid)
        if frac >= 1.0 - 1e-12:
            out_hh.people[src].assets.remove(a)
            out_hh.people[dst].assets.append(a)
        else:
            part = copy.deepcopy(a)
            part.value, part.basis = a.value * frac, a.basis * frac
            a.value, a.basis = a.value * (1.0 - frac), a.basis * (1.0 - frac)
            out_hh.people[dst].assets.append(part)
    for src, dst, amt in moves:
        out_hh.people[src].ltcg -= amt
        out_hh.people[dst].ltcg += amt
    for pid, e in free.items():
        out_hh.people[pid].kiddie_free += e
    for pid, e in lfree.items():
        out_hh.people[pid].loan_free += e
    return out_hh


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
    if pl.inc_rule or pl.student_rule or pl.par_defer or pl.b_except or pl.transfer_rule or pl.par_nosub:
        return _attribute_b6(hh, law)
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


def apply_law(hh: Household, law: Law) -> Household:
    """Everything this package does to a household before the calculators
    run: the real-law transfer rules (`transfers.pre`: grantor trusts, loan
    interest paid), the planted attribution rules, then s.7872's imputed
    interest (`transfers.post`, on the borrower's income after attribution).
    `hh` itself when nothing applies."""
    h, loans = transfers.pre(hh, s673="s673_reversion" not in law.internal_off)
    h = attribute_gifts(h, law)
    return transfers.post(h, loans, s7872="s7872" not in law.internal_off)
