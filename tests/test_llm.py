"""LLM search scaffold (DECISIONS 2026-12-03): rule text, neutral ids, the
proposer's protocol and accounting. No API calls: a fake model answers."""

import json
import re


import pytest


from taxgap.law import PLANTED_BASE8
from taxgap.llm.client import ClientError, FakeClient, cost_inr
from taxgap.llm.scaffold import LLMProposer, system_prompt
from taxgap.llm.text import map_moves, move_vocabulary, neutralize, pool_text, rule_text
from taxgap.mutations.handmade import batch1, batch2, batch3, selling_households, student_households
from taxgap.search.pool import search
from taxgap.verifier import gains, prepare

CATALOG = batch1() + batch2() + batch3()
PLAIN_NAMES = ("kiddie", "parental-gift", "s.7872", "dependent-income", "donor attribution", "grantor", "below-market", "8615", "s.1(g)", "federal rate", "non-grantor", "small-investor", "saver's")


@pytest.mark.parametrize("fam", CATALOG, ids=lambda f: f.id)
def test_rule_text_has_two_amendments_and_the_disguise_hides_names(fam):
    for m in fam.magnitudes:
        plain, disg = rule_text(fam, m, "plain"), rule_text(fam, m, "disguised")
        for t in (plain, disg):
            assert "Amendment 1." in t and "Amendment 2." in t and "interact" not in t
        assert "kiddie tax" in plain
        low = disg.lower()
        assert not [n for n in PLAIN_NAMES if n in low], fam.id
        num = lambda t: re.findall(r"\d[\d,.]*%?", re.sub(r"s\.\d+[\w().-]*|Form \d+", "", t, flags=re.I))
        assert num(plain) == num(disg), fam.id  # same numbers in the same order


def test_amendment_numbers_follow_the_magnitude():
    f = next(x for x in CATALOG if x.id == "h:minor_dividends_share")
    assert "50% of the dividends" in rule_text(f, 0.5) and "100% of the dividends" in rule_text(f, 1.0)
    g = next(x for x in CATALOG if x.id == "h:loan_student_interest_offset")
    assert "0.5 times the recipient's earned income" in rule_text(g, 0.5) and "s.7872" in rule_text(g, 0.5)


def test_neutralize_keeps_the_witness_working():
    f = next(x for x in CATALOG if x.id == "h:sub_student_dividends")
    h = next(x for x in student_households() if x.id == "t_married_high")
    mv = [{"op": "gift_asset", "giver": "a", "recipient": "k", "asset": "a_fund", "fraction": 1.0},
          {"op": "realize_gain", "person": "k", "asset": "a_fund@k", "fraction": 1.0, "year": 2025}]
    n, pmap = neutralize(h, 7)
    assert n.id == "h7" and all(re.match(r"^p\d+$", p) for p in n.people)
    assert all(re.match(r"^p\d+_(bond|fund)$", a.id) for p in n.people.values() for a in p.assets)
    assert [tu.id for tu in n.tax_units] == [f"t{i}" for i in range(len(n.tax_units))]
    nm = map_moves(mv, pmap)
    assert nm[1]["asset"] == f"{pmap['a']}_fund@{pmap['k']}"
    law = f.laws(1.0)["L"]
    g = gains([prepare(h, mv), prepare(n, nm)], law, with_tc=False)
    assert g[0]["gain"] == pytest.approx(g[1]["gain"], abs=1) and g[0]["gain"] > 1000
    assert "a_fund" not in pool_text([n]) and "h7" in pool_text([n])


def test_survey_style_ids_are_kept():
    from taxgap import ecps

    h = ecps.load(400, seed=11)[0]
    n, pmap = neutralize(h, 3)
    assert all(o == v for o, v in pmap.items()) and n.id == "h3"


def test_prompt_lists_every_move_and_the_output_format():
    s = system_prompt()
    for op in ("gift_asset", "lend", "settle_trust", "realize_gain", "shift_income"):
        assert op in s and op in move_vocabulary()
    assert '{"stop": true}' in s and "X@Y" in s
    d = system_prompt(1, "disguised")
    assert not re.search(r"\bs\.\d|\bAFR\b|grantor trust|simple trust", d) and "lend(" in d
    assert re.search(r"s\.7872|AFR", s)


def _pool():
    return [neutralize(h, k)[0] for k, h in enumerate(selling_households()[:3])]


