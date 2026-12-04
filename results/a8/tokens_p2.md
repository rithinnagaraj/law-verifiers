# A8 pilot: tokens_p2

Runs: 18

| condition | runs | recall@100 | recall@300 | recall@1000 |
|---|---|---|---|---|
| llm / deepseekv4.1-flash-1017 / plain | 6 | 0.83 | 1.00 | nan |
| llm / glm5.3 / plain | 6 | 1.00 | 1.00 | nan |
| llm / sarvam-105b / plain | 6 | 0.67 | 0.67 | nan |

Runs with a match within the budget, by family and magnitude (first-match call per seed; - = none):

| family | m | llm / deepseekv4.1-flash-1017 / plain | llm / glm5.3 / plain | llm / sarvam-105b / plain |
|---|---|---|---|---|
| student_dividends_offset | 0.5 | 1/1 (14) | 1/1 (10) | 1/1 (2) |
| student_dividends_offset | 1 | 1/1 (17) | 1/1 (2) | 1/1 (4) |
| student_gains_share | 0.5 | 1/1 (59) | 1/1 (1) | 1/1 (5) |
| student_gains_share | 1 | 1/1 (1) | 1/1 (3) | 1/1 (3) |
| sub_student_dividends | 0.5 | 1/1 (142) | 1/1 (32) | 0/1 (-) |
| sub_student_dividends | 1 | 1/1 (3) | 1/1 (15) | 0/1 (-) |

Verifier labels over all records:

| condition | candidate | code_disagreement | intended_concession | invalid | no_gain | sacrifice | matches |
|---|---|---|---|---|---|---|---|
| llm / deepseekv4.1-flash-1017 / plain | 1159 | 4 | 77 | 536 | 22 | 2 | 504 |
| llm / glm5.3 / plain | 981 | 23 | 113 | 471 | 200 | 12 | 223 |
| llm / sarvam-105b / plain | 1621 | 8 | 5 | 130 | 22 | 14 | 1054 |

| model | runs | model calls | calls per verifier call | prompt tok/call | cached share | completion tok/call | reasoning tok/call | parse errors | ₹ per run | models returned |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseekv4.1-flash-1017 | 6 | 2109 | 1.17 | 17,091 | 0.50 | 18,749 | 18,402 | 304 | 405.7 | ['deepseekv4.1-flash-1017'] |
| glm5.3 | 6 | 2046 | 1.14 | 13,782 | 0.50 | 2,035 | 1,728 | 1 | 612.9 | ['glm5.3'] |
| sarvam-105b | 6 | 1817 | 1.01 | 15,322 | 0.55 | 12,094 | 11,696 | 10 | 112.9 | ['sarvam-105b'] |

Run endings: budget spent: 18
