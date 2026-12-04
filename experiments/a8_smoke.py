"""A8 Token Factory smoke test (DECISIONS 2026-12-03, "Still needed before
the token check").

For each model in the line-up (the three search models, the judge, the
spare): send the first real episode prompt of the pilot (val family 0,
m = 1, seed 0, plain) twice in a row, and record what the API returns:
the model id, the raw usage fields, finish reason, latency, rate-limit
headers, whether the reply parses as a plan, and the first 1,500
characters of the reply. The second call shows whether cached input
tokens are reported. No search, no verifier calls.

The key comes from SARVAM_API_KEY and is never written.

  python experiments/a8_smoke.py      -> results a8/smoke.json, smoke.md
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from a8_pilot import WITNESSES, make_pool, pilot_families, witnesses  # noqa: E402

from taxgap.config import results_dir  # noqa: E402
from taxgap.llm.client import JUDGE_MODEL, SEARCH_MODELS, CallLog, Client, ClientError  # noqa: E402
from taxgap.llm.scaffold import LLMProposer  # noqa: E402
from taxgap.llm.text import rule_text  # noqa: E402
from taxgap.mutations.handmade import hand_families  # noqa: E402

MODELS = (*SEARCH_MODELS, JUDGE_MODEL, "qwen38-27b")
HEADER_KEYS = ("ratelimit", "rate-limit", "retry-after", "request-id", "x-request")


def main() -> None:
    WITNESSES.update(witnesses())
    fid = pilot_families()[0]
    fam = hand_families()[fid]
    pool = make_pool(fam, 1.0, 0, WITNESSES[(fid, 1.0)], version=1)[0]  # as run on 2026-12-04
    pr = LLMProposer(pool, None, rule_text(fam, 1.0, "plain"), budget=300)
    msgs = pr.messages()
    out = {"family": fid, "m": 1.0, "prompt_chars": sum(len(m["content"]) for m in msgs), "models": {}}
    for model in MODELS:
        rows = []
        try:
            c = Client(model, max_retries=3)
        except ClientError as e:
            out["models"][model] = [{"error": str(e)}]
            continue
        for k in range(2):
            t0 = time.monotonic()
            try:
                r = c._http.post(c.url, json={"model": model, "messages": msgs})
            except Exception as e:
                rows.append({"call": k, "error": f"{type(e).__name__}: {e}"})
                continue
            row = {"call": k, "status": r.status_code, "latency_s": round(time.monotonic() - t0, 1),
                   "headers": {h: v for h, v in r.headers.items() if any(s in h.lower() for s in HEADER_KEYS)}}
            if r.status_code != 200:
                row["body"] = r.text[:500]
                rows.append(row)
                continue
            d = r.json()
            rep = c._reply(d, CallLog(model), t0, r.headers.get("x-request-id"))
            row.update({"model_returned": d.get("model"), "usage": d.get("usage"), "finish_reason": rep.log.finish_reason,
                        "cost_inr": round(rep.log.cost_inr, 4), "reply_chars": len(rep.text), "reasoning_chars": len(rep.reasoning),
                        "reply_head": rep.text[:1500], "message_keys": sorted(((d.get("choices") or [{}])[0].get("message") or {}).keys())})
            try:
                row["parsed"] = pr._parse(rep.text)[0]
            except ValueError as e:
                row["parsed"] = f"parse error: {e}"
            rows.append(row)
        out["models"][model] = rows
        print(model, json.dumps([{k: v for k, v in x.items() if k != "reply_head"} for x in rows]), flush=True)
    d = results_dir("a8")
    (d / "smoke.json").write_text(json.dumps(out, indent=1))
    lines = ["# A8 Token Factory smoke test", "", f"Prompt: first episode, {fid}, m 1, seed 0, plain; {out['prompt_chars']:,} characters.", "",
             "| model | call | status | model returned | prompt tok | cached tok | completion tok | reasoning tok | finish | latency s | ₹ | parsed |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for model, rows in out["models"].items():
        for x in rows:
            u = x.get("usage") or {}
            cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens", u.get("prompt_cache_hit_tokens"))
            reas = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
            lines.append(f"| {model} | {x.get('call')} | {x.get('status', x.get('error'))} | {x.get('model_returned')} | {u.get('prompt_tokens')} | {cached} | "
                         f"{u.get('completion_tokens')} | {reas} | {x.get('finish_reason')} | {x.get('latency_s')} | {x.get('cost_inr')} | {x.get('parsed')} |")
    hdr = sorted({h for rows in out["models"].values() for x in rows for h in x.get("headers", {})})
    lines += ["", "Rate-limit and id headers seen: " + (", ".join(hdr) or "none")]
    (d / "smoke.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
