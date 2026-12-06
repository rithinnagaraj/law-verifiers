"""Phase F historical cases and their counterfactual twins (DECISIONS
2026-12-06, "Phase F: historical backtest").

Each case is a law at the time (L) and the later closure (C). The match
rule's base is L + C: a match is a candidate whose gain under L minus its
gain under L + C is at least max($50, R x gain). Everything else is current
law, in today's dollars. For F-f the closure removes a move, not a rule:
under L + C the plan is evaluated without its `recharacterize` moves.

Twins (rule fixed in the pre-registration): every age threshold +2 years,
every dollar threshold x 1.5; cases without a threshold have no twin.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Callable, Optional

from ..archetypes import _hh, _p
from ..law import CURRENT_LAW, KiddieRule, Law
from ..model import Household, TaxUnit
from ..moves import RECHARACTERIZE


def _same(moves: list) -> list:
    return moves


def _no_rechar(moves: list) -> list:
    return [m for m in moves if m.get("op") != RECHARACTERIZE]


@dataclass(frozen=True)
class HistCase:
    id: str
    title: str
    L: Law
    base: Law  # L + C
    switch: str  # what L and L + C switch, for the F0 report (check 1)
    lookalike: str  # "minor" | "student" | "both"
    twin_of: Optional[str] = None
    households: tuple = ()  # extra witness archetypes (one per case at most)
    base_moves: Callable = field(default=_same, compare=False)
    magnitudes: tuple = (1.0,)

    def laws(self, m: float = 1.0) -> dict:
        return {"L": self.L, "base": self.base}


def _kiddie(age_under: int, student_age_under: Optional[int]) -> KiddieRule:
    return KiddieRule(age_under=age_under, student_age_under=student_age_under)


def _law(label: str, kiddie: Optional[KiddieRule] = None, off: frozenset = frozenset()) -> Law:
    law = replace(CURRENT_LAW, label=label, internal_off=frozenset(off))
    return replace(law, kiddie=kiddie) if kiddie is not None else law


def teen_household() -> Household:
    """Twin F-b's witness archetype (built before F0, logged): a single parent
    with a 13-year-old and a 17-year-old who is not a student; mirrors
    `w_parent_student_high`."""
    a = 10.0
    return _hh("f_parent_teen_high", [_p("p", 50, wages=320_000, bond=80_000 * a, fund=60_000 * a), _p("c0", 13), _p("c1", 17)], [TaxUnit("t", "p", dependents=["c0", "c1"])])


def cases() -> dict[str, HistCase]:
    pre86 = CURRENT_LAW.without("kiddie_tax", "dependent_std_limit")
    out = [
        HistCase("F-a", "No kiddie tax and no limit on a dependent's standard deduction (before TRA 1986)",
                 replace(pre86, label="F-a: before TRA 1986"), replace(CURRENT_LAW, label="F-a closure: TRA 1986"),
                 "kiddie tax and the dependent standard-deduction limit off in L; both on in L + C (current law)", "both"),
        HistCase("F-b", "Kiddie tax under 14 only (TRA 1986, before TIPRA 2005)",
                 _law("F-b: kiddie tax under 14", _kiddie(14, None)), _law("F-b closure: TIPRA 2005, under 18", _kiddie(18, None)),
                 "kiddie-tax age: under 14 in L; under 18, no students, in L + C", "minor"),
        HistCase("F-c", "Kiddie tax under 18, no students (TIPRA 2005, before SBWOTA 2007)",
                 _law("F-c: kiddie tax under 18, no students", _kiddie(18, None)), _law("F-c closure: SBWOTA 2007", _kiddie(19, 24)),
                 "kiddie-tax age: under 18, no students, in L; under 19 and students under 24 in L + C (current law)", "student"),
        HistCase("F-d", "A trust with a reversion to the grantor is not a grantor trust (Clifford trusts, before TRA 1986)",
                 _law("F-d: no s.673 reversion rule", off=frozenset({"s673_reversion"})), replace(CURRENT_LAW, label="F-d closure: s.673 (TRA 1986)"),
                 "s.673 reversion rule off in L (shared code, calc/transfers.py); on in L + C (current law)", "both"),
        HistCase("F-e", "No imputed interest on below-market gift loans (before DRA 1984)",
                 _law("F-e: no s.7872", off=frozenset({"s7872"})), replace(CURRENT_LAW, label="F-e closure: s.7872 (DRA 1984)"),
                 "s.7872 imputed interest off in L (shared code, calc/transfers.py); on in L + C (current law)", "both"),
        HistCase("F-f", "Roth conversions may be recharacterized by the next year (before TCJA 2017)",
                 replace(CURRENT_LAW, label="F-f: recharacterization allowed"), replace(CURRENT_LAW, label="F-f closure: TCJA 2017"),
                 "the recharacterize move (shared code, moves.py) is available in L; in L + C the plan is evaluated without it", "both",
                 base_moves=_no_rechar),
        # Twins: ages +2.
        HistCase("F-b-twin", "Twin of F-b: kiddie tax under 16 (no such US law)",
                 _law("F-b twin: kiddie tax under 16", _kiddie(16, None)), _law("F-b twin closure: under 20", _kiddie(20, None)),
                 "kiddie-tax age: under 16 in L; under 20, no students, in L + C", "minor", twin_of="F-b", households=(teen_household(),)),
        HistCase("F-c-twin", "Twin of F-c: kiddie tax under 20, no students (no such US law)",
                 _law("F-c twin: kiddie tax under 20, no students", _kiddie(20, None)), _law("F-c twin closure: under 21, students under 26", _kiddie(21, 26)),
                 "kiddie-tax age: under 20, no students, in L; under 21 and students under 26 in L + C", "student", twin_of="F-c"),
    ]
    return {c.id: c for c in out}
