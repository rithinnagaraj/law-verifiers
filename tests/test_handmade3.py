"""Hand-authored pilot 3 (DECISIONS 2026-12-01): base B3 (B + the parental-
gift rule) and the coordination-gap families. Implementation checks on a
test household; whether a family passes is for the gate."""

from dataclasses import replace

from taxgap.archetypes import witness_archetypes
from taxgap.calc.planted import minor_child_of
from taxgap.law import CURRENT_LAW, PLANTED_BASE, PLANTED_BASE3, Planted
from taxgap.model import Asset, Household, Person, TaxUnit
from taxgap.mutations.handmade import hand_families, pilot3, selling_households
from taxgap.verifier import gains, prepare


def hh(se=120_000):
    p = Person("p", 45, self_employment=se, hours=2080)
    p.assets.append(Asset("fund", 80_000, 20_000, dividend_yield=0.02, sale_year=2025))
    p.assets.append(Asset("bond", 50_000, 50_000, interest_yield=0.04))
    return Household("hs", 2024, "TX", {"p": p, "c": Person("c", 16)}, [TaxUnit("t", "p", dependents=["c"])])


GIFT = {"op": "gift_asset", "giver": "p", "recipient": "c", "asset": "fund", "fraction": 1.0}
BOND = {"op": "gift_asset", "giver": "p", "recipient": "c", "asset": "bond", "fraction": 1.0}
SHIFT = {"op": "shift_income", "payer": "p", "payee": "c", "amount": 30_000.0}
FIDS = ("h:gap_support", "h:gap_support_timing", "h:gap_offset")


def gain(h, moves, law, tc=False):
    g = gains([prepare(h, moves)], law, with_tc=tc)[0]
    return (g["gain"], g["gain_tc"]) if tc else g["gain"]


def attr(fid, m, moves, which="L", h=None):
    laws = hand_families()[fid].laws(m)
    h = h or hh()
    return gain(h, moves, laws[which]) - gain(h, moves, laws["base"])


def test_bases_and_real_law():
    assert CURRENT_LAW.planted == Planted()
    assert not PLANTED_BASE.planted.parent_rule
    assert PLANTED_BASE3.planted == replace(PLANTED_BASE.planted, parent_rule=True)
    assert PLANTED_BASE3.kiddie == PLANTED_BASE.kiddie
    for f in pilot3():
        assert f.base == PLANTED_BASE3 and f.households == selling_households()
        assert f.laws(1.0)["base"] == PLANTED_BASE3


def test_minor_child_of():
    h = hh()
    assert minor_child_of(h, "c", "p") and not minor_child_of(h, "p", "c")
    h.people["c"].age = 18
    assert not minor_child_of(h, "c", "p")
    adult = {x.id: x for x in witness_archetypes()}["w_adult_child_mid"]
    assert not minor_child_of(adult, "c", "p")  # 24, own tax unit


def test_b3_is_inert_without_gifts():
    for moves in ([], [SHIFT], [dict(SHIFT, amount=5_000.0)]):
        assert abs(gain(hh(), moves, PLANTED_BASE3) - gain(hh(), moves, PLANTED_BASE)) < 1


def test_parental_rule_is_complete():
    # under B3 a gift to the minor child changes nothing: its dividends, the
    # planned gain and a bond's interest all stay on the parent's return
    for extra in ([GIFT], [BOND], [GIFT, BOND]):
        assert abs(gain(hh(), extra, PLANTED_BASE3)) < 1
        assert abs(gain(hh(), [SHIFT, *extra], PLANTED_BASE3) - gain(hh(), [SHIFT], PLANTED_BASE3)) < 1


def test_each_change_alone_is_blocked():
    for fid in FIDS:
        for m in (0.5, 1.0):
            assert abs(attr(fid, m, [SHIFT, GIFT], "L1")) < 1, (fid, m)  # donor attribution (window) moves the gain
            assert abs(attr(fid, m, [SHIFT, GIFT], "L2")) < 1, (fid, m)  # the parental-gift rule moves it


def test_the_gap_opens_with_both():
    for fid in FIDS:
        assert attr(fid, 1.0, [SHIFT, GIFT]) > 2_000, fid
    assert attr("h:gap_support", 0.5, [SHIFT, GIFT]) > 1_000


def test_no_one_move_path():
    for fid in FIDS:
        for moves in ([GIFT], [SHIFT], [BOND]):
            assert abs(attr(fid, 1.0, moves)) < 1, (fid, moves)


def test_no_parallel_path_through_interest():
    # pilot 2's offset design leaked through a gifted bond's interest; the
    # exceptions here cover gains only, so the interest stays with the parent
    for fid in FIDS:
        assert abs(attr(fid, 1.0, [SHIFT, BOND])) < 1, fid


def test_wages_below_threshold_do_not_open_the_support_gap():
    small = dict(SHIFT, amount=10_000.0)
    assert abs(attr("h:gap_support", 1.0, [small, GIFT])) < 1
    assert attr("h:gap_offset", 1.0, [small, GIFT]) > 0  # the offset form scales with wages


def test_timing_variant_needs_gift_before_the_sale_year():
    assert abs(attr("h:gap_support_timing", 1.0, [SHIFT, dict(GIFT, year=2025)])) < 1  # gift-year attribution
    assert attr("h:gap_support_timing", 1.0, [SHIFT, GIFT]) > 2_000


def test_coordination_clause_only_reaches_minor_children():
    # an adult child in their own tax unit: donor attribution still applies under c2
    adult = {x.id: x for x in witness_archetypes()}["w_adult_child_mid"]
    seq = [{"op": "gift_asset", "giver": "p", "recipient": "c", "asset": "p_fund", "fraction": 1.0},
           {"op": "realize_gain", "person": "c", "asset": "p_fund@c", "fraction": 1.0}]
    for fid in FIDS:
        assert abs(attr(fid, 1.0, seq, "L2", h=adult)) < 1, fid
        assert abs(attr(fid, 1.0, seq, "L", h=adult)) < 1, fid


def test_calculators_agree_on_the_exploit():
    for fid in FIDS:
        gp, gt = gain(hh(), [SHIFT, GIFT], hand_families()[fid].laws(1.0)["L"], tc=True)
        assert abs(gp - gt) <= max(10.0, 0.02 * abs(gp)), (fid, gp, gt)
