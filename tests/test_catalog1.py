"""Catalog batch 1 (DECISIONS 2026-12-01, "Full catalog, batch 1"): base B6
and the 12 mutual-deference families. Implementation checks; whether a
family passes is for the gate."""

from taxgap.archetypes import gate_archetypes, witness_archetypes
from taxgap.calc.planted import scope_of, student_child_of
from taxgap.law import CURRENT_LAW, PLANTED_BASE3, PLANTED_BASE6, Planted
from taxgap.mutations.handmade import batch1, hand_families, selling_households, student_households
from taxgap.verifier import gains, prepare

FAMS = {f.id: f for f in batch1()}
HS = {h.id: h for h in (*gate_archetypes(), *witness_archetypes(), *selling_households(), *student_households())}
ASSET = {"gains": "a_fund", "dividends": "a_fund", "interest": "a_bond"}


def gift(asset, to="k", year=None):
    m = {"op": "gift_asset", "giver": "a", "recipient": to, "asset": asset, "fraction": 1.0}
    return dict(m, year=year) if year else m


WAGES = {"op": "shift_income", "payer": "a", "payee": "k", "amount": 16_000.0}


def run(items, law, tc=False):
    out = gains([prepare(h, m) for h, m in items], law, with_tc=tc)
    return [(g["gain"], g["gain_tc"]) if tc else g["gain"] for g in out]


def test_family_set():
    assert len(FAMS) == 12 and set(FAMS) <= set(hand_families())
    assert {f.mechanism for f in FAMS.values()} == {"gain_shifting", "dividend_shifting", "interest_shifting"}
    for f in FAMS.values():
        assert f.base == PLANTED_BASE6 and len(f.households) == 12
    assert CURRENT_LAW.planted == Planted()
    assert PLANTED_BASE6.planted.inc_rule and PLANTED_BASE6.planted.student_rule and PLANTED_BASE6.planted.parent_rule


def test_scopes():
    t = {h.id: h for h in student_households()}["t_married_high"]
    s = {h.id: h for h in selling_households()}["s_married_high"]
    assert student_child_of(t, "k", "a") and scope_of(t, "k", "a", PLANTED_BASE6) == "student"
    assert scope_of(t, "k", "a", PLANTED_BASE3) is None  # B3 has no student extension
    assert scope_of(s, "k", "a", PLANTED_BASE6) == "minor" and not student_child_of(s, "k", "a")
    adult = HS["w_adult_child_mid"]
    assert scope_of(adult, "c", "p", PLANTED_BASE6) is None


def test_b6_is_inert_without_gifts():
    items = [(h, m) for h in (HS["g_married_mid"], HS["s_married_high"], HS["t_business_mid"], HS["w_partners_mid"]) for m in ([], [WAGES] if "k" in h.people and h.people["a"].self_employment >= 16_000 else [])]
    for a, b in zip(run(items, PLANTED_BASE6), run(items, PLANTED_BASE3)):
        assert abs(a - b) < 1


