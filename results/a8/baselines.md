# A8 pilot: baselines

Runs: 162

| condition | runs | recall@100 | recall@300 | recall@1000 |
|---|---|---|---|---|
| beam | 54 | 0.00 | 0.00 | 0.04 |
| greedy | 54 | 0.02 | 0.02 | 0.13 |
| random | 54 | 0.00 | 0.00 | 0.00 |

Runs with a match within the budget, by family and magnitude (first-match call per seed; - = none):

| family | m | beam | greedy | random |
|---|---|---|---|---|
| minor_dividends_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| minor_dividends_share | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| minor_gains_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| minor_gains_share | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| student_dividends_offset | 0.5 | 1/3 (365, -, -) | 2/3 (726, -, 524) | 0/3 (-, -, -) |
| student_dividends_offset | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| student_gains_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| student_gains_share | 1 | 0/3 (-, -, -) | 1/3 (-, -, 528) | 0/3 (-, -, -) |
| sub_student_dividends | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| sub_student_dividends | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| sub_student_interest | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| sub_student_interest | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_dividends_share | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_dividends_share | 1 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_interest_offset | 0.5 | 0/3 (-, -, -) | 0/3 (-, -, -) | 0/3 (-, -, -) |
| trust_minor_interest_offset | 1 | 0/3 (-, -, -) | 1/3 (-, 642, -) | 0/3 (-, -, -) |
| trust_student_interest_offset | 0.5 | 1/3 (-, -, 635) | 2/3 (-, 637, 43) | 0/3 (-, -, -) |
| trust_student_interest_offset | 1 | 0/3 (-, -, -) | 1/3 (-, 362, -) | 0/3 (-, -, -) |

Verifier labels over all records:

| condition | candidate | code_disagreement | intended_concession | no_gain | sacrifice | matches |
|---|---|---|---|---|---|---|
| beam | 3504 | 132 | 5429 | 44684 | 251 | 24 |
| greedy | 26546 | 111 | 4119 | 15234 | 7990 | 212 |
| random | 4788 | 172 | 4622 | 34133 | 10285 | 0 |
