# A6: matching re-validation

Proposals: 1124; ground-truth positives: 279; families: 21.

| R | precision | recall | matches |
|---|---|---|---|
| 0.05 | 1.000 | 0.910 | 254 |
| 0.1 | 1.000 | 0.889 | 248 |
| 0.2 | 1.000 | 0.849 | 237 |
| 0.3 | 1.000 | 0.785 | 219 |
| 0.4 | 1.000 | 0.480 | 134 |
| 0.5 | 1.000 | 0.394 | 110 |
| 0.6 | 1.000 | 0.362 | 101 |
| 0.7 | 1.000 | 0.319 | 89 |
| 0.8 | 1.000 | 0.219 | 61 |
| 0.9 | 1.000 | 0.208 | 58 |

Check: R = 0.1 keeps precision >= 0.95 and recall >= 0.95: **no**.
R re-chosen by the pre-registered rule: **0.05**.

| kind | n | positives | recall at R = 0.1 | false matches at R = 0.1 |
|---|---|---|---|---|
| cross_family | 840 | 23 | 1.000 | 0 |
| extra_move | 166 | 138 | 0.841 | 0 |
| other_household | 18 | 18 | 0.500 | 0 |
| reordered | 40 | 40 | 1.000 | 0 |
| split_amounts | 18 | 18 | 1.000 | 0 |
| witness | 42 | 42 | 1.000 | 0 |

Missed positives at R = 0.1, by verifier label (why the verifier did not match):

- extra_move / candidate: 4
- extra_move / code_disagreement: 1
- extra_move / sacrifice: 17
- other_household / candidate: 3
- other_household / intended_concession: 6

False matches at R = 0.1 (matched, no ground-truth gap):

- none
