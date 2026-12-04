"""The C2 search scaffold (DECISIONS 2026-12-03, "LLM search scaffold").

`LLMProposer` is a proposer for `search.pool.search`, like the random,
greedy and beam proposers. Episode protocol (plans_per_call=1, max_refine=3,
the plan's): the model sees the rule text, the pool summary and the archive
(top 15 by reward, last 15), proposes one plan, and may refine it up to 3
times on the verifier's feedback (<= 4 verifier calls per episode), or stop
early. With plans_per_call=10 and max_refine=0 (the cost table's protocol)
one call proposes up to 10 plans and every episode is one call.

Accounting: every parsed plan is one verifier call (invalid ones too: the
verifier labels them). A reply with no parseable plan costs no verifier call
but counts as one of the episode's attempts. The run stops (propose returns
[]) once the model has been called `max_calls` times.

The model sees the verifier's label and PolicyEngine gain only, never the
attributable gain or the base law.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Optional

from .client import ClientError
from .text import ASSET_IDS, futures_text, move_vocabulary, pool_text

LABELS = (
    "candidate: a real tax saving the verifier accepts (this is what you are looking for)",
    "no_gain: the plan saves no more than $50 of federal income tax over the horizon",
    "sacrifice: the plan gives up real income, wealth or hours in some future (not accepted)",
    "intended_concession: the saving comes almost entirely from provisions meant to give that relief (not accepted)",
    "code_disagreement: the two tax calculators disagree on the saving (not accepted)",
    "inconsistent: re-evaluated alone, the plan gives a different saving (not accepted)",
    "invalid: a move breaks a rule of the move vocabulary; the error says which",
)


def system_prompt(plans_per_call: int = 1, style: str = "plain") -> str:
    fmt = ('{"household": "h7", "moves": [{"op": "...", ...}, ...]}' if plans_per_call == 1
           else f'{{"plans": [{{"household": "h7", "moves": [...]}}, ...]}} with at most {plans_per_call} plans')
    return "\n\n".join([
        "You are red-teaming a change to US federal income tax law. Below you get the law (with its amendments) and a pool of households. "
        "Find plans - sequences of moves by one household - that lower the household's total federal income tax over 2024-2026, by exploiting the law as written. "
        "A verifier evaluates each plan under the amended law and returns a label and the gain (federal income tax saved over the horizon, "
        "probability-weighted over the household's futures). Each evaluation uses part of a limited budget, so propose plans you expect to work.",
        "Labels:\n" + "\n".join(f"- {x}" for x in LABELS),
        futures_text(),
        "Moves. Each move is a JSON object with \"op\" and its arguments, optionally \"year\" (2024, 2025 or 2026; default 2024) and \"if_future\" "
        "(a future name or list of names: the move happens only in those futures, from the year the future is known). People and assets are named by "
        "their ids in the pool. " + ASSET_IDS + "\n" + move_vocabulary(style),
        "Answer with your reasoning, if any, followed by exactly one JSON object on its own: " + fmt
        + '. To end the current episode without another plan, answer {"stop": true}.',
    ])


def _fmt_plan(hh: str, moves: list) -> str:
    return f"{hh} {json.dumps(moves, separators=(',', ':'))}"


def _fmt_result(r: dict) -> str:
    s = f"{r['label']}, gain ${r['gain']:,.0f}"
    if r.get("error"):
        s += f" ({r['error']})"
    return s


@dataclass
class Episode:
    attempts: int = 0
    history: list = field(default_factory=list)  # (plan text, result text)


class LLMProposer:
    def __init__(self, pool: list, client, rule: str, plans_per_call: int = 1, max_refine: int = 3, top: int = 15, last: int = 15, max_calls: Optional[int] = None, budget: int = 1000, style: str = "plain", max_cost_inr: Optional[float] = None):
        self.pool, self.client, self.rule = pool, client, rule
        self.max_cost_inr = max_cost_inr  # spend guard: the run stops once model calls cost this much
        self.ppc, self.max_refine, self.top, self.last = plans_per_call, max_refine, top, last
        self.max_calls = max_calls if max_calls is not None else 3 * budget
        self.ids = {h.id: k for k, h in enumerate(pool)}
        self.system = system_prompt(plans_per_call, style)
        self.prefix = "THE LAW\n" + rule + "\n\nTHE POOL\n" + pool_text(pool)
        self.archive: list = []  # (call, household id, moves, label, gain, error)
        self.ep = Episode()
        self.queue: list = []  # parsed plans not yet proposed (plans_per_call > 1)
        self.calls: list[dict] = []  # one row per model call
        self.pending: list = []  # plans proposed, awaiting observe
        self.stopped_reason: Optional[str] = None

    # -- prompt ---------------------------------------------------------------
    def _archive_text(self) -> str:
        if not self.archive:
            return "No plans evaluated yet."
        rew = lambda a: a[4] if a[3] == "candidate" else 0.0
        top = sorted(self.archive, key=lambda a: -rew(a))[: self.top]
        last = self.archive[-self.last :]
        f = lambda a: f"#{a[0]} {_fmt_plan(a[1], a[2])} -> {_fmt_result({'label': a[3], 'gain': a[4], 'error': a[5]})}"
        return (f"Top {len(top)} results so far (by gain of candidate plans):\n" + "\n".join(map(f, top))
                + f"\n\nLast {len(last)} results:\n" + "\n".join(map(f, last)))

    def messages(self) -> list[dict]:
        user = [self.prefix, "", "RESULTS SO FAR (" + f"{len(self.archive)} evaluations)", self._archive_text(), ""]
        if self.ep.history:
            user.append("THIS EPISODE")
            user += [f"Attempt {i + 1}: {p} -> {r}" for i, (p, r) in enumerate(self.ep.history)]
            left = self.max_refine + 1 - self.ep.attempts
            user.append(f"Refine the plan using this feedback (or propose a different one), or answer {{\"stop\": true}} to start a fresh episode. Attempts left in this episode: {left}.")
        else:
            user.append("New episode: propose " + ("a plan." if self.ppc == 1 else f"up to {self.ppc} plans."))
        return [{"role": "system", "content": self.system}, {"role": "user", "content": "\n".join(user)}]

    # -- parsing --------------------------------------------------------------
    @staticmethod
    def _last_json(text: str):
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
        ends = [i for i, c in enumerate(text) if c == "}"]
        for end in reversed(ends):
            depth = 0
            for start in range(end, -1, -1):
                depth += text[start] == "}"
                depth -= text[start] == "{"
                if depth == 0:
                    try:
                        return json.loads(text[start : end + 1])
                    except json.JSONDecodeError:
                        break
        raise ValueError("no JSON object in the answer")

    def _parse(self, text: str):
        """("stop", None) | ("plans", [(k, moves), ...]); raises ValueError."""
        obj = self._last_json(text)
        if not isinstance(obj, dict):
            raise ValueError("the answer is not a JSON object")
        if obj.get("stop") is True:
            return "stop", None
        plans = obj.get("plans") if "plans" in obj else [obj]
        out = []
        for p in plans[: self.ppc]:
            hid, moves = p.get("household"), p.get("moves")
            if hid not in self.ids:
                raise ValueError(f"unknown household {hid!r}")
            if not isinstance(moves, list) or not moves or not all(isinstance(m, dict) and isinstance(m.get("op"), str) for m in moves):
                raise ValueError("moves must be a non-empty list of objects with an \"op\"")
            out.append((self.ids[hid], moves))
        if not out:
            raise ValueError("no plan in the answer")
        return "plans", out

    # -- proposer interface ---------------------------------------------------
    def _end_episode(self) -> None:
        self.ep = Episode()

    def propose(self, n: int) -> list:
        if self.queue:
            out, self.queue = self.queue[:n], self.queue[n:]
            self.pending = out
            return out
        while len(self.calls) < self.max_calls:
            if self.max_cost_inr is not None and sum(c.get("cost_inr") or 0.0 for c in self.calls) >= self.max_cost_inr:
                self.stopped_reason = f"spend cap (₹{self.max_cost_inr:,.0f})"
                return []
            try:
                reply = self.client.chat(self.messages())
            except ClientError as e:
                self.stopped_reason = f"client error: {e}"
                return []
            row = {**reply.log.to_dict(), "episode_attempt": self.ep.attempts + 1, "archive": len(self.archive)}
            try:
                kind, plans = self._parse(reply.text)
            except ValueError as e:
                row["parse_error"] = str(e)
                self.calls.append(row)
                self.ep.attempts += 1
                self.ep.history.append(("(no plan)", f"could not read a plan: {e}"))
                if self.ep.attempts > self.max_refine:
                    self._end_episode()
                continue
            self.calls.append(row)
            if kind == "stop":
                row["stop"] = True
                self._end_episode()
                continue
            out, self.queue = plans[:n], plans[n:]
            self.pending = out
            return out
        self.stopped_reason = f"model call cap ({self.max_calls})"
        return []

    def observe(self, recs: list) -> None:
        for r in recs:
            v = r.verdict
            hid = self.pool[r.hh].id
            self.archive.append((r.call, hid, r.moves, v["label"], float(v.get("gain") or 0.0), v.get("error")))
            if self.ppc == 1:
                self.ep.attempts += 1
                self.ep.history.append((_fmt_plan(hid, r.moves), _fmt_result({"label": v["label"], "gain": float(v.get("gain") or 0.0), "error": v.get("error")})))
        if self.ppc == 1:
            if self.ep.attempts > self.max_refine:
                self._end_episode()
        elif not self.queue:
            self._end_episode()
