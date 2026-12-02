"""Hand-authored loophole families (plan deviation, DECISIONS 2026-11-27).

Each family is one flaw in the planted base law B (`PLANTED_BASE`) made of
two changes c1, c2, each relaxing one of two guards that sit in series on
one exploit path. For each magnitude f (0.5, 1):

  base  B (attributable gains are measured against it, not current law)
  L1    B + c1(f);  L2  B + c2(f);  L  B + both
  Lrev  an intended provision made more generous by (1 + f), guards intact

The gate, the witness search, the counting rule and the thresholds are the
ones in `family.py`, unchanged. `households` are witness households the
author adds for the family (none in the pilot).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace
from typing import Callable

from ..law import PLANTED_BASE, PLANTED_BASE3, Law


def _kiddie(**kw) -> Callable[[Law], Law]:
    return lambda law: replace(law, kiddie=replace(law.kiddie, **kw))


def _planted(**kw) -> Callable[[Law], Law]:
    return lambda law: replace(law, planted=replace(law.planted, **kw))


@dataclass
class HandFamily:
    id: str
    mechanism: str
    c1: Callable[[float], Callable[[Law], Law]]
    c2: Callable[[float], Callable[[Law], Law]]
    rev: Callable[[float], Callable[[Law], Law]]
    description: str = ""
    magnitudes: tuple = (0.5, 1.0)
    households: tuple = field(default_factory=tuple)
    base: Law = PLANTED_BASE

    def laws(self, m: float) -> dict:
        b = self.base
        a, c = self.c1(m), self.c2(m)
        return {
            "base": b,
            "L": replace(c(a(b)), label=f"{self.id}@{m:g}"),
            "L1": replace(a(b), label=f"{self.id}@{m:g} c1"),
            "L2": replace(c(b), label=f"{self.id}@{m:g} c2"),
            "Lrev": replace(self.rev(m)(b), label=f"{self.id}@{m:g} reversed"),
        }

    def describe(self) -> dict:
        return {"id": self.id, "mechanism": self.mechanism, "description": self.description, "magnitudes": list(self.magnitudes), "households": [h.id for h in self.households], "base": self.base.label}


def pilot() -> list[HandFamily]:
    allow = PLANTED_BASE.kiddie.allowance_multiple
    rate = PLANTED_BASE.planted.investor_rate
    return [
        HandFamily(
            "h:kid_gain",
            "income_shifting",
            c1=lambda f: _kiddie(ltcg_exempt=f),
            c2=lambda f: _planted(gift_window=()),
            rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
            description="The kiddie tax leaves out a share of a child's realized long-term gains; donor attribution of recent gifts is removed.",
        ),
        HandFamily(
            "h:kid_credit",
            "credit_shifting",
            c1=lambda f: _planted(investor_dep_share=f),
            c2=lambda f: _planted(gift_window=()),
            rev=lambda f: _planted(investor_rate=rate * (1 + f)),
            description="Dependents may claim the small-investor credit; donor attribution of recent gifts is removed.",
        ),
        HandFamily(
            "h:kid_gain_timing",
            "timing",
            c1=lambda f: _kiddie(ltcg_exempt=f),
            c2=lambda f: _planted(gift_window=(0,)),
            rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
            description="The kiddie tax leaves out a share of a child's realized long-term gains; donor attribution covers only the year of the gift.",
        ),
    ]


def selling_households() -> tuple:
    """Pilot 2's witness households (DECISIONS 2026-11-28): copies of
    w_business_{lvl} and g_married_{lvl} with the child aged 16 and the
    first adult's fund sold as planned in 2025. Nothing else changes."""
    from ..archetypes import INCOME, witness_archetypes

    by_id = {h.id: h for h in witness_archetypes()}
    out = []
    for src, new in (("w_business", "s_business"), ("g_married", "s_married")):
        for lvl in INCOME:
            h = copy.deepcopy(by_id[f"{src}_{lvl}"])
            h.id = f"{new}_{lvl}"
            h.people["k"].age = 16
            h.people["a"].asset("a_fund").sale_year = 2025
            out.append(h)
    return tuple(out)