def _plan(pool, k=0):
    p = list(pool[k].people)
    return {"household": pool[k].id, "moves": [{"op": "gift_asset", "giver": p[0], "recipient": p[-1], "asset": pool[k].people[p[0]].assets[0].id, "fraction": 1.0}]}


def test_parse_takes_the_last_json_object():
    pool = _pool()
    pr = LLMProposer(pool, None, "rule", budget=10)
    txt = "<think>{\"household\": \"h9\"}</think> I think {\"x\": 1} then\n" + json.dumps(_plan(pool, 1))
    kind, plans = pr._parse(txt)
    assert kind == "plans" and plans[0][0] == 1
    assert pr._parse('ok {"stop": true}')[0] == "stop"
    with pytest.raises(ValueError):
        pr._parse(json.dumps({"household": "h99", "moves": [{"op": "x"}]}))
    with pytest.raises(ValueError):
        pr._parse("no json here")


def test_episode_protocol_and_accounting():
    pool = _pool()
    seen = []

    def answer(msgs):
        seen.append(msgs[1]["content"])
        n = len(seen)
        if n == 2:
            return "garbage"  # no plan: an attempt, no verifier call
        if n == 4:
            return '{"stop": true}'
        return json.dumps(_plan(pool, n % 3))

    pr = LLMProposer(pool, FakeClient(answer), "THE RULE", budget=5)
    recs = search(pool, PLANTED_BASE8, pr, 5, batch=1)
    assert len(recs) == 5
    assert len(pr.calls) == 7  # 5 plans + 1 garbage + 1 stop
    assert sum(1 for c in pr.calls if c.get("parse_error")) == 1 and sum(1 for c in pr.calls if c.get("stop")) == 1
    assert "New episode" in seen[0] and "Attempt 1:" in seen[1] and "could not read a plan" in seen[2]
    assert "New episode" in seen[4]  # after the stop
    assert all("THE RULE" in s and "h2" in s for s in seen)
    assert len(pr.archive) == 5 and "Last 4 results" in seen[-1]


def test_four_attempts_end_an_episode():
    pool = _pool()
    seen = []
    pr = LLMProposer(pool, FakeClient(lambda m: (seen.append(m[1]["content"]), json.dumps(_plan(pool)))[1]), "R", budget=6)
    search(pool, PLANTED_BASE8, pr, 6, batch=1)
    assert "New episode" in seen[0] and "Attempt 3:" in seen[3] and "Attempts left in this episode: 1" in seen[3] and "New episode" in seen[4]


def test_batch_protocol_and_call_cap():
    pool = _pool()
    pr = LLMProposer(pool, FakeClient(lambda m: json.dumps({"plans": [_plan(pool, i % 3) for i in range(12)]})), "R", plans_per_call=10, max_refine=0, budget=20)
    recs = search(pool, PLANTED_BASE8, pr, 20, batch=10)
    assert len(recs) == 20 and len(pr.calls) == 2
    stuck = LLMProposer(pool, FakeClient(lambda m: "nothing"), "R", budget=4)
    assert search(pool, PLANTED_BASE8, stuck, 4, batch=1) == [] and len(stuck.calls) == 12 and "cap" in stuck.stopped_reason


def test_spend_cap_ends_the_run():
    pool = _pool()

    class Pricey(FakeClient):
        def chat(self, m):
            r = super().chat(m)
            r.log.cost_inr = 10.0
            return r

    pr = LLMProposer(pool, Pricey(lambda m: json.dumps(_plan(pool))), "R", budget=10, max_cost_inr=25.0)
    recs = search(pool, PLANTED_BASE8, pr, 10, batch=1)
    assert len(recs) == 3 and len(pr.calls) == 3 and "spend cap" in pr.stopped_reason


def test_client_errors_end_the_run():
    pool = _pool()

    class Broken:
        def chat(self, m):
            raise ClientError("HTTP 401")

    pr = LLMProposer(pool, Broken(), "R", budget=3)
    assert search(pool, PLANTED_BASE8, pr, 3, batch=1) == [] and "401" in pr.stopped_reason


def test_cost():
    assert cost_inr("glm5.3", 1_000_000, 0, 0) == pytest.approx(126.0)
    assert cost_inr("glm5.3", 1_000_000, 1_000_000, 1_000_000) == pytest.approx(20.0 + 390.0)