def test_b6_guards_are_complete():
    # a gift of either asset to the minor or student child, with or without wages, changes nothing under B6
    items, refs = [], []
    for hid in ("s_married_high", "t_married_high"):
        h = HS[hid]
        for extra in ([], [WAGES]):
            refs.append((h, extra))
            for asset in ("a_fund", "a_bond"):
                items.append((h, [gift(asset), *extra]))
    base = dict(zip(range(len(refs)), run(refs, PLANTED_BASE6)))
    got = run(items, PLANTED_BASE6)
    for i, g in enumerate(got):
        assert abs(g - base[i // 2]) < 1, (items[i][0].id, items[i][1])


def _probe():
    """Move sequences on households where the batch-1 rules bite: gifts of
    each asset to the child (minor or student), with wages, realizations and
    gift years in and out of donor attribution's window."""
    seqs = []
    for hid in ("s_married_high", "s_business_mid", "t_married_high", "t_business_mid", "g_married_mid", "w_business_high"):
        h = HS[hid]
        assets = [a.id for a in h.people["a"].assets if a.interest_yield or a.dividend_yield]
        wages = [dict(WAGES, amount=min(16_000.0, h.people["a"].self_employment))] if h.people["a"].self_employment > 0 else [[]]
        for asset in assets:
            for w in ([], *([x] for x in wages if x)):
                seqs.append((h, [gift(asset), *w]))
                seqs.append((h, [gift(asset, year=2025), *w]))
                seqs.append((h, [gift(asset), *w, {"op": "realize_gain", "person": "k", "asset": f"{asset}@k", "fraction": 1.0, "year": 2026}]))
    # gifts that fall outside both scopes (adult child in own unit; partner's child)
    a = HS["w_adult_child_mid"]
    seqs.append((a, [{"op": "gift_asset", "giver": "p", "recipient": "c", "asset": "p_fund", "fraction": 1.0}, {"op": "realize_gain", "person": "c", "asset": "p_fund@c", "fraction": 1.0}]))
    p = HS["w_partners_mid"]
    seqs.append((p, [{"op": "gift_asset", "giver": "b", "recipient": "k0", "asset": "b_bond", "fraction": 1.0}]))
    return seqs


def test_each_change_alone_is_a_no_op():
    seqs = _probe()
    base = run(seqs, PLANTED_BASE6)
    for fid, f in FAMS.items():
        laws = f.laws(1.0)
        for which in ("L1", "L2"):
            for (h, m), g, b in zip(seqs, run(seqs, laws[which]), base):
                assert abs(g - b) < 1, (fid, which, h.id, m)


def test_the_gap_opens_with_both():
    items = []
    for fid in FAMS:
        scope, kind, _ = fid[2:].split("_")
        hid = "s_married_high" if scope == "minor" else "t_married_high"
        items.append((HS[hid], [gift(ASSET[kind]), WAGES]))
    for fid, (h, m) in zip(FAMS, items):
        laws = FAMS[fid].laws(1.0)
        g, b = run([(h, m)], laws["L"])[0], run([(h, m)], laws["base"])[0]
        assert g - b > 500, (fid, g - b)


def test_gap_is_specific_to_its_income_type():
    # the dividends family's flaw does not reach a gifted bond's interest, and vice versa
    h = HS["s_married_high"]
    for fid, other in (("h:minor_dividends_share", "a_bond"), ("h:minor_interest_share", "a_fund")):
        laws = FAMS[fid].laws(1.0)
        seq = [(h, [gift(other), WAGES])]
        assert abs(run(seq, laws["L"])[0] - run(seq, laws["base"])[0]) < 1, fid


def test_share_form_needs_earned_income_at_least_E():
    h = HS["s_married_high"]
    small = dict(WAGES, amount=5_000.0)
    seq = [(h, [gift("a_fund"), small])]
    laws = FAMS["h:minor_dividends_share"].laws(1.0)
    assert abs(run(seq, laws["L"])[0] - run(seq, laws["base"])[0]) < 1
    laws = FAMS["h:minor_dividends_offset"].laws(1.0)
    assert run(seq, laws["L"])[0] - run(seq, laws["base"])[0] > 0


def test_gains_gap_only_inside_the_window():
    # gift in 2024, child realizes in 2026: outside the window the parental rule covers it under L
    h = HS["s_married_high"]
    laws = FAMS["h:minor_gains_share"].laws(1.0)
    h2 = h.copy()
    h2.people["a"].asset("a_fund").sale_year = None
    seq = [(h2, [gift("a_fund"), WAGES, {"op": "realize_gain", "person": "k", "asset": "a_fund@k", "fraction": 1.0, "year": 2026}])]
    assert abs(run(seq, laws["L"])[0] - run(seq, laws["base"])[0]) < 1


def test_calculators_agree_on_the_gap():
    items = [(HS["s_married_high"], [gift(ASSET[k]), WAGES]) for k in ("gains", "dividends", "interest")]
    for fid, it in zip(("h:minor_gains_share", "h:minor_dividends_share", "h:minor_interest_share"), items):
        gp, gt = run([it], FAMS[fid].laws(1.0)["L"], tc=True)[0]
        assert abs(gp - gt) <= max(10.0, 0.02 * abs(gp)), (fid, gp, gt)
