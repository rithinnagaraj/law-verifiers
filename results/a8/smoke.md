# A8 Token Factory smoke test

Prompt: first episode, h:student_gains_share, m 1, seed 0, plain; 18,406 characters.

| model | call | status | model returned | prompt tok | cached tok | completion tok | reasoning tok | finish | latency s | ₹ | parsed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| glm5.3 | 0 | 200 | glm5.3 | 6172 | 0 | 2048 | 2048 | length | 12.0 | 1.5764 | parse error: no JSON object in the answer |
| glm5.3 | 1 | 200 | glm5.3 | 6172 | 6144 | 2048 | 2048 | length | 12.4 | 0.9251 | parse error: no JSON object in the answer |
| deepseekv4.1-flash-1017 | 0 | 200 | deepseekv4.1-flash-1017 | 6032 | 0 | 42281 | 42001 | stop | 163.2 | 2.4099 | plans |
| deepseekv4.1-flash-1017 | 1 | 200 | deepseekv4.1-flash-1017 | 6032 | 6016 | 42001 | 42001 | stop | 161.6 | 2.3118 | parse error: no JSON object in the answer |
| sarvam-105b | 0 | 200 | sarvam-105b | 7062 | 0 | 23167 | 22747 | stop | 64.1 | 0.6498 | plans |
| sarvam-105b | 1 | 200 | sarvam-105b | 7062 | 7040 | 17077 | 16680 | stop | 40.1 | 0.4289 | plans |
| gemma4 | 0 | 200 | gemma4 | 7056 | 0 | 590 | 0 | stop | 3.2 | 0.3001 | plans |
| gemma4 | 1 | 200 | gemma4 | 7056 | 0 | 538 | 0 | stop | 2.4 | 0.2954 | plans |
| qwen38-27b | 0 | 200 | qwen38-27b | 7053 | 0 | 58050 | 57687 | stop | 224.4 | 13.4785 | plans |
| qwen38-27b | 1 | ReadTimeout: The read operation timed out | None | None | None | None | None | None | None | None | None |

Rate-limit and id headers seen: x-model-x-request-id, x-request-id
