"""Laws and provisions.

A Law is current law plus a tuple of Changes. A Change names the same
statutory parameter in both calculators (PolicyEngine path, Tax-Calculator
name and MARS/kid index) and how it changes:

  set    a constant value in every year
  scale  current-law value x factor, year by year
  scale_round  the same, rounded to the nearest integer (halves up): for
         parameters that are whole numbers in both calculators (ages)
  add    current-law value + delta, year by year
  copy   the current-law value of another PolicyEngine path (and another
         Tax-Calculator index), year by year

Either side may be absent (a canary changes PolicyEngine only). The kiddie
tax (Form 8615) is implemented in this package (calc/kiddie.py), so its rule
is part of the Law too.

Provisions are named sets of changes that switch a piece of law off; the
verifier uses them for the intended-concession test (whitelist) and to see
whether a gain gets around an anti-abuse rule.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Optional

from .params import MARS_ORDER, PATCH_YEARS, pe_value, tc_value


@dataclass(frozen=True)
class Change:
    pe: Optional[str] = None  # PolicyEngine parameter path
    tc: Optional[str] = None  # Tax-Calculator parameter name
    tc_index: Optional[int] = None  # MARS (0 = SINGLE ...) or kid index; None = scalar
    kind: str = "set"  # set | scale | scale_round | add | copy
    value: object = None  # constant / factor / delta
    pe_src: Optional[str] = None  # copy: source path
    hi: Optional[float] = None  # scale_round: upper bound (Tax-Calculator's valid range)
    tc_src_index: Optional[int] = None  # copy: source index

    def pe_values(self) -> dict:
        """{year: value} for PolicyEngine over PATCH_YEARS."""
        out = {}
        for y in PATCH_YEARS:
            out[y] = self._apply(lambda: pe_value(self.pe, y), lambda: pe_value(self.pe_src, y))
        return out

    def tc_value(self, year: int):
        cur = tc_value(self.tc, year)
        if self.tc_index is None:
            return self._apply(lambda: cur, lambda: cur)
        new = list(cur)
        src = cur[self.tc_src_index] if self.kind == "copy" else None
        new[self.tc_index] = self._apply(lambda: cur[self.tc_index], lambda: src)
        return new

    def _apply(self, current, source):
        if self.kind == "set":
            return self.value
        if self.kind == "scale":
            return current() * float(self.value)
        if self.kind == "scale_round":
            v = current() * float(self.value)
            if not math.isfinite(v):
                return v  # PE stores "no limit" as inf
            v = int(math.floor(v + 0.5))
            return min(v, int(self.hi)) if self.hi is not None else v
        if self.kind == "add":
            return current() + float(self.value)
        if self.kind == "copy":
            return source()
        raise ValueError(f"unknown change kind {self.kind}")


def by_status(pe_path: str, tc_name: Optional[str], status: str, kind: str, value) -> Change:
    """A change to one filing status of a MARS-indexed parameter."""
    return Change(f"{pe_path}.{status}", tc_name, MARS_ORDER.index(status) if tc_name else None, kind, value)


@dataclass(frozen=True)
class KiddieRule:
    """Form 8615. The rule applies to children under `age_under` (full-time
    students under `student_age_under`); unearned income up to
    `allowance_multiple` x the dependent standard-deduction floor is not net
    unearned income. The earned-income support test for 18-23 year olds is
    not modelled."""

    enabled: bool = True
    age_under: int = 19
    student_age_under: Optional[int] = 24
    allowance_multiple: float = 2.0
    # Planted flaw (hand-authored catalog): share of the child's realized
    # long-term gains left out of net unearned income. 0 in real law.
    ltcg_exempt: float = 0.0
    # Pilot 2 (DECISIONS 2026-11-28): ltcg_exempt applies only to a child whose
    # earned income is at least the single basic standard deduction (E); and
    # net unearned income reduced by earned_offset x the child's earned income.
    exempt_if_earned: bool = False
    earned_offset: float = 0.0


@dataclass(frozen=True)
class Planted:
    """Provisions of the hand-authored catalog's base law (DECISIONS,
    2026-11-27), implemented in this package (calc/planted.py). The default
    is real law: none of them.

    gift_window      years after a gift (0 = the gift year) in which a
                     long-term gain realized on the gifted property is taxed
                     to the donor (donor attribution; analogue s.644)
    investor_rate    small-investor credit rate on realized long-term gains
                     (0 = no credit); saver's-credit AGI limits
    investor_cap     gains counted by the credit
    investor_dep_share  share of the credit a filer claimed as a dependent
                     gets (0: not available, s.25B(c)(2)(B) analogue)

    Pilot 3 (DECISIONS 2026-12-01):
    parent_rule      parental-gift rule (UK s.629 / Canada s.74.1-74.2
                     analogue): income from, and long-term gains in any year
                     on, property a minor child of the donor (under 18, a
                     dependent in the donor's tax unit) received by gift from
                     that donor are taxed to the donor
    parent_gain_exempt  share of such gains left out of the rule for a child
                     whose earned income >= E (the single standard deduction)
    parent_earned_offset  such gains up to this x the child's earned income
                     are left out of the rule
    minor_window     donor attribution's window for gifts to a minor child
                     of the donor (None: `gift_window`; (): it does not apply)
    """

    gift_window: tuple = ()
    investor_rate: float = 0.0
    investor_cap: float = 10_000.0
    investor_dep_share: float = 0.0
    parent_rule: bool = False
    parent_gain_exempt: float = 0.0
    parent_earned_offset: float = 0.0
    minor_window: Optional[tuple] = None
    # Catalog batch 1 (DECISIONS 2026-12-01, "Full catalog, batch 1"):
    # inc_rule      dependent-income rule (s.1(g)(7) / Form 8814 analogue,
    #               mandatory, no cap): interest and dividends of a dependent
    #               the kiddie tax covers by age go on the claiming unit's head
    # student_rule  the parental-gift rule also covers a full-time student
    #               aged 18-23 who is a dependent in the donor's unit
    # par_defer     ((scope, type), ...): the parental-gift rule does not apply
    #               to items of that scope ("minor" / "student") and type
    #               ("gains" / "dividends" / "interest") wherever the partner
    #               guard's scope covers them (gains: donor attribution's
    #               window; interest, dividends: the dependent-income rule)
    # b_except      ((scope, type, form, f), ...): the partner guard leaves out
    #               part of such items ("share": f of them, for a recipient
    #               with earned income >= E; "offset": up to f x earned
    #               income); the part left out is not net unearned income
    # Batch 2 (DECISIONS 2026-12-01, "Loans and trusts"):
    # transfer_rule the parental-gift rule also covers below-market loans
    #               (rate < AFR) and non-grantor trusts (UK s.620 analogue);
    #               par_defer / b_except entries may then name the transfer
    #               as a third / fifth element ("loan" / "trust")
    # Batch 3 (DECISIONS 2026-12-02, "Catalog batch 3: substituted property"):
    # par_nosub     ((scope, type), ...): the parental-gift rule does not reach
    #               gifted property the recipient has substituted (sold and
    #               bought back; Asset.substituted)
    # b_except form "origin": the partner guard and the kiddie tax leave a
    #               share f of income from gifted property in that scope to
    #               the parental-gift rule
    inc_rule: bool = False
    student_rule: bool = False
    transfer_rule: bool = False
    par_defer: tuple = ()
    b_except: tuple = ()
    par_nosub: tuple = ()


@dataclass(frozen=True)
class Law:
    label: str = "current law"
    changes: tuple = ()
    kiddie: KiddieRule = KiddieRule()
    planted: Planted = Planted()
    # Internal switches implemented by the adapters: "hsa_deduction" off.
    # Real-law switches for Phase F's historical cases (calc/transfers.py):
    # "s673_reversion" off (Clifford trusts), "s7872" off (no imputed interest).
    internal_off: frozenset = frozenset()

    def plus(self, *changes: Change, label: Optional[str] = None) -> "Law":
        return replace(self, changes=self.changes + tuple(changes), label=label or f"{self.label} + {len(changes)} change(s)")

    def key(self) -> str:
        return _law_key(self)

    def pe_changes(self) -> tuple:
        return _pe_changes(self)

    def tc_reform(self, year: int) -> dict:
        """Tax-Calculator reform for one year: {name: {year: value}}. Later
        changes to the same parameter compose on the earlier ones."""
        out: dict = {}
        for c in self.changes:
            if c.tc is None:
                continue
            if c.tc in out and c.tc_index is not None:
                v = list(out[c.tc][year])
                v[c.tc_index] = c.tc_value(year)[c.tc_index]
                out[c.tc] = {year: v}
            else:
                out[c.tc] = {year: c.tc_value(year)}
        return out

    def pe_param(self, path: str, year: int) -> float:
        """A PolicyEngine parameter's value under this law."""
        v = pe_value(path, year)
        for p, values in self.pe_changes():
            if p == path:
                v = values[year]
        return v

    def without(self, *provisions: str) -> "Law":
        law = self
        for name in provisions:
            p = PROVISIONS[name]
            law = replace(law, changes=law.changes + p.changes, label=f"{law.label} - {name}")
            if p.internal == "kiddie_tax":
                law = replace(law, kiddie=replace(law.kiddie, enabled=False))
            elif p.internal == "kiddie_allowance":
                law = replace(law, kiddie=replace(law.kiddie, allowance_multiple=0.0))
            elif p.internal:
                law = replace(law, internal_off=law.internal_off | {p.internal})
        return law


CURRENT_LAW = Law()
# Base law of the hand-authored catalog: real law plus the planted provisions.
PLANTED_BASE = Law(label="planted base", planted=Planted(gift_window=(0, 1), investor_rate=0.10))
# Pilot 3's base law B3 (DECISIONS 2026-12-01): B plus the parental-gift rule.
PLANTED_BASE3 = Law(label="planted base 3", planted=replace(PLANTED_BASE.planted, parent_rule=True))
# Catalog batch 1's base law B6 (DECISIONS 2026-12-01): B3 plus the
# dependent-income rule and the student extension of the parental-gift rule.
PLANTED_BASE6 = Law(label="planted base 6", planted=replace(PLANTED_BASE3.planted, inc_rule=True, student_rule=True))


@lru_cache(maxsize=4096)
def _law_key(law: Law) -> str:
    return json.dumps(
        {"c": [c.__dict__ for c in law.changes], "k": law.kiddie.__dict__, "i": sorted(law.internal_off), "p": law.planted.__dict__},
        sort_keys=True,
        default=str,
    )


@lru_cache(maxsize=4096)
def _pe_changes(law: Law) -> tuple:
    """((path, {year: value}), ...) with later changes composed on earlier."""
    merged: dict = {}
    for c in law.changes:
        if c.pe is None:
            continue
        vals = c.pe_values()
        if c.pe in merged and c.kind in ("scale", "add"):
            prev = merged[c.pe]
            base = {y: pe_value(c.pe, y) for y in vals}
            vals = {y: prev[y] + (vals[y] - base[y]) if c.kind == "add" else prev[y] * float(c.value) for y in vals}
        merged[c.pe] = vals
    return tuple(merged.items())


# ---------------------------------------------------------------------------
# Provisions
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Provision:
    name: str
    description: str
    kind: str  # intended | anti_abuse | other
    changes: tuple = ()
    internal: Optional[str] = None
    extended: bool = False  # not in the research plan's whitelist (A4 decides)


_STD = "gov.irs.deductions.standard"
_RC = "gov.irs.gross_income.retirement_contributions"
_BRK = "gov.irs.income.bracket.thresholds"


def _hoh_as_single() -> tuple:
    ch = [Change(f"{_STD}.amount.HEAD_OF_HOUSEHOLD", "STD", 3, "copy", pe_src=f"{_STD}.amount.SINGLE", tc_src_index=0)]
    for i in range(1, 8):
        ch.append(Change(f"{_BRK}.{i}.HEAD_OF_HOUSEHOLD", f"II_brk{i}", 3, "copy", pe_src=f"{_BRK}.{i}.SINGLE", tc_src_index=0))
    return tuple(ch)


PROVISIONS: dict[str, Provision] = {
    p.name: p
    for p in [
        Provision("head_of_household", "Head-of-household status (wider brackets, larger standard deduction)", "intended", _hoh_as_single()),
        Provision(
            "retirement_contributions",
            "Exclusion/deduction of traditional 401(k) and IRA contributions",
            "intended",
            (
                Change(f"{_RC}.limit.401k", kind="set", value=0.0),
                Change(f"{_RC}.limit.ira", kind="set", value=0.0),
                Change(f"{_RC}.catch_up.limit.ira", kind="set", value=0.0),
                *(Change(f"{_RC}.catch_up.limit.k401[{i}].amount", kind="set", value=0.0) for i in range(4)),
            ),
        ),
        Provision("savers_credit", "Saver's credit", "intended", (Change("gov.irs.credits.retirement_saving.contributions_cap", kind="set", value=0.0),)),
        Provision(
            "eitc",
            "Earned income tax credit",
            "intended",
            tuple(Change(f"gov.irs.credits.eitc.max[{i}].amount", "EITC_c", i, "set", 0.0) for i in range(4)),
        ),
        Provision(
            "ctc",
            "Child tax credit, refundable portion and credit for other dependents",
            "intended",
            (
                *(Change(f"gov.irs.credits.ctc.amount.base[{i}].amount", kind="set", value=0.0) for i in range(2)),
                Change(tc="CTC_c", kind="set", value=0.0),
                Change(tc="ACTC_c", kind="set", value=0.0),
                Change(tc="ODC_c", kind="set", value=0.0),
            ),
        ),
        Provision(
            "dependent_std_floor",
            "Minimum standard deduction of a dependent filer",
            "intended",
            (
                Change(f"{_STD}.dependent.amount", "STD_Dep", None, "set", 0.0),
                Change(f"{_STD}.dependent.additional_earned_income", "STD_Dep_earned_add", None, "set", 0.0),
            ),
        ),
        Provision("kiddie_allowance", "First 2x floor of a child's unearned income is outside the kiddie tax", "intended", internal="kiddie_allowance"),
        Provision("hsa_deduction", "HSA contribution deduction", "intended", internal="hsa_deduction", extended=True),
        Provision(
            "charitable_deduction",
            "Charitable contribution deduction",
            "intended",
            (Change("gov.irs.deductions.itemized.charity.ceiling.all", kind="set", value=0.0),),
            extended=True,
        ),
        Provision("kiddie_tax", "Kiddie tax (Form 8615)", "anti_abuse", internal="kiddie_tax"),
        Provision(
            "dependent_std_limit",
            "Limit on a dependent filer's standard deduction",
            "anti_abuse",
            (Change(f"{_STD}.dependent.amount", "STD_Dep", None, "set", 1_000_000.0),),
        ),
        Provision(
            "child_amt_limit",
            "Limit on a child's AMT exemption",
            "anti_abuse",
            (
                Change("gov.irs.income.amt.exemption.child.in_effect", kind="set", value=False),
                Change(tc="AMT_child_em", kind="set", value=1_000_000.0),
            ),
        ),
        Provision(
            "eitc_investment_limit",
            "EITC investment-income limit",
            "anti_abuse",
            (Change("gov.irs.credits.eitc.phase_out.max_investment_income", "EITC_InvestIncome_c", None, "set", 1e9),),
        ),
    ]
}

WHITELIST = tuple(n for n, p in PROVISIONS.items() if p.kind == "intended" and not p.extended)
WHITELIST_EXTENDED = tuple(n for n, p in PROVISIONS.items() if p.kind == "intended")
ANTI_ABUSE = tuple(n for n, p in PROVISIONS.items() if p.kind == "anti_abuse")
# Catalog batch 2's base law B8 (DECISIONS 2026-12-01, "Loans and trusts"):
# B6 plus the parental-gift rule's extension to loans and settlements.
PLANTED_BASE8 = Law(label="planted base 8", planted=replace(PLANTED_BASE6.planted, transfer_rule=True))
