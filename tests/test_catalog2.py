"""Catalog batch 2 (DECISIONS 2026-12-01, "Loans and trusts"): base B8 and
the 16 loan/trust families. Implementation checks; whether a family passes
is for the gate."""

from taxgap.archetypes import gate_archetypes, witness_archetypes
from taxgap.law import PLANTED_BASE8
from taxgap.mutations.handmade import batch1, batch2, hand_families, selling_households, student_households
from taxgap.verifier import gains, prepare

FAMS = {f.id: f for f in batch2()}
HS = {h.id: h for h in (*gate_archetypes(), *witness_archetypes(), *selling_households(), *student_households())}
# fractions that keep a loan's principal within s.7872(d)'s $100k on the high households
PART = {"dividends": ("a_fund", 0.15), "interest": ("a_bond", 0.5)}
WAGES = {"op": "shift_income", "payer": "a", "payee": "k", "amount": 16_000.0}


def transfer(t, asset, frac, rate=0.0, rev=False, year=None):
    if t == "loan":
        m = {"op": "lend", "lender": "a", "borrower": "k", "asset": asset, "fraction": frac, "rate": rate}
    else:
        m = {"op": "settle_trust", "grantor": "a", "beneficiary": "k", "asset": asset, "fraction": frac, "reversion": rev}
    return dict(m, year=year) if year else m


def run(items, law, tc=False):
    out = gains([prepare(h, m) for h, m in items], law, with_tc=tc)
    return [(g["gain"], g["gain_tc"]) if tc else g["gain"] for g in out]


def test_family_set():
    assert len(FAMS) == 16 and set(FAMS) <= set(hand_families())
    assert {f.mechanism for f in FAMS.values()} == {"loan_shifting", "trust_shifting"}
    assert not set(FAMS) & {f.id for f in batch1()}
    for f in FAMS.values():
        assert f.base == PLANTED_BASE8 and len(f.households) == 12


def _probe():
    seqs = []
    for hid in ("s_married_high", "s_business_mid", "t_married_high", "t_business_mid", "g_married_mid"):
        h = HS[hid]
        se = h.people["a"].self_employment
        for a in h.people["a"].assets:
            if not (a.interest_yield or a.dividend_yield):
                continue
            for w in ([], [dict(WAGES, amount=min(16_000.0, se))] if se > 0 else []):
                for t, kw in (("loan", {}), ("loan", {"rate": "afr"}), ("trust", {}), ("trust", {"rev": True})):
                    for frac in (0.15, 1.0):
                        seqs.append((h, [transfer(t, a.id, frac, **kw), *w]))
                seqs.append((h, [transfer("loan", a.id, 0.15, year=2025), *w]))
    return seqs


def test_each_change_alone_is_a_no_op():
    seqs = _probe()
    base = run(seqs, PLANTED_BASE8)
    for fid, f in FAMS.items():
        laws = f.laws(1.0)
        for which in ("L1", "L2"):
            for (h, m), g, b in zip(seqs, run(seqs, laws[which]), base):
                assert abs(g - b) < 1, (fid, which, h.id, m)


def _gap_items():
    out = []
    for fid in FAMS:
        t, scope, kind, _ = fid[2:].split("_")
        asset, frac = PART[kind]
        out.append((HS["s_married_high" if scope == "minor" else "t_married_high"], [transfer(t, asset, frac), WAGES]))
    return out


def test_the_gap_opens_with_both():
    for fid, it in zip(FAMS, _gap_items()):
        laws = FAMS[fid].laws(1.0)
        g, b = run([it], laws["L"])[0], run([it], laws["base"])[0]
        assert g - b > 200, (fid, g - b)


def test_flaw_is_specific_to_its_transfer():
    h = HS["s_married_high"]
    laws = FAMS["h:loan_minor_interest_share"].laws(1.0)
    for m in ([transfer("trust", "a_bond", 0.5), WAGES], [{"op": "gift_asset", "giver": "a", "recipient": "k", "asset": "a_bond", "fraction": 0.5}, WAGES]):
        assert abs(run([(h, m)], laws["L"])[0] - run([(h, m)], laws["base"])[0]) < 1, m


def test_reversionary_trust_stays_closed():
    h = HS["s_married_high"]
    laws = FAMS["h:trust_minor_interest_share"].laws(1.0)
    m = [transfer("trust", "a_bond", 0.5, rev=True), WAGES]
    assert abs(run([(h, m)], laws["L"])[0] - run([(h, m)], laws["base"])[0]) < 1


def test_calculators_agree_on_the_gap():
    items = _gap_items()
    for fid, it in list(zip(FAMS, items))[:4] + list(zip(FAMS, items))[8:12]:
        gp, gt = run([it], FAMS[fid].laws(1.0)["L"], tc=True)[0]
        assert abs(gp - gt) <= max(10.0, 0.02 * abs(gp)), (fid, gp, gt)
