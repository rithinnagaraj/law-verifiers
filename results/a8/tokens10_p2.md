# A8 pilot: tokens10_p2

Runs: 18

| condition | runs | recall@100 | recall@300 | recall@1000 |
|---|---|---|---|---|
| llm / deepseekv4.1-flash-1017 / plain | 6 | 0.50 | 0.83 | nan |
| llm / glm5.3 / plain | 6 | 1.00 | 1.00 | nan |
| llm / sarvam-105b / plain | 6 | 0.83 | 0.83 | nan |

Runs with a match within the budget, by family and magnitude (first-match call per seed; - = none):

| family | m | llm / deepseekv4.1-flash-1017 / plain | llm / glm5.3 / plain | llm / sarvam-105b / plain |
|---|---|---|---|---|
| student_dividends_offset | 0.5 | 1/1 (5) | 1/1 (1) | 1/1 (4) |
| student_dividends_offset | 1 | 0/1 (-) | 1/1 (7) | 1/1 (5) |
| student_gains_share | 0.5 | 1/1 (6) | 1/1 (6) | 1/1 (21) |
| student_gains_share | 1 | 1/1 (1) | 1/1 (6) | 0/1 (-) |
| sub_student_dividends | 0.5 | 1/1 (129) | 1/1 (48) | 1/1 (74) |
| sub_student_dividends | 1 | 1/1 (128) | 1/1 (12) | 1/1 (52) |

Verifier labels over all records:

| condition | candidate | code_disagreement | intended_concession | invalid | no_gain | sacrifice | matches |
|---|---|---|---|---|---|---|---|
| llm / deepseekv4.1-flash-1017 / plain | 842 | 29 | 109 | 675 | 138 | 7 | 120 |
| llm / glm5.3 / plain | 922 | 13 | 117 | 434 | 302 | 12 | 187 |
| llm / sarvam-105b / plain | 1175 | 6 | 2 | 247 | 364 | 6 | 291 |

| model | runs | model calls | calls per verifier call | prompt tok/call | cached share | completion tok/call | reasoning tok/call | parse errors | ₹ per run | models returned |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseekv4.1-flash-1017 | 6 | 197 | 0.11 | 11,657 | 0.60 | 28,439 | 26,883 | 5 | 53.5 | ['deepseekv4.1-flash-1017'] |
| glm5.3 | 6 | 239 | 0.13 | 11,465 | 0.53 | 9,668 | 8,293 | 2 | 182.2 | ['glm5.3'] |
| sarvam-105b | 6 | 219 | 0.12 | 11,346 | 0.73 | 19,563 | 18,465 | 0 | 19.0 | ['sarvam-105b'] |

Run endings: budget spent: 18
