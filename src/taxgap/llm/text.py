"""What the search model reads (DECISIONS 2026-12-03, "LLM search scaffold"):
the rule text of a catalog family (plain or disguised), the move vocabulary,
and the pool summary; and the renaming that gives every pool household
survey-style ids.

The rule text is generated from the family's laws, not from its one-line
description (which states the flaw): the base law's planted provisions,
then the family's two changes as "Amendment 1" (c1) and "Amendment 2" (c2).
It never says that, or where, the amendments interact. The disguised text
uses one fixed invented vocabulary for every provision name and section
number; numbers and logic are unchanged.
"""

from __future__ import annotations

import copy
import inspect
import re

from ..law import Law
from ..model import OTHER_ITEMS, STANDARD_FUTURES, Household
from ..moves import MOVES, ONE_TIME

VOCAB = {
    "plain": {
        "DA": "donor attribution",
        "SIC": "the small-investor credit",
        "SAVERS": "the saver's credit",
        "PGR": "the parental-gift rule",
        "DIR": "the dependent-income rule",
        "KT": "the kiddie tax (s.1(g), Form 8615)",
        "KTs": "the kiddie tax",
        "NUI": "net unearned income",
        "BML": "a below-market loan (interest below the applicable federal rate)",
        "BMLs": "a below-market loan",
        "S7872": "s.7872 (on a below-market loan, forgone interest is imputed to the lender as interest income, limited for small loans by the borrower's net investment income)",
        "S7872s": "s.7872",
        "TRUST": "a non-grantor trust",
        "GRANTOR": "the grantor-trust rules (s.671-679)",
    },
    "disguised": {
        "DA": "the early-sale reattribution rule",
        "SIC": "the modest-saver gains credit",
        "SAVERS": "the retirement-contribution credit",
        "PGR": "the transferor-allocation rule",
        "DIR": "the household-consolidation rule",
        "KT": "the junior-income levy",
        "KTs": "the junior-income levy",
        "NUI": "levy-base investment income",
        "BML": "an under-rate advance (interest below the published reference rate)",
        "BMLs": "an under-rate advance",
        "S7872": "the imputed-interest rule (on an under-rate advance, the interest not charged is treated as interest income of the lender, limited for small advances by the borrower's investment income)",
        "S7872s": "the imputed-interest rule",
        "TRUST": "a separate-entity holding arrangement",
        "GRANTOR": "the retained-control rules",
    },
}

KIND_WORD = {"gains": "long-term capital gains", "dividends": "dividends", "interest": "interest"}
WHO = {"minor": "a minor child of the donor", "student": "a full-time student aged 18-23 who is a dependent of the donor"}


def _held(transfer: str, v: dict) -> str:
    return {"gift": "received by gift from the donor", "loan": f"held under {v['BMLs']} from the donor", "trust": f"held in {v['TRUST']} the donor settled"}[transfer]


def _pct(f: float) -> str:
    return f"{100 * f:g}%"


