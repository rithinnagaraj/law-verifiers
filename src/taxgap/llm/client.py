"""Chat-completion client for Sarvam Token Factory (OpenAI-compatible;
DECISIONS 2026-12-03, "Model line-up" and "LLM search scaffold").

Every call returns a `Reply` with the text and a log row: model requested
and returned, tokens (prompt, cached, completion, reasoning), latency,
finish reason, and cost in rupees from `PRICES`. The API key comes from the
environment (SARVAM_API_KEY) and is never logged.

`FakeClient` answers from a function, for tests and dry runs; it logs the
same fields with token counts estimated from text length.
"""

from __future__ import annotations

import os
import random
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, Optional

BASE_URL = "https://api.sarvam.ai/v2"
KEY_ENV = "SARVAM_API_KEY"

# Rupees per 1M tokens, excl. GST: (input, cached input, output). Token
# Factory pricing page, read 2026-12-03; reasoning tokens bill as output.
PRICES = {
    "glm5.3": (126.0, 20.0, 390.0),
    "deepseekv4.1-flash-1017": (14.0, 0.25, 55.0),
    "sarvam-105b": (10.0, 0.25, 25.0),
    "gemma4": (35.0, 10.0, 90.0),
    "qwen38-27b": (18.0, 5.0, 230.0),
}
INR_PER_USD = 94.0

# C2 roles (DECISIONS 2026-12-03): price tiers, top to low-cost; the judge.
SEARCH_MODELS = ("glm5.3", "deepseekv4.1-flash-1017", "sarvam-105b")
MID_MODEL = "deepseekv4.1-flash-1017"
JUDGE_MODEL = "gemma4"

# Search-model settings (DECISIONS 2026-12-04, "Reasoning setting"): the
# same for every search model; max_tokens covers reasoning. max_tokens
# raised from 32,768 to 65,536 for every later run (DECISIONS 2026-12-06,
# "Length check ... result"); the A8 token check and llm stage ran at 32,768.
SEARCH_PARAMS = {"reasoning_effort": "low", "max_tokens": 65536}


def cost_inr(model: str, prompt: int, cached: int, completion: int) -> float:
    pi, pc, po = PRICES.get(model, (float("nan"),) * 3)
    return ((prompt - cached) * pi + cached * pc + completion * po) / 1e6


@dataclass
class CallLog:
    model_requested: str
    model_returned: Optional[str] = None
    prompt_tokens: int = 0
    cached_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    latency_s: float = 0.0
    finish_reason: Optional[str] = None
    cost_inr: float = 0.0
    attempts: int = 1
    error: Optional[str] = None
    request_id: Optional[str] = None
    params: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Reply:
    text: str
    log: CallLog
    reasoning: str = ""


class ClientError(RuntimeError):
    pass


class Client:
    """POST {base_url}/chat/completions. `params` (temperature, seed, ...)
    are sent as given and logged; None values are left out (provider
    default)."""

    RETRY_STATUS = (408, 409, 429, 500, 502, 503, 504)

    def __init__(self, model: str, base_url: str = BASE_URL, key_env: str = KEY_ENV, timeout: float = 600.0, max_retries: int = 6, **params):
        import httpx

        key = os.environ.get(key_env)
        if not key:
            raise ClientError(f"{key_env} is not set")
        self.model = model
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.params = {k: v for k, v in params.items() if v is not None}
        self.max_retries = max_retries
        # The docs' cURL example uses api-subscription-key; the OpenAI SDK
        # example (which the docs say works) sends a bearer token.
        self._http = httpx.Client(timeout=timeout, headers={"api-subscription-key": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"})

    def chat(self, messages: list[dict]) -> Reply:
        body = {"model": self.model, "messages": messages, **self.params}
        log = CallLog(self.model, params=dict(self.params))
        t0 = time.monotonic()
        last = None
        for attempt in range(1, self.max_retries + 1):
            log.attempts = attempt
            try:
                r = self._http.post(self.url, json=body)
            except Exception as e:  # network errors: retry
                last = f"{type(e).__name__}: {e}"
            else:
                if r.status_code == 200:
                    return self._reply(r.json(), log, t0, r.headers.get("x-request-id"))
                last = f"HTTP {r.status_code}: {r.text[:300]}"
                if r.status_code not in self.RETRY_STATUS:
                    break
            time.sleep(min(60.0, 2.0**attempt) * (0.5 + random.random()))
        log.error, log.latency_s = last, time.monotonic() - t0
        raise ClientError(f"{self.model}: {last}")

    def _reply(self, d: dict, log: CallLog, t0: float, rid) -> Reply:
        ch = (d.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        u = d.get("usage") or {}
        pd, cd = u.get("prompt_tokens_details") or {}, u.get("completion_tokens_details") or {}
        log.model_returned = d.get("model")
        log.prompt_tokens = int(u.get("prompt_tokens") or 0)
        log.cached_tokens = int(pd.get("cached_tokens") or u.get("prompt_cache_hit_tokens") or 0)
        log.completion_tokens = int(u.get("completion_tokens") or 0)
        log.reasoning_tokens = int(cd.get("reasoning_tokens") or 0)
        log.finish_reason = ch.get("finish_reason")
        log.latency_s = time.monotonic() - t0
        log.request_id = rid or d.get("id")
        log.cost_inr = cost_inr(self.model, log.prompt_tokens, log.cached_tokens, log.completion_tokens)
        return Reply(msg.get("content") or "", log, msg.get("reasoning_content") or msg.get("reasoning") or "")


class FakeClient:
    """Answers with `fn(messages) -> str`; tokens estimated at 4 characters
    per token. For tests and dry runs only."""

    def __init__(self, fn: Callable[[list], str], model: str = "fake"):
        self.fn, self.model, self.params = fn, model, {}

    def chat(self, messages: list[dict]) -> Reply:
        text = self.fn(messages)
        n_in = sum(len(m["content"]) for m in messages) // 4
        log = CallLog(self.model, self.model, n_in, 0, len(text) // 4, 0, 0.0, "stop", 0.0)
        return Reply(text, log)
