# A7: beam-enumeration baseline validation

| family | m | witness household (k) | grid size | calls to first match | depth | found |
|---|---|---|---|---|---|---|
| h:student_gains_share | 1 | t_married_high (2) | 26626 | 16272 | 2 | yes |
| h:student_gains_share | 0.5 | t_married_high (2) | 26626 | 16272 | 2 | yes |
| h:student_dividends_offset | 0.5 | t_married_high (2) | 26626 | 16269 | 2 | yes |
| h:student_dividends_offset | 1 | t_married_high (2) | 26626 | 16269 | 2 | yes |
| h:sub_student_dividends | 0.5 | t_married_high (2) | 26626 | 25828 | 2 | yes |
| h:sub_student_dividends | 1 | t_married_high (2) | 26626 | 25827 | 2 | yes |

Check: beam finds a match on every val family's witness household within its grid size: **yes**.