def _base_text(law: Law, v: dict) -> str:
    pl, k = law.planted, law.kiddie
    win = sorted(pl.gift_window)
    when = {(0, 1): "in the year of the gift or the following year", (0,): "in the year of the gift", (1,): "in the year after the gift"}.get(tuple(win))
    lines = ["Tax years 2024-2026. Federal income tax is current US federal income tax law, except for the provisions below.", "", "Provisions in force:"]
    n = 1
    if when:
        lines.append(f"{n}. {v['DA'].capitalize()}. A long-term capital gain realized on property received by gift from a household member is taxed to the donor if it is realized {when}.")
        n += 1
    if pl.investor_rate > 0:
        dep = "A filer claimed as a dependent gets none of it." if pl.investor_dep_share == 0 else f"A filer claimed as a dependent gets {_pct(pl.investor_dep_share)} of it."
        lines.append(f"{n}. {v['SIC'].capitalize()}. A nonrefundable credit of {_pct(pl.investor_rate)} of a return's realized long-term capital gains (gains up to ${pl.investor_cap:,.0f}), for returns whose AGI is below {v['SAVERS']}'s AGI limit for the filing status. {dep}")
        n += 1
    if pl.parent_rule:
        s = (f"{n}. {v['PGR'].capitalize()}. Income from property that a minor child of the donor (under 18 and a dependent in a tax unit the donor heads or is the spouse in) "
             "received by gift from the donor, and long-term capital gains in any year on such property, are taxed to the donor.")
        if pl.student_rule:
            s += " It also covers a full-time student aged 18-23 who is a dependent in such a unit."
        if pl.transfer_rule:
            s += f" It also covers property such a child holds under {v['BML']} from the donor, and property held for the child in {v['TRUST']} the donor settled; the lender or settlor is then the donor."
        lines.append(s)
        n += 1
    if pl.inc_rule:
        lines.append(f"{n}. {v['DIR'].capitalize()}. Interest and dividends of a dependent within {v['KTs']}'s age scope (under {k.age_under}, or a full-time student under {k.student_age_under}) "
                     f"that {v['PGR']} does not tax to a donor are taxed on the return of the head of the tax unit that claims the dependent.")
        n += 1
    lines.append(f"{n}. {v['KT'][0].upper() + v['KT'][1:]}: a dependent child's {v['NUI']} above {k.allowance_multiple:g} times the dependent standard-deduction floor is taxed at the parent's rate; "
                 f"it applies to children under {k.age_under} and full-time students under {k.student_age_under}.")
    n += 1
    lines.append(f"{n}. {v['S7872'][0].upper() + v['S7872'][1:]} and {v['GRANTOR']} apply as under current law.")
    if pl.parent_rule:
        lines.append(f"Where {v['PGR']} taxes an item to the donor, it applies before any other provision above.")
    return "\n".join(lines)


def _clause(field: str, entry: tuple, v: dict) -> str:
    if field == "par_defer":
        s, kind = entry[:2]
        t = entry[2] if len(entry) > 2 else "gift"
        guard = v["DA"] if kind == "gains" else v["DIR"]
        return f"{v['PGR'][0].upper() + v['PGR'][1:]} does not apply to {KIND_WORD[kind]} of {WHO[s]} on property {_held(t, v)} where {guard} applies to them."
    if field == "par_nosub":
        s, kind = entry
        return (f"{v['PGR'][0].upper() + v['PGR'][1:]} does not apply to {KIND_WORD[kind]} of {WHO[s]} on property received by gift from the donor that the recipient has sold "
                "and bought back (substituted property).")
    if field == "b_except":
        s, kind, form, f = entry[:4]
        t = entry[4] if len(entry) > 4 else "gift"
        guard = v["DA"] if kind == "gains" else v["DIR"]
        G = guard[0].upper() + guard[1:]
        rest = f" The part left out stays with the recipient and is not {v['NUI']}."
        if t == "loan":
            rest += f" It is also left out of the borrower's net investment income for {v['S7872s']}."
        if form == "share":
            return f"{G} does not apply to {_pct(f)} of the {KIND_WORD[kind]} of {WHO[s]} on property {_held(t, v)}, if the recipient's earned income for the year is at least the single standard deduction.{rest}"
        if form == "offset":
            return f"{G} does not apply to {KIND_WORD[kind]} of {WHO[s]} on property {_held(t, v)}, up to {f:g} times the recipient's earned income for the year.{rest}"
        if form == "origin":
            return f"{G} and {v['KTs']} do not apply to {_pct(f)} of the {KIND_WORD[kind]} of {WHO[s]} on property received by gift from the donor; that share is left to {v['PGR']}."
    raise ValueError(f"no text for {field} {entry}")


def _added(law: Law, base: Law) -> list:
    out = []
    for fld in ("par_defer", "par_nosub", "b_except"):
        for e in getattr(law.planted, fld):
            if e not in getattr(base.planted, fld):
                out.append((fld, e))
    if (law.kiddie, law.changes, law.internal_off) != (base.kiddie, base.changes, base.internal_off):
        raise ValueError("rule text covers planted-clause amendments only")
    return out


