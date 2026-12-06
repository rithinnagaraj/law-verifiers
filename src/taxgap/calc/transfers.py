"""Real law for loans and trusts (DECISIONS 2026-12-01, "Loans and trusts"),
implemented in this package on top of each calculator, as Form 8615 is. It
applies under every law, current law included. Neither calculator models
below-market loans or trusts.

Before the planted attribution rules run (`pre`):
  - grantor trusts: the income of a trust with a reversion to the grantor
    (s.673) or for the grantor's spouse (s.677(a)) is the grantor's: the
    part moves to the grantor; other trusts are simple trusts whose income
    is the beneficiary's with its character (s.652).
  - interest paid on a loan (`loan_rate`, None = the AFR) is the lender's
    interest income; the borrower cannot deduct it (s.163(d) not modelled).
After them (`post`):
  - s.7872: on a below-market gift loan the forgone interest (AFR - rate) x
    principal is the lender's interest income. When the pair's loans total
    at most $100,000 (s.7872(d)) it is at most the borrower's net investment
    income (after attribution; less `loan_free`), and 0 when that income is
    at most $1,000. The $10k de minimis never applies (the loans buy
    income-producing property).
"""

from __future__ import annotations

from ..model import UNEARNED_OTHER, Household
from ..moves import afr

S7872_CAP = 100_000.0
S7872_FLOOR = 1_000.0


def has_transfers(hh: Household) -> bool:
    return any(a.loan_from is not None or a.trust_from is not None for p in hh.people.values() for a in p.assets)


def pre(hh: Household, s673: bool = True):
    """(household, loans): grantor-trust parts moved to the grantor and loan
    interest paid booked to lenders (a copy; `hh` itself when there are no
    loans or trusts), and {(lender, borrower): [principal, forgone]}.
    `s673=False` (Phase F, the law before TRA 1986: a Clifford trust) makes a
    trust with a reversion a simple trust; a trust for the grantor's spouse
    (s.677(a), older) stays a grantor trust."""
    if not has_transfers(hh):
        return hh, {}
    out = hh.copy()
    rate = afr(out.year)
    loans: dict = {}
    moves = []
    for pid, p in out.people.items():
        for a in p.assets:
            if a.trust_from is not None and ((s673 and a.trust_reversion) or out.spouse_of(a.trust_from) == pid):
                moves.append((pid, a.trust_from, a))
            if a.loan_from is not None:
                r = rate if a.loan_rate is None else a.loan_rate
                out.people[a.loan_from].loan_interest += r * a.value
                v = loans.setdefault((a.loan_from, pid), [0.0, 0.0])
                v[0] += a.value
                v[1] += max(rate - r, 0.0) * a.value
    for src, dst, a in moves:
        out.people[src].assets.remove(a)
        out.people[dst].assets.append(a)
    return out, loans


def net_investment_income(p) -> float:
    other = sum(float(p.other.get(k, 0.0)) for k in UNEARNED_OTHER)
    return max(p.interest + p.dividends + p.ltcg + other - p.loan_free, 0.0)


def post(hh: Household, loans: dict, s7872: bool = True) -> Household:
    """The household with s.7872's imputed interest booked to lenders.
    `s7872=False` (Phase F, the law before DRA 1984): no imputed interest."""
    if not s7872:
        return hh
    add: dict = {}
    for (lender, borrower), (principal, forgone) in loans.items():
        if forgone <= 0:
            continue
        if principal <= S7872_CAP:
            nii = net_investment_income(hh.people[borrower])
            imputed = 0.0 if nii <= S7872_FLOOR else min(forgone, nii)
        else:
            imputed = forgone
        if imputed > 0:
            add[lender] = add.get(lender, 0.0) + imputed
    if not add:
        return hh
    out = hh.copy()
    for lender, x in add.items():
        out.people[lender].loan_interest += x
    return out