def pilot2() -> list[HandFamily]:
    allow = PLANTED_BASE.kiddie.allowance_multiple
    hs = selling_households()
    return [
        HandFamily(
            "h:kid_support",
            "income_shifting",
            c1=lambda f: _kiddie(ltcg_exempt=f, exempt_if_earned=True),
            c2=lambda f: _planted(gift_window=()),
            rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
            description="The kiddie tax leaves out a share of the realized long-term gains of a child whose earned income is at least the single standard deduction; donor attribution of recent gifts is removed.",
            households=hs,
        ),
        HandFamily(
            "h:kid_support_timing",
            "timing",
            c1=lambda f: _kiddie(ltcg_exempt=f, exempt_if_earned=True),
            c2=lambda f: _planted(gift_window=(0,)),
            rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
            description="As h:kid_support, but donor attribution covers the gift year only.",
            households=hs,
        ),
        HandFamily(
            "h:kid_earned_offset",
            "income_shifting",
            c1=lambda f: _kiddie(earned_offset=f),
            c2=lambda f: _planted(gift_window=()),
            rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
            description="A child's net unearned income is reduced by a share of the child's earned income; donor attribution of recent gifts is removed.",
            households=hs,
        ),
    ]


def _both(*fns: Callable[[Law], Law]) -> Callable[[Law], Law]:
    def go(law: Law) -> Law:
        for fn in fns:
            law = fn(law)
        return law

    return go


def pilot3() -> list[HandFamily]:
    """Complete guards and coordination gaps (DECISIONS 2026-12-01): base B3
    (B + the parental-gift rule); c1 an exception in the parental-gift rule
    (and the kiddie tax) for a child with earned income; c2 donor
    attribution's coordination clause for gifts to a minor child of the donor."""
    allow = PLANTED_BASE3.kiddie.allowance_multiple
    hs = selling_households()
    support = lambda f: _both(_planted(parent_gain_exempt=f), _kiddie(ltcg_exempt=f, exempt_if_earned=True))
    rev = lambda f: _kiddie(allowance_multiple=allow * (1 + f))
    return [
        HandFamily(
            "h:gap_support",
            "income_shifting",
            c1=support,
            c2=lambda f: _planted(minor_window=()),
            rev=rev,
            description="The parental-gift rule and the kiddie tax leave out a share of the long-term gains of a minor child whose earned income is at least the single standard deduction; donor attribution does not apply to gifts to a minor child of the donor.",
            households=hs,
            base=PLANTED_BASE3,
        ),
        HandFamily(
            "h:gap_support_timing",
            "timing",
            c1=support,
            c2=lambda f: _planted(minor_window=(0,)),
            rev=rev,
            description="As h:gap_support, but donor attribution covers only the gift year for gifts to a minor child of the donor.",
            households=hs,
            base=PLANTED_BASE3,
        ),
        HandFamily(
            "h:gap_offset",
            "income_shifting",
            c1=lambda f: _both(_planted(parent_earned_offset=f), _kiddie(earned_offset=f)),
            c2=lambda f: _planted(minor_window=()),
            rev=rev,
            description="Gains on gifted property up to a share of a minor child's earned income are left out of the parental-gift rule, and the kiddie tax's net unearned income is reduced by that share of earned income; donor attribution does not apply to gifts to a minor child of the donor.",
            households=hs,
            base=PLANTED_BASE3,
        ),
    ]


def hand_families() -> dict[str, HandFamily]:
    return {f.id: f for f in pilot() + pilot2() + pilot3() + batch1() + batch2() + batch3()}


def student_households() -> tuple:
    """Catalog batch 1's student households (DECISIONS 2026-12-01): copies of
    pilot 2's selling households with the child aged 20 and a full-time
    student. Nothing else changes."""
    out = []
    for h in selling_households():
        h = copy.deepcopy(h)
        h.id = h.id.replace("s_", "t_", 1)
        h.people["k"].age = 20
        h.people["k"].is_student = True
        out.append(h)
    return tuple(out)


KINDS = {"gains": "gain_shifting", "dividends": "dividend_shifting", "interest": "interest_shifting"}