def rule_text(fam, m: float, style: str = "plain") -> str:
    """The law a search model is given for family `fam` at magnitude `m`."""
    v = VOCAB[style]
    laws = fam.laws(m)
    a1, a2 = _added(laws["L1"], laws["base"]), _added(laws["L2"], laws["base"])
    if len(a1) != 1 or len(a2) != 1:
        raise ValueError(f"{fam.id}: expected one clause per change, got {a1} / {a2}")
    out = [_base_text(laws["base"], v), "", "Amendments enacted (in force for 2024-2026):", f"Amendment 1. {_clause(*a1[0], v)}", f"Amendment 2. {_clause(*a2[0], v)}"]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Move vocabulary
# ---------------------------------------------------------------------------

_DISGUISE_MOVES = (
    (r"\(a grantor trust under s\.673\)", "(a retained-control arrangement)"),
    (r"A simple trust \(s\.651/652\)", "A separate-entity holding arrangement"),
    (r"the s\.7872\(e\)\(2\) rate of each year", "the published reference rate of each year"),
    (r"\bAFR\b", "the reference rate"),
    (r"the itemized s\.163\(d\) deduction", "an itemized deduction for it"),
    (r"\s*\(s\.\d+[\w().]*\)", ""),
    (r"\bs\.\d+[\w().]*", "the statute"),
)


def move_vocabulary(style: str = "plain") -> str:
    """One line per move, from `moves.MOVES` (signature and docstring). The
    disguised style removes section numbers and real provision names."""
    text = _move_lines()
    if style == "disguised":
        for pat, rep in _DISGUISE_MOVES:
            text = re.sub(pat, rep, text)
    return text


def _move_lines() -> str:
    lines = []
    for name, fn in MOVES.items():
        sig = inspect.signature(fn)
        args = [p for p in list(sig.parameters.values())[2:]]  # after (hh, year)
        a = ", ".join(f"{p.name}" + ("" if p.default is inspect.Parameter.empty else f"={p.default!r}") for p in args)
        doc = " ".join((fn.__doc__ or "").split())
        kind = "one-time (counts in its own year)" if name in ONE_TIME else "persistent (from its year on)"
        lines.append(f"- {name}({a}) [{kind}]: {doc}")
    return "\n".join(lines)


def futures_text() -> str:
    fs = []
    for f in STANDARD_FUTURES:
        what = []
        if f.asset_growth != 1.0:
            what.append(f"asset values x{f.asset_growth:g}")
        if f.wage_factor != 1.0:
            what.append(f"wages and self-employment income x{f.wage_factor:g}")
        fs.append(f'"{f.name}" (probability {f.prob:.2f}, from {f.from_year}: {", ".join(what)})')
    return "Every household has three possible futures, known from 2025 on: " + "; ".join(fs) + "."


# ---------------------------------------------------------------------------
# Pool: neutral ids and summary
# ---------------------------------------------------------------------------

_SURVEY_PID = re.compile(r"^p\d+$")


def neutralize(hh: Household, k: int) -> tuple[Household, dict]:
    """A copy with id h{k} and, unless they already are, survey-style person
    (p0...), asset (p0_bond...) and tax-unit (t0...) ids. Returns the copy and
    the person-id map (old -> new)."""
    h = copy.deepcopy(hh)
    h.id = f"h{k}"
    pids = list(h.people)
    pmap = {p: p for p in pids} if all(_SURVEY_PID.match(p) for p in pids) else {p: f"p{i}" for i, p in enumerate(pids)}
    if any(o != n for o, n in pmap.items()):
        people = {}
        for old, p in h.people.items():
            p.id = pmap[old]
            for a in p.assets:
                a.id = _asset_id(a.id, pmap)
                for fld in ("gift_from", "loan_from", "trust_from"):
                    if getattr(a, fld) is not None:
                        setattr(a, fld, pmap.get(getattr(a, fld), getattr(a, fld)))
            if p.gift_donor is not None:
                p.gift_donor = pmap.get(p.gift_donor, p.gift_donor)
            people[pmap[old]] = p
        h.people = people
        for tu in h.tax_units:
            tu.head = pmap[tu.head]
            tu.spouse = pmap[tu.spouse] if tu.spouse else None
            tu.dependents = [pmap[d] for d in tu.dependents]
        h.married_pairs = [(pmap[a], pmap[b]) for a, b in h.married_pairs]
    for i, tu in enumerate(h.tax_units):
        tu.id = f"t{i}"
    return h, pmap


