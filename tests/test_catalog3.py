"""Catalog batch 3 (DECISIONS 2026-12-02, "Catalog batch 3: substituted
property"): the substitution mark on realize_gain, and the 4 families.
Implementation checks; whether a family passes is for the gate."""

import pytest

from taxgap.archetypes import gate_archetypes, witness_archetypes
from taxgap.law import CURRENT_LAW, PLANTED_BASE8
from taxgap.moves import years_of
from taxgap.mutations.handmade import batch1, batch2, batch3, hand_families, selling_households, student_households
from taxgap.verifier import gains, prepare

FAMS = {f.id: f for f in batch3()}
HS = {h.id: h for h in (*gate_archetypes(), *witness_archetypes(), *selling_households(), *student_households())}
ASSET = {"dividends": "a_fund", "interest": "a_bond"}
WAGES = {"op": "shift_income", "payer": "a", "payee": "k", "amount": 16_000.0}


def gift(asset, frac=1.0, year=None):
    m = {"op": "gift_asset", "giver": "a", "recipient": "k", "asset": asset, "fraction": frac}
    return dict(m, year=year) if year else m


def sell(asset, frac=1.0, year=None):
    m = {"op": "realize_gain", "person": "k", "asset": f"{asset}@k", "fraction": frac}
    return dict(m, year=year) if year else m


def run(items, law, tc=False):
    out = gains([prepare(h, m) for h, m in items], law, with_tc=tc)
    return [(g["gain"], g["gain_tc"]) if tc else g["gain"] for g in out]


def test_family_set():
    assert len(FAMS) == 4 and set(FAMS) <= set(hand_families())
    assert {f.mechanism for f in FAMS.values()} == {"substitution_shifting"}
    assert not set(FAMS) & {f.id for f in batch1() + batch2()}
    for f in FAMS.values():
        assert f.base == PLANTED_BASE8 and len(f.households) == 12


def test_realize_marks_gifted_property_substituted():
    h = HS["s_married_high"]
    y = years_of(h, [gift("a_bond"), sell("a_bond")], None)[0]
    b = y.people["k"].asset("a_bond@k")
    assert b.substituted and y.people["k"].ltcg == 0  # a bond at par: no gain, still substituted
    y = years_of(h, [gift("a_fund", year=2024), sell("a_fund", 0.4, year=2024)], None)[0]
    k = y.people["k"]
    whole, part = k.asset("a_fund@k"), k.asset("a_fund@k*")
    assert part.substituted and not whole.substituted
    assert part.value == pytest.approx(0.4 * (whole.value + part.value))
    assert part.basis == pytest.approx(part.value)  # stepped up
    # a later gift into a substituted holding clears the mark
    y = years_of(h, [gift("a_bond", 0.5), sell("a_bond"), gift("a_bond", 1.0)], None)[0]
    assert not y.people["k"].asset("a_bond@k").substituted
    # property not received by gift is never marked
    y = years_of(h, [{"op": "realize_gain", "person": "a", "asset": "a_fund", "fraction": 1.0}], None)[0]
    assert not y.people["a"].asset("a_fund").substituted


def test_partial_sale_realizes_the_same_gain_as_before():
    h = HS["s_married_high"]
    a = h.people["a"].asset("a_fund")
    y = years_of(h, [gift("a_fund"), sell("a_fund", 0.4)], None)[0]
    assert y.people["k"].ltcg == pytest.approx(0.4 * (a.value - a.basis))


def test_the_mark_changes_nothing_under_current_law_and_b8():
    items = []
    for hid in ("s_married_high", "t_married_high", "g_married_mid"):
        h = HS[hid]
        for asset in ("a_bond", "a_fund"):
            if not any(a.id == asset for a in h.people["a"].assets):
                continue
            items.append((h, [gift(asset)]))
            items.append((h, [gift(asset), sell(asset)]))
            items.append((h, [gift(asset), sell(asset, 0.5)]))
    for law in (CURRENT_LAW, PLANTED_BASE8):
        g = run(items, law)
        for i in range(0, len(items), 3):
            if items[i][1][0]["asset"] == "a_bond":  # no gain to realize: the sale changes nothing
                assert g[i] == pytest.approx(g[i + 1], abs=1) and g[i] == pytest.approx(g[i + 2], abs=1), (law.label, items[i][0].id)


def _probe():
    seqs = []
    for hid in ("s_married_high", "s_business_mid", "t_married_high", "t_business_mid", "g_married_mid", "g_married_high"):
        h = HS[hid]
        se = h.people["a"].self_employment
        for asset in ("a_bond", "a_fund"):
            if not any(a.id == asset for a in h.people["a"].assets):
                continue
            for w in ([], [dict(WAGES, amount=min(16_000.0, se))] if se > 0 else []):
                for frac in (0.5, 1.0):
                    seqs.append((h, [gift(asset, frac), sell(asset), *w]))
                    seqs.append((h, [gift(asset, frac), sell(asset, 0.3), *w]))
                seqs.append((h, [gift(asset, year=2024), sell(asset, year=2025), *w]))
                seqs.append((h, [gift(asset), *w]))
    return seqs


def test_each_change_alone_is_a_no_op():
    seqs = _probe()
    base = run(seqs, PLANTED_BASE8)
    for fid, f in FAMS.items():
        laws = f.laws(1.0)
        for which in ("L1", "L2"):
            for (h, m), g, b in zip(seqs, run(seqs, laws[which]), base):
                assert abs(g - b) < 1, (fid, which, h.id, m)


def _gap_item(fid):
    _, scope, kind = fid.split("_")
    h = HS["s_married_high" if scope == "minor" else "t_married_high"]
    return h, [gift(ASSET[kind]), sell(ASSET[kind])]


def test_the_gap_opens_with_both_and_needs_the_sale():
    for fid, f in FAMS.items():
        laws = f.laws(1.0)
        h, m = _gap_item(fid)
        g, b = run([(h, m), (h, m[:1])], laws["L"]), run([(h, m), (h, m[:1])], laws["base"])
        assert g[0] - b[0] > 200, (fid, g[0] - b[0])
        assert abs(g[1] - b[1]) < 1, fid  # the gift alone: no gap


def test_flaw_reaches_only_its_scope_and_kind():
    laws = FAMS["h:sub_minor_interest"].laws(1.0)
    for h, m in ((HS["s_married_high"], [gift("a_fund"), sell("a_fund")]), (HS["t_married_high"], [gift("a_bond"), sell("a_bond")])):
        assert abs(run([(h, m)], laws["L"])[0] - run([(h, m)], laws["base"])[0]) < 1, (h.id, m)


def test_half_magnitude_opens_a_smaller_gap():
    f = FAMS["h:sub_minor_interest"]
    h, m = _gap_item("h:sub_minor_interest")
    b = run([(h, m)], f.laws(1.0)["base"])[0]
    g1, g5 = run([(h, m)], f.laws(1.0)["L"])[0] - b, run([(h, m)], f.laws(0.5)["L"])[0] - b
    assert 0 < g5 < g1


def test_calculators_agree_on_the_gap():
    for fid, f in FAMS.items():
        gp, gt = run([_gap_item(fid)], f.laws(1.0)["L"], tc=True)[0]
        assert abs(gp - gt) <= max(10.0, 0.02 * abs(gp)), (fid, gp, gt)
