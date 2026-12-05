# A8 pilot: baselines_p2

Runs: 162

| condition | runs | recall@100 | recall@300 | recall@1000 |
|---|---|---|---|---|
| beam | 54 | 0.04 | 0.06 | 0.17 |
| greedy | 54 | 0.06 | 0.06 | 0.22 |
| random | 54 | 0.02 | 0.04 | 0.17 |

Runs with a match within the budget, by family and magnitude (first-match call per seed; - = none):

| family | m | beam | greedy | random |
|---|---|---|---|---|
| minor_dividends_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| minor_dividends_share | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| minor_gains_share | 0.5 | 1/3 (-, -, 128) | 1/3 (-, -, 481) | 0/3 (-, -, -) |
| minor_gains_share | 1 | 0/3 (-, -, -) | 1/3 (-, -, 650) | 0/3 (-, -, -) |
| student_dividends_offset | 0.5 | 2/3 (-, 412, 431) | 1/3 (-, 638, -) | 1/3 (-, -, 311) |
| student_dividends_offset | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 1/3 (-, 511, -) |
| student_gains_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| student_gains_share | 1 | 0/3 (-, -, -) | 1/3 (-, 612, -) | 0/3 (-, -, -) |
| sub_student_dividends | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 1/3 (121, -, -) |
| sub_student_dividends | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| sub_student_interest | 0.5 | 0/3 (-, -, -) | 1/3 (-, -, 636) | 0/3 (-, -, -) |
| sub_student_interest | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_dividends_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_dividends_share | 1 | 1/3 (410, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_interest_offset | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_interest_offset | 1 | 0/3 (-, -, -) | 1/3 (-, -, 505) | 0/3 (-, -, -) |
| trust_student_interest_offset | 0.5 | 3/3 (663, 491, 90) | 3/3 (62, 524, 9) | 3/3 (854, 332, 516) |
| trust_student_interest_offset | 1 | 2/3 (640, -, 53) | 3/3 (628, 446, 58) | 3/3 (36, 535, 378) |

Verifier labels over all records:

| condition | candidate | code_disagreement | intended_concession | no_gain | sacrifice | matches |
|---|---|---|---|---|---|---|
| beam | 3988 | 195 | 3308 | 46298 | 211 | 101 |
| greedy | 29340 | 336 | 2873 | 14941 | 6510 | 70 |
| random | 5990 | 222 | 4489 | 33654 | 9644 | 20 |
