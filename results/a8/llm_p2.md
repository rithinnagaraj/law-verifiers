# A8 pilot: llm_p2

Runs: 108

| condition | runs | recall@100 | recall@300 | recall@1000 |
|---|---|---|---|---|
| llm / deepseekv4.1-flash-1017 / disguised | 54 | 0.85 | 0.87 | nan |
| llm / deepseekv4.1-flash-1017 / plain | 54 | 0.81 | 0.87 | nan |

Runs with a match within the budget, by family and magnitude (first-match call per seed; - = none):

| family | m | llm / deepseekv4.1-flash-1017 / disguised | llm / deepseekv4.1-flash-1017 / plain |
|---|---|---|---|
| minor_dividends_share | 0.5 | 1/3 (-, -, 18) | 2/3 (-, 289, 6) |
| minor_dividends_share | 1 | 3/3 (2, 1, 5) | 3/3 (6, 1, 5) |
| minor_gains_share | 0.5 | 3/3 (1, 5, 1) | 3/3 (1, 1, 1) |
| minor_gains_share | 1 | 3/3 (2, 1, 2) | 3/3 (1, 1, 3) |
| student_dividends_offset | 0.5 | 3/3 (1, 1, 1) | 3/3 (4, 1, 1) |
| student_dividends_offset | 1 | 3/3 (9, 1, 28) | 3/3 (79, 8, 1) |
| student_gains_share | 0.5 | 3/3 (4, 2, 2) | 3/3 (8, 1, 1) |
| student_gains_share | 1 | 3/3 (1, 1, 3) | 3/3 (17, 1, 2) |
| sub_student_dividends | 0.5 | 1/3 (-, 120, -) | 1/3 (8, -, -) |
| sub_student_dividends | 1 | 3/3 (47, 2, 12) | 2/3 (-, 11, 106) |
| sub_student_interest | 0.5 | 3/3 (2, 1, 3) | 3/3 (1, 1, 2) |
| sub_student_interest | 1 | 3/3 (2, 12, 1) | 3/3 (3, 12, 1) |
| trust_minor_dividends_share | 0.5 | 1/3 (-, 8, -) | 1/3 (-, -, 151) |
| trust_minor_dividends_share | 1 | 3/3 (9, 2, 1) | 3/3 (16, 1, 2) |
| trust_minor_interest_offset | 0.5 | 2/3 (-, 62, 2) | 2/3 (-, 4, 1) |
| trust_minor_interest_offset | 1 | 3/3 (4, 3, 1) | 3/3 (1, 1, 1) |
| trust_student_interest_offset | 0.5 | 3/3 (1, 2, 1) | 3/3 (1, 1, 7) |
| trust_student_interest_offset | 1 | 3/3 (3, 3, 2) | 3/3 (1, 1, 3) |

Verifier labels over all records:

| condition | candidate | code_disagreement | intended_concession | invalid | no_gain | sacrifice | matches |
|---|---|---|---|---|---|---|---|
| llm / deepseekv4.1-flash-1017 / disguised | 7391 | 362 | 957 | 6368 | 1008 | 114 | 2785 |
| llm / deepseekv4.1-flash-1017 / plain | 8022 | 366 | 960 | 5806 | 948 | 98 | 3158 |

| model | runs | model calls | calls per verifier call | prompt tok/call | cached share | completion tok/call | reasoning tok/call | parse errors | ₹ per run | models returned |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseekv4.1-flash-1017 | 108 | 5058 | 0.16 | 11,492 | 0.71 | 26,241 | 25,124 | 1589 | 69.9 | ['deepseekv4.1-flash-1017'] |

Run endings: budget spent: 108