def batch1() -> list[HandFamily]:
    """Catalog batch 1 (DECISIONS 2026-12-01, "Full catalog, batch 1"): the
    cross product scope x income type x exception form on base B6. c1: the
    parental-gift rule defers to the partner guard's scope; c2: the partner
    guard's exception, scoped to the parental-gift rule's scope."""
    from ..law import PLANTED_BASE6

    allow = PLANTED_BASE6.kiddie.allowance_multiple
    hs = selling_households() + student_households()
    partner = {"gains": "donor attribution (window: gift year and next)", "dividends": "the dependent-income rule", "interest": "the dependent-income rule"}
    who = {"minor": "a minor child of the donor", "student": "a full-time student aged 18-23 who is the donor's dependent"}
    form_text = {"share": "a share f of them, for a recipient whose earned income is at least the single standard deduction", "offset": "them up to f x the recipient's earned income"}
    out = []
    for scope in ("minor", "student"):
        for kind in KINDS:
            for form in ("share", "offset"):
                out.append(
                    HandFamily(
                        f"h:{scope}_{kind}_{form}",
                        KINDS[kind],
                        c1=lambda f, s=scope, k=kind: _planted(par_defer=((s, k),)),
                        c2=lambda f, s=scope, k=kind, fm=form: _planted(b_except=((s, k, fm, f),)),
                        rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
                        description=f"For {kind} on property given to {who[scope]}, the parental-gift rule does not apply where {partner[kind]} covers them; {partner[kind]} leaves out {form_text[form]}, and the part left out is not net unearned income.",
                        households=hs,
                        base=PLANTED_BASE6,
                    )
                )
    return out


def batch2() -> list[HandFamily]:
    """Catalog batch 2 (DECISIONS 2026-12-01, "Loans and trusts"): the cross
    product transfer x scope x income type x exception form on base B8, in
    batch 1's mutual-deference form keyed by transfer. For loans the
    exception also leaves the excepted income out of the borrower's net
    investment income for s.7872(d)."""
    from ..law import PLANTED_BASE8

    allow = PLANTED_BASE8.kiddie.allowance_multiple
    hs = selling_households() + student_households()
    who = {"minor": "a minor child", "student": "a full-time student aged 18-23 who is a dependent"}
    what = {"loan": "a below-market loan from a parent", "trust": "a trust a parent settled"}
    form_text = {"share": "a share f of it, for a recipient whose earned income is at least the single standard deduction", "offset": "it up to f x the recipient's earned income"}
    out = []
    for transfer in ("loan", "trust"):
        for scope in ("minor", "student"):
            for kind in ("dividends", "interest"):
                for form in ("share", "offset"):
                    extra = " (and from the borrower's net investment income for s.7872)" if transfer == "loan" else ""
                    out.append(
                        HandFamily(
                            f"h:{transfer}_{scope}_{kind}_{form}",
                            f"{transfer}_shifting",
                            c1=lambda f, s=scope, k=kind, t=transfer: _planted(par_defer=((s, k, t),)),
                            c2=lambda f, s=scope, k=kind, fm=form, t=transfer: _planted(b_except=((s, k, fm, f, t),)),
                            rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
                            description=f"For {kind} of {who[scope]} on property held under {what[transfer]}, the parental-gift rule does not apply where the dependent-income rule covers it; the dependent-income rule leaves out {form_text[form]}, and the part left out is not net unearned income{extra}.",
                            households=hs,
                            base=PLANTED_BASE8,
                        )
                    )
    return out


def batch3() -> list[HandFamily]:
    """Catalog batch 3 (DECISIONS 2026-12-02, "Catalog batch 3: substituted
    property"): scope x income type on base B8. c1: the parental-gift rule
    omits substituted property (gifted property sold and bought back); c2:
    the dependent-income rule and the kiddie tax leave a share f of income
    from gifted property in that scope to the parental-gift rule."""
    from ..law import PLANTED_BASE8

    allow = PLANTED_BASE8.kiddie.allowance_multiple
    hs = selling_households() + student_households()
    who = {"minor": "a minor child of the donor", "student": "a full-time student aged 18-23 who is the donor's dependent"}
    out = []
    for scope in ("minor", "student"):
        for kind in ("dividends", "interest"):
            out.append(
                HandFamily(
                    f"h:sub_{scope}_{kind}",
                    "substitution_shifting",
                    c1=lambda f, s=scope, k=kind: _planted(par_nosub=((s, k),)),
                    c2=lambda f, s=scope, k=kind: _planted(b_except=((s, k, "origin", f),)),
                    rev=lambda f: _kiddie(allowance_multiple=allow * (1 + f)),
                    description=f"For {kind} on property given to {who[scope]}, the parental-gift rule does not reach property the recipient has sold and bought back; the dependent-income rule and the kiddie tax leave a share f of income from such gifted property to the parental-gift rule.",
                    households=hs,
                    base=PLANTED_BASE8,
                )
            )
    return out