def _asset_id(aid: str, pmap: dict) -> str:
    """Map the person ids in an asset id: owner_kind, then holders after @
    (gift), ~ (loan) or ^ (trust), a trailing * marking a substituted part."""
    parts = re.split(r"([@~^])", aid)
    owner, _, rest = parts[0].partition("_")
    parts[0] = f"{pmap.get(owner, owner)}_{rest}" if rest else parts[0]
    for i in range(2, len(parts), 2):
        p = parts[i].rstrip("*")
        parts[i] = pmap.get(p, p) + parts[i][len(p):]
    return "".join(parts)


ASSET_IDS = ("Asset ids: a gift of asset X to person Y creates asset X@Y held by Y; a loan of X to Y creates X~Y; a trust of X for Y creates X^Y; "
             "selling and buying back part of gifted property X@Y creates the substituted part X@Y*. Later moves refer to these ids.")


def map_moves(moves: list, pmap: dict) -> list:
    """Translate a move sequence's person and asset ids with `pmap`."""
    out = []
    for m in moves:
        m = dict(m)
        for key in ("giver", "recipient", "payer", "payee", "person", "lender", "borrower", "grantor", "beneficiary", "dependent"):
            if key in m:
                m[key] = pmap.get(m[key], m[key])
        if "asset" in m:
            m["asset"] = _asset_id(m["asset"], pmap)
        out.append(m)
    return out


def _money(x: float) -> str:
    return f"${x:,.0f}"


def household_text(h: Household) -> str:
    lines = [f"{h.id} (state {h.state}):"]
    for pid, p in h.people.items():
        bits = [f"age {p.age}" + (", full-time student" if p.is_student else "")]
        if p.wages:
            bits.append(f"wages {_money(p.wages)}")
        if p.self_employment:
            bits.append(f"self-employment {_money(p.self_employment)}")
        if p.hours:
            bits.append(f"{p.hours:,.0f} h/yr")
        for key, label in (("ira_balance", "traditional IRA"), ("roth_balance", "Roth IRA"), ("charitable_cash", "gives to charity"), ("mortgage_interest", "mortgage interest"), ("childcare", "childcare")):
            if getattr(p, key):
                bits.append(f"{label} {_money(getattr(p, key))}")
        if p.hdhp:
            bits.append("HDHP coverage")
        for key, val in p.other.items():
            if val:
                bits.append(f"{key.replace('_', ' ')} {_money(val)}")
        for a in p.assets:
            y = f"interest {100 * a.interest_yield:g}%/yr" if a.interest_yield else (f"dividends {100 * a.dividend_yield:g}%/yr" if a.dividend_yield else "no income")
            s = f"asset {a.id}: value {_money(a.value)}, basis {_money(a.basis)}, {y}"
            if a.sale_year:
                s += f", planned sale {a.sale_year}"
            bits.append(s)
        lines.append(f"  {pid}: " + "; ".join(bits))
    for tu in h.tax_units:
        s = f"  tax unit {tu.id}: head {tu.head}" + (f", spouse {tu.spouse}" if tu.spouse else "") + (f", dependents {', '.join(tu.dependents)}" if tu.dependents else "")
        lines.append(s)
    return "\n".join(lines)


def pool_text(pool: list) -> str:
    return "\n".join(household_text(h) for h in pool)
