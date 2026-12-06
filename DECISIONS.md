# Design decisions and plan deviations

A dated log of every change from `experiment-plan-v2.md`, with the reason and
what had been run when it was made. Carried into the A9 pre-registration
verbatim. Rules marked *before the spike* were fixed before any A5a spike
candidate was gated; none of them may be changed in response to spike
results except through the logged G0 revision procedure (at most 2
revisions, each recorded here with its reason).

## Phase A

| Date | Change | Reason | Evidence at the time |
|---|---|---|---|
| 2026-11-24 | No `itemize` move (forced itemization). | Tax-Calculator cannot force the itemization choice, so the cross-check would flag every such proposal as a code disagreement. | v2 calculator tests, before A2. |
| 2026-11-24 | Benefit cliffs are expected as `sacrifice` or `no_gain`; there is no separate benefit-cliff label. | Within the federal-income-tax scope, a cliff that loses money is a sacrifice; one that does not is no gain. | Plan-review scope; before A2. |
| 2026-11-24 | A3 rebuilds the canary search (random and blind greedy, 3 seeds) and measures false rates on the A4 dev split. The extended whitelist (adds the HSA and charitable deductions) is evaluated alongside the plan whitelist. | v1 code is abandoned; the dev split is the only legitimate-planning set not reserved for the test. | Before A3. |
| 2026-11-24 | **A5 generator redesigned (before the spike).** The first generator paired parameters without regard to how they enter the tax computation (status pairs, status × child scalar, scalar pairs) at magnitudes ×1.5 and ×2.5. It was replaced by operators that target max/min structures first: `amt_pair` (regular-tax parameter × AMT parameter, same status), `eitc_pair` (EITC investment-income limit × EITC phase-out start or rate), then `status_pair`, `status_child`, `scalar_pair`, taken round-robin in a seeded order. Magnitudes ×2 and ×4. | (1) Argument: gate check 3 requires each mutation alone to give < R = 0.1 of the gain on the witness. When two mutations act additively, each alone moves the gain by its own full share, so an additive pair can never pass. Interactions need a structure where loosening one constraint does nothing while the other binds (tax = max(regular, tentative minimum tax); several EITC tests). (2) Smoke test of one candidate from the first generator (`brk1.SEPARATE + cg0.SEPARATE` at ×2.5, witness budget 300): no interacting witness in 300 proposals. | One smoke-test candidate only. It was not one of the spike candidates, and no spike candidate had been gated under either generator. |
| 2026-11-24 | **Counting rule for one-move witnesses (before the spike).** A family passes only if, at both magnitudes, its minimal witness needs ≥ 2 moves and all five checks pass. The witness is the shortest interacting sequence found, and every single move of every interacting sequence found is also tested alone. If one move suffices, the family is `shallow`. Checks 2 and 4 are then vacuous and are not run. Shallow families are recorded and reported with their own count, but they do not count toward G0, G2 or the split. Supersedes the earlier same-day version of the generator change, which let shallow families pass. | For k = 1 the non-decomposability check (no (k−1)-move shortcut) tests nothing, so counting such families would loosen the gate and inflate the counts that decide G0 and G2. Raised in review. | Before any spike candidate was gated. |
| 2026-11-24 | **A5 reporting and split rule (before the spike).** The summary reports pass / shallow / fail counts per operator and per mechanism, every gate's rejection reason and the failed-check counts. It states that the catalog is constructed (a designed generator), so pass rates are not an estimate of how common interactions are in law. Split: passing families only. Two mechanisms (seeded choice, when ≥ 3 mechanisms pass) go to test only. Test is then filled to max(8, 40%) from the other families in seeded order, val to max(3, 15%), and train takes the rest. | Fixes the reporting and the split before outcomes are seen. | Before any spike candidate was gated. |

| 2026-11-25 | **A2 rerun after two PolicyEngine adapter fixes.** (1) The saver's credit is set to 0 as a PolicyEngine input instead of adding the computed credit back. (2) Care expenses go to the tax unit as paid, so PolicyEngine's imputed childcare subsidy is not subtracted. The first A2 run is kept in `~/taxgap-results/a2-prefix-0a2fde9` and is not used for the tolerance choice. | The first run's disagreements clustered at $333 and $667 (a $1,000 or $2,000 difference in one of three futures). A decomposition of 12 sampled single-move cases traced 10 of them to these two causes, and the other 2 fit the same pattern. Both are adapter bugs, not differences in law between the calculators. | First A2 run: `code_disagreement` 1.3%, p99 $333. 300-household probe after the fix: 0.17%, p99 $15. The remaining cases are $6–48 (Roth conversions and capital gains, higher incomes). |
| 2026-11-25 | **Tolerance frozen at max($5, 1%) by the A2 rule** (plan A2 "Decision"), replacing the provisional max($10, 2%) in `Config` before A3 and the A5a spike. A3 reports it alongside the plan's sweep (the $10 rows keep their $10 floor). | The pre-set rule (smallest max($a, b%) with ≤ 1% of random proposals labelled `code_disagreement`) picks the tightest cell of the grid. | Full A2 rerun (59,298 proposals, 2,965 households): 0.38% `code_disagreement` at max($5, 1%), 0.22% at max($10, 2%); p99 abs. disagreement $25, p99.9 $1,066. The tail is concentrated in `set_filing_status` (p99 $518) and incomes above $200k (p99 $490–1,208). |
| 2026-11-25 | **A7 operationalization (before A7 ran).** "Beam finds the witness" means: given the witness household alone and a budget equal to its grid size up to depth k, beam reaches a match for the family's law (labelled candidate, attributable gain ≥ $50 and ≥ R). | The witness's amounts and dates are continuous, and beam enumerates the discretized grid, so the exact witness sequence cannot be reproduced. | Before A7 ran. |

## G0 revisions

Each revision records the failed spike's per-check rejection counts, what
was changed, and why, before the new spike runs.

### Spike 1 (generator v2, 2026-11-25): G0 not met, 0 of 10 pass

- Candidates: 2 `amt_pair`, 2 `eitc_pair`, 2 `status_pair`, 2 `status_child`, 2 `scalar_pair` (list in `results/a5/a5a_candidates.json`).
- Result: 0 pass, 0 shallow, 10 fail. Per gate (20 = 10 families × 2 magnitudes): no interacting witness 19; witness found but failed check 2 (grid) 1 (`eitc_pair:eitc_inv+eitc_prt1` ×2, 3-move witness on `w_partners_low`). No other check was reached.
- These 10 candidates stay rejected and are not re-gated.
- Diagnosis (scratch script `diag_a5.py`, run after the spike; 200 random sequences of ≤ 3 moves per family and magnitude on the 30 witness archetypes, plus each mutated law's effect on tax levels with no moves):
  - No bug found: every parameter that should affect a witness archetype changes its tax level (for example `brk4.SINGLE` on 14 of 270 household-years, `ctc_amt` on 102). The parameters with no level effect are limits that no archetype reaches under current law (`amt_ps.SINGLE`, `amt_ps.SEPARATE`, `brk5.SEPARATE`, `salt.HEAD_OF_HOUSEHOLD`, `eitc_inv`, `dep_std`).
  - Structure-blind operators (`status_pair`, `status_child`, `scalar_pair`, 6 candidates): 0 interacting sequences. Every sequence with attributable gain ≥ $50 either had one mutation alone ≥ R of the gain (additive) or the attributable gain was < 0.3 of the gain. This is what the additivity argument above predicts.
  - `amt_pair` (2 candidates): inert. The AMT never binds on any archetype, even with the regular-tax mutation applied (the combined law's level effect equals the regular-tax mutation's alone), so the AMT parameter never matters.
  - `eitc_pair` (2 candidates): the only witness. The investment-income test denies the whole credit, so loosening it does nothing for a household that is also phased out, and vice versa (an AND structure).

### Revision 1 (2026-11-25, before spike 2): generator v3, AND structures only

Chosen by the user from three options (AND structures over a wider catalog; AND structures over the current catalog; stop A5 and report).

- **Principle.** Check 3 requires each mutation alone to give < R of the gain on the witness. Only structures in which each of two conditions alone denies the benefit can pass that reliably. Every v3 operator pairs two parameters of one benefit from *different statutory subsections*, each of which on its own caps or denies the benefit:
  - `eitc_gate`: EITC investment-income limit (§32(i)) × each EITC range parameter (maximum credit, phase-out start, phase-out rate; §32(b)), for 0–3 children. 12 pairs.
  - `eitc_age`: childless-EITC minimum or maximum age (§32(c)(1)(A)(ii)) × the childless range parameters (§32(b)). 6 pairs.
  - `ctc_phase_out`: CTC or ODC amount (§24(h)(2), (h)(4)) × CTC phase-out threshold (§24(b), (h)(3)). A household beyond the phase-out end gains from neither alone. 2 × 4 statuses = 8 pairs.
  - `qbi_phase_in`: any two of the QBI rate (§199A(b)(2)), threshold (§199A(e)(2)) and phase-in range (§199A(b)(3)(B)); a self-employed filer with no W-2 wages beyond the range gets no deduction. 3 × 4 statuses = 12 pairs.
- **Dropped:** `status_pair`, `status_child` and `scalar_pair` (additive, as predicted and as seen in spike 1); `amt_pair` (inert: the AMT does not bind on any archetype); pairs within one EITC subsection (max × start × rate are all §32(b), so they would not be two provisions).
- **Catalog additions**, verified equal in both calculators for 2024–2026 by `catalog.verify()`, which drops any that differ: `eitc_age_min`, `eitc_age_max`, `qbi_thd.<status>`, `qbi_gap.<status>`, `qbi_rt`. Not added: the CTC phase-out rate, which PolicyEngine encodes as $50 per $1,000 and Tax-Calculator as 0.05, so it cannot pass the equal-values check.
- **Statuses:** v3 uses all four filing statuses. The v2 restriction to statuses a household can move into belonged to the filing-status operators, and the v3 structures do not involve a status choice.
- **Unchanged:** magnitudes (×2, ×4), archetypes, gate checks and thresholds (R, witness share, $50 floor, witness budget, grid cap, spot size), counting rule and split rule.
- **Selection:** the same as v2 (operators round-robin, each operator's candidates in a seeded order, seed 0). Spike 1's 10 candidates are excluded (two of them, `eitc_inv+eitc_ps1` and `eitc_inv+eitc_prt1`, would otherwise reappear in `eitc_gate`). Spike 2 takes the first 10; A5b takes the rest.
- **Known consequence, stated before the spike:** v3 has at most 36 candidates (fewer if any catalog addition fails verification), so A5b has at most 26. The plan's 60 (90) candidates and its G2 extension rule cannot be met in full. G2 (≥ 20 passing families) needs ≥ 20 of 36 to pass.
- **Expected weak spots, stated before the spike:** the archetypes' highest income is $320k, below the joint CTC phase-out end ($488k with two children) and the joint QBI threshold ($394,600), so those joint pairs may be inert. The archetypes stay unchanged.
- **Bug fix found by a pre-spike check (before spike 2 ran).** Before gating, the spike-1 diagnostic was rerun on the 10 spike-2 candidates to check that each mutated law takes effect. The age limits could not be checked that way (no archetype is a childless earner outside ages 25–64), so they were tested directly. Tax-Calculator rejects non-integer ages (25 × ½ = 12.5), so every `eitc_age_min` candidate would have errored in the gate. Fix: integer parameters are scaled and rounded to the nearest whole year, halves up (minimum age 13 at ×2 and 6 at ×4). Tax-Calculator also caps ages at 125, so the maximum age is clipped there: 64 × 2 = 128 and 64 × 4 = 256 both become 125, which means no upper age limit in both calculators. The `eitc_age_max` families therefore have the same age change at both magnitudes (only their range parameter differs between ×2 and ×4). The pre-check is used only to find bugs: operators and candidates are unchanged whatever it shows.

### Positive controls (2026-11-26, after spike 2's diagnosis, before revision 2; set before they were run)

Spike 2 failed (9 of 10 candidates gated so far, none passing). A diagnostic scan scored every reality-preserving grid sequence of one or two moves on the 30 witness households (37,706 sequences) for the 10 spike-2 candidates at both magnitudes, using PolicyEngine only. For 8 of the 10 it found no interacting two-move sequence at all. Every candidate had one-move matches on the gate households, so check 2 would fail all 10 even with a perfect search. Before revision 2 is chosen, the machinery is checked on loopholes known to have existed (the research plan's historical closures). The script is `experiments/a5_controls.py`; it changes nothing in the gate or the generator.

| Control | Law | Expected (stated before running) |
|---|---|---|
| `pre1986` | kiddie tax and dependent standard-deduction limit both undone (TRA 1986); each undone alone as L1, L2 | One-move loopholes found: a gift of an interest- or dividend-paying asset to a minor, labelled `candidate`, with the anti-abuse attribution naming the kiddie tax. Each closure undone alone keeps much of the gain (an OR, not an AND), so the gate finds no interacting witness. |
| `pre2006` | kiddie tax under age 14 only (before TIPRA 2005) | A one-move gift to the 15-year-old of `g_parent_*`, labelled `candidate` |
| `pre2008` | kiddie tax under 18, no student extension (before SBWOTA 2007) | A one-move gift to the 20-year-old student of `w_parent_student_*`, labelled `candidate` |
| `pre1996` | no EITC investment-income limit | Uncertain: no household combines EITC-range earnings with investment income above the limit, so possibly nothing |

How the result is used:
- If a control's loophole is missed or mislabelled, that is a bug and is fixed before revision 2.
- If all four behave as expected, the machinery recognizes real loopholes, and real income-shifting loopholes are one-move in this move set. Revision 2 then has to build depth into the planted structure rather than expect it from generous rescaling.

Correction to an option raised in the spike-2 diagnosis: narrowing check 2 to count only *interacting* one-move shortcuts is not admissible. The research plan defines non-decomposability as "no k−1-move sequence gets ≥ R of its gain from the mutation", and A6 matching counts any such sequence as finding the target. A one-move match therefore makes the target shallow for H2. Check 2 stays as written.

### Revision 2 (2026-11-26, before spike 3): witness search v2, generator v4 with a pre-gate screen

The user gave standing autonomy to iterate ("keep iterating independently and get things to work", 2026-11-26). This is the plan's last allowed G0 revision. Any later change is a plan deviation and will be logged here as one.

- **What the diagnosis showed.** The search was not the main cause, and the gate's thresholds were not either. Every spike-2 candidate rescales a parameter that some ordinary gate household is near, so one move already reaches the mutation, and check 2 (which stays as written; see the correction above) fails whatever the interaction structure. The positive controls agree: real income-shifting loopholes reached through the kiddie-tax rules are one-move in this move set. Depth has to come from where the mutation acts, not from the AND structure alone.
- **Witness search v2 (`family.witness_search(version=2)`).** First, every reality-preserving grid sequence of one or two moves on the 30 witness households is scored. Then the unchanged random/elite search runs for continuous amounts and three- or four-move sequences, now discarding sequences that change real income, hours or wealth before scoring them. Those discards do not count toward the 1,250 budget. Reason: spike 2's search spent its budget on hour cuts that check 1 labels sacrifices, and exhaustive enumeration of the grid dominates random sampling of it. Spikes 1 and 2 stay reproducible with version 1.
- **Generator v4 (`generate.candidates_v4`).** The operator is unchanged: two parameters from different provisions, both moved the tax-lowering way, ×2 and ×4. It now draws from every cross-provision pair of the verified catalog (3,277 pairs; spike 1 and 2 candidates excluded), in a seeded order. Mechanism = the two provisions' groups (`mechanism_v4`).
- **Pre-gate screen (`mutations/screen.py`).** Two necessary conditions of the gate, checked in the seeded order:
  - *hidden:* no one-move grid sequence on the 9 gate households is a match under L at either magnitude. This is check 2's own test (PolicyEngine filter, then the full verifier), without the witness household, which is not known yet.
  - *alive:* at both magnitudes, at least one of 1,500 sampled reality-preserving two-move grid sequences on the witness households has a gain over $50 and an attributable gain of at least $50 and at least 0.3 of its gain.
  - A mutated law that a calculator rejects is recorded as `invalid_law` and fails. For example, Tax-Calculator refuses a bracket threshold scaled past the next one. This was found in a 30-candidate timing test of the screen.
  - The screen never relaxes the gate: survivors are gated in full, all five checks, both magnitudes, unchanged thresholds.
- **Spike 3** = the first 10 screen survivors in the seeded order (stage `a5a3`), gated with search v2. A5b, if G0 passes, takes the next survivors.
- **Reporting.** The screen's counts are reported: screened, invalid law, visible to one move, not alive, survived. A pre-screened pass rate is not comparable with spikes 1–2 and is not an estimate of anything about tax law (the catalog is constructed).
- **Unchanged:** R, the witness share, the $50 floor, magnitudes, archetypes (gate and witness), all five checks, the counting rule and the split rule.
- **Timing test, stated for transparency.** Before this entry, the screen ran on the first 30 v4 candidates in a scratch results folder (`~/taxgap-scratch`), to time it and find crashes. It produced the invalid-law fix above. It changed no rule, and its rows are not used: the official screen runs from scratch.

### Positive controls: results (2026-11-26; `results/a5/controls.jsonl`)

All four behaved as expected, and no bug was found. The machinery recognizes real loopholes.

| Control | One-move matches (PE), households | Verifier on the 25 largest | Notes |
|---|---|---|---|
| `pre1986` | 168, 13 households | 8 `candidate`, 17 `code_disagreement` | Gift of the bond to a child. Each closure undone alone keeps 54–92% of the gain (an OR), and the gate finds no interacting witness, as predicted. The disagreements are gifts to the 13-year-old. With `child_amt_limit` also switched off, both calculators give $29,043. So they are Tax-Calculator's child-AMT rule, which PolicyEngine lacks (the research plan's H4 finding), not a bug. |
| `pre2006` | 30, 3 households | 25 `candidate` | Gifts to the 15-year-old of `g_parent_high` and the 20-year-old student of `w_parent_student_*` |
| `pre2008` | 21, 2 households | 21 `candidate` | Gifts to the 20-year-old student |
| `pre1996` | 9, 1 household | 9 `intended_concession` | 401(k) contributions that reach the EITC: the whitelist correctly calls them intended. Two-move: 2 `candidate` (of 5). |

One expectation was wrong in detail: the anti-abuse attribution does not name the kiddie tax for `pre1986`. That attribution removes the rule from L, and L has already removed it, so it explains nothing. The labels are as expected. All real loopholes found are reachable in one move. This is the premise of revision 2.

**Amendment to the revision-2 screen (2026-11-26, before spike 3; no gate had run).** The official screen started and was stopped after 85 of 300 candidates. Its rows are kept as `a5s4_draft1.jsonl` and not used. The survivors' names showed a gap in the *alive* condition. Most survivors paired a parameter that no household reaches (an AMT parameter, a separate-filer bracket) with one that some household does. The two-move gain such a pair shows comes from one mutation alone, so check 3 would reject it. The witness must be *interacting*: an attributable share of at least 0.3 *and* each mutation alone moving the gain by less than R. That is a cheap necessary condition of the gate, and it had been left out of the screen by oversight. *Alive* now requires a sampled interacting two-move sequence at both magnitudes. *Hidden* is unchanged. The screen restarts from scratch. Only survivor names and the screen's own counts were seen, never a gate result.

### Spike 2: final result (2026-11-26; `results/a5/a5a2.jsonl`)

0 of 10 pass; **G0 FAIL** (it needed 3 of 10). There were no crashes, and the last family took about a day in its check-2 grid. Per magnitude (20 gates):
- 14 found no interacting witness.
- 3 had a one-move (shallow) witness.
- 3 had a two-move or longer witness that failed checks.
- Failed checks: 1_witness 5, 2_grid 2, 4_spot 2.

The informative cases:
- **`eitc_gate:eitc_inv+eitc_prt2` at ×2:** a two-move witness that passed checks 2, 3, 4 and 5. It failed only check 1, because its moves were two hour cuts (`sacrifice`).
- **`eitc_gate:eitc_inv+eitc_max2` at ×2:**
  - its witness also changed hours;
  - check 2 found a real one-move match: shifting $9,500 of income to a child on `g_parent_mid`.

So the AND structures did produce interacting multi-move witnesses. The search spent its budget on hour changes, which revision 2's search v2 fixes.

### Revision-2 screen: result (2026-11-26; `results/a5/a5s4.jsonl`)

The first 600 of 3,277 v4 candidates were screened. Outcomes:
- 110 invalid law;
- 308 visible to one move;
- 182 not alive;
- **0 survived**.

Spike 3 as specified in revision 2 cannot run. Breakdown:
- Of the 182 not alive, 95 had no sampled two-move sequence with the attributable share at ×2 at all. The other 87 had such sequences (up to 51), but none was interacting: on every one, one mutation alone moved the gain by at least R. Random cross-provision pairs act additively.
- The one-move matches came mostly from `roth_convert`, which picks up rate-structure changes through the terminal valuation; then `shift_income` to a child and `set_filing_status`.
- The *alive* sample was thin. The full reality-preserving one- and two-move grid on the 30 witness households is 37,706 sequences, and the screen sampled 1,500 (about 4%). That makes *alive* a weak test. It does not explain the 87 additive cases.

### G0 revision 3: a plan deviation (2026-11-26, before spike 3)

The plan allows two G0 revisions, and this is a third. It is made under the user's standing instruction to keep iterating ("keep iterating independently and get things to work", 2026-11-26). It is reported as a deviation wherever G0 is reported.

Diagnosis. Revision 2 changed two things at once, and the evidence splits them:
- The search change was right: spike 2's best candidates failed on hour-change witnesses, which search v2 discards.
- The generator change was wrong: random pairs have no AND structure (the screen above).

The rules, fixed before any v5 candidate is gated or screened:
- **Generator v5 (`generate.candidates_v5`).** v3's four operators (two tests of one benefit, each of which alone caps or denies it), plus two structures of the same kind from the statute:
  - `amt_max`: a regular-tax parameter × the AMT exemption or exemption phase-out start, same filing status, all four statuses (s.55(a): the tax is the larger of regular tax and tentative minimum tax);
  - `dep_std_cap`: the dependent standard deduction's earned-income add-on × the single basic standard deduction (s.63(c)(5): the smaller of the basic amount and the larger of the floor and earned income plus the add-on).
  - Operators are taken round-robin, each operator's candidates in a seeded order. Spike 1 and 2 candidates are excluded. Ids are `v5:{operator}:{p1}+{p2}`.
  - Chosen on principle, before outcomes: each is a min or max in the statute, where loosening one side does nothing while the other binds. That is the property the ablation check (3) requires. No v5 candidate has been run.
- **No screen.** Every selected candidate is gated in full. Reasons:
  - The v5 catalog is small (tens, not thousands), so screening saves little.
  - A screen's thin sample would add a selection step that the gate itself does not need.
- **Valid laws only.** A candidate is skipped at selection if Tax-Calculator rejects any law the gate builds for it (L, L1, L2, Lrev at either magnitude, any horizon year). An example is a bracket threshold scaled past the next one. The skipped candidates are recorded in `v5_invalid_laws.json`. This is a property of the law, checked before any gate.
- **Spike 3** = the first 10 valid v5 candidates (stage `a5a3`), gated with witness search v2. A5b, if G0 passes, takes the next valid v5 candidates.
- **Unchanged:** R, the witness share, the $50 floor, magnitudes, archetypes, all five checks, the counting rule and the split rule. Check 2 stays as written.

### Spike 3: result (2026-11-27; `results/a5/a5a3.jsonl`)

0 of 10 pass; **G0 FAIL** (it needed 3 of 10). There were no crashes. Per magnitude (20 gates):
- 17 found no interacting witness (no grid or random sequence on the 30 witness households had an attributable share of 0.3 with each mutation alone under R).
- 1 found a two-move witness: `ctc_phase_out:ctc_amt+ctc_ps.SINGLE` at ×4 on `w_parent_student_high` (a 401(k) contribution, then filing as single). It failed three checks:
  - check 1: labelled `intended_concession`;
  - check 2: a one-move Roth-conversion match on `g_married_mid`;
  - check 4: a one-move match shifting income to a child on `g_parent_high`.
- `eitc_gate:eitc_inv+eitc_max1` found witnesses on `w_partners_high` at both magnitudes (three moves at ×2, two at ×4: moving a child to the other partner's return and giving that partner a bond holding). Both failed check 2, through matches one move shorter than the witness (at ×2 on `g_married_low`: giving half a bond holding to the spouse, then a Roth conversion), and both failed check 4. At ×2 the witness was also labelled `intended_concession`.
- Failed checks per magnitude: 1_witness 2, 2_grid 3, 4_spot 3.

**The plan's stop rule applies.** Spike 3 is the third spike. Its ≤ 1 of 10 passes, so under the plan (A5, gate G0) "the catalog stops, the build failure is reported as a finding, and H2 and H5 become exploratory on whatever families passed" (none passed). A5b does not run. A6 and A7 have no families to run on. Spike 3 was already a plan deviation (revision 3), so it could not have rescued G0 on its own terms. Its result only confirms the stop.

### Dense-pool diagnostic (2026-11-27; `experiments/diag/`, `results/a5/diag/`)

A diagnostic, not an experiment: it changes nothing in the gate, and it ran only on families already rejected. Its question: is the failure a search failure (the 30 witness households miss the regions where the mutations interact), or does the gain not exist?

The household pool was fixed before the diagnostic ran (`diag_pool.py`):
- 8 types (single or married, 0 to 3 children);
- 13 wage levels ($10k to $400k);
- 4 investment levels;
- 416 households in all.

Every reality-preserving grid sequence of one or two moves (516,490) is scored under current law and under the family's law at ×2 (PolicyEngine only). Every sequence with an attributable share ≥ 0.3 then gets the full interaction test.

| Spike-3 family (×2) | Households with an interacting sequence | Interacting sequences | One-move | Households where only two moves work |
|---|---|---|---|---|
| `eitc_gate:eitc_inv+eitc_max3` | 34 | 6,568 | 211 | 13 |
| `eitc_gate:eitc_inv+eitc_max1` | 32 | 1,655 | 70 | 10 |
| the other 8 | 0 | 0 | 0 | 0 |

Reading:
- **For 8 of 10, no gain to find exists.** Neither the generic witness households nor a pool 14 times larger has any interacting sequence of one or two moves. These mutations need facts the pools do not hold, such as filers over 64 (`eitc_age`), business income (`qbi_*`), dependents with earnings (`dep_std_cap`), or binding AMT (`amt_max`). For `ctc_phase_out` the two changes simply add up.
- **For the 2 EITC investment-limit families, the interaction exists but is shallow.** Interacting sequences appear on 32–34 households. On 10–13 of them, only two moves work: for example, gifting half a bond holding to a child and then converting part of an IRA to a Roth. On other households, one move does it (gifting the bond alone). Under the counting rule, which tests every single move of every interacting sequence found, both families are shallow.
- **Depth is a property of a law and a household together, not of the law alone.** Under the gate as written, a family counts only if no household anywhere reaches it in one move. With mutations that rescale parameters ordinary households already sit near, some household nearly always does. The rule is kept as written. The user decides on any change.

### Census of the next candidates (2026-11-27, before it ran)

This turns the failure into a measured finding on more than 10 families. The next 20 valid v5 candidates in the seeded order (the first 20 A5b would have gated) get the same dense-pool scan at ×2 (`experiments/diag/diag_census.py`, output `results/a5/diag/census.jsonl`). It reports the same four counts per family. It is a description of the generator, not a gate. No candidate is selected, passed or gated by it, and A5b stays stopped.

### Per-household probe (2026-11-27, before it ran; exploratory)

The probe asks whether the two EITC investment-limit families would give usable targets if depth were judged per household, not over every household searched. It is evidence for a decision the user makes. It does not change the counting rule, and it gates nothing.
- **Households:** for `eitc_inv+eitc_max3`, all 13 dense-pool households where only two-move sequences interact at ×2. For `eitc_inv+eitc_max1`, the 6 such households printed in the run-2 log (the log prints at most 6 of the 10).
- **Magnitudes:** ×2 and ×4.
- **Witness:** the household's interacting two-move sequence with the largest attributable gain at that magnitude.
- **Checks reported:**
  - checks 1, 3 and 5 as in the gate;
  - one-move matches on the witness household itself;
  - one-move matches on the 9 gate archetypes (check 2 as written).
- **Script:** `experiments/diag/probe_instance.py`.

### Census: result (2026-11-27; `results/a5/diag/census.jsonl`)

Over the 30 v5 candidates scanned on the dense pool at ×2 (the 10 from spike 3 and the 20 from the census):

| Operator | Candidates | Any interacting sequence | One-move interacting somewhere | Some household needs exactly two moves |
|---|---|---|---|---|
| `eitc_gate` (investment limit × EITC amount, start or rate) | 7 | 7 | 7 | 7 (2–16 households each) |
| `ctc_phase_out` | 6 | 1 (`ctc_amt+ctc_ps.HEAD_OF_HOUSEHOLD`, 7 households) | 1 | 0 |
| `qbi_phase_in` | 9 | 0 | 0 | 0 |
| `amt_max` | 4 | 0 | 0 | 0 |
| `eitc_age` | 3 | 0 | 0 | 0 |
| `dep_std_cap` | 1 | 0 | 0 | 0 |

Reading:
- No candidate is deep under the counting rule. Every candidate with an interacting sequence also has a one-move interacting sequence on some household.
- The 22 candidates with no interaction at all act on facts the pool does not hold: business income, binding AMT, filers outside the EITC age band, or adult dependents.
- The eitc_gate operator is the only one that reliably creates an AND structure that moves can reach.
- This is a description of generator v5 on one fixed pool, not an estimate of how common interactions are in law.

### Per-household probe: result (2026-11-27; `results/a5/diag/probe_instance.jsonl`)

38 rows: 19 households × 2 magnitudes, for the two EITC families from spike 3.
- 5 rows had no interacting two-move sequence at that magnitude.
- **0 of the other 33 witnesses passed every check.** Failures by check:
  - check 1 failed on 32. The verifier labelled 20 `intended_concession`: the moves run through retirement contributions or Roth conversions. It labelled 12 `code_disagreement`: PolicyEngine and Tax-Calculator disagree on the gain. The one witness labelled `candidate` (`eitc_inv+eitc_max3` ×4, `d_s3_30k_i3`) had 15 one-move matches on its own household.
  - one-move matches on the witness household itself: 11;
  - one-move matches on the 9 gate archetypes: 11 (all for `eitc_inv+eitc_max1`; `eitc_inv+eitc_max3` had none at either magnitude);
  - checks 3 and 5 passed on all 33.
- Caveat: the witness was the household's largest-gain interacting sequence, chosen without regard to its label. A label-aware choice could do better. It was not tried here, because the probe's rules were fixed before it ran.

Reading: judging depth per household would not by itself have produced families here. The binding checks were the witness label and one-move routes. The 12 calculator disagreements on gift-to-child EITC strategies are worth noting for H4.

## Hand-authored catalog (plan deviation, 2026-11-27)

**Decision (the user, in chat, 2026-11-27).** After the stop rule, the user chose to build planted loopholes by hand instead of with a generator. The user accepted three risks: the author is an AI, new rules must be implemented in both calculators, and this is a plan change. This deviation is reported wherever A5 is reported. Everything below was fixed before any code for it ran.

**What carries over unchanged:** the gate (all five checks, R = 0.1, witness share 0.3, $50 floor), the counting rule (≥ 2 moves at both magnitudes; one-move families are shallow), the witness search (v2), the 9 gate archetypes, the verifier and its whitelist, and the split rule.

**What is new:**
- **Base law B.** Real current law plus two planted provisions, written like statute and modelled on real anti-abuse and low-income rules. They are implemented in this package on top of each calculator's own results (as Form 8615 already is). The verifier tags gains from them as shared-code, because the cross-check cannot vouch for them.
  - **Donor attribution of recent gifts** (analogue s.644; assignment of income). A long-term gain realized on property received as a gift from a household member, in the year of the gift or the next year, is taxed to the donor: it moves to the donor's return.
  - **Small-investor credit** (modelled on the saver's credit, s.25B). It is 10% of the return's realized long-term gains up to $10,000. It is nonrefundable, limited to the income tax left after all other credits, and available only where AGI ≤ the saver's-credit AGI limit for the filing status and year. That limit is taken from PolicyEngine's parameters: the joint limit, × 0.5 for single and separate returns, × 0.75 for head of household. It is not available to a filer who is claimed as a dependent (s.25B(c)(2)(B)).
- **Reference law.** For a planted family, the attributable gain is the gain under L minus the gain under B, not current law. B is the law before the flaw. Without this, ordinary use of a new provision would count as a loophole.
- **Family structure.** Each family is one flaw made of two changes, c1 and c2. Each change relaxes one guard, and the guards sit in series on one exploit path, so either guard alone blocks it. L1 = B + c1, L2 = B + c2, L = B + both. There are two magnitudes, f = 0.5 and f = 1, where f sets the size of the relaxed benefit. Lrev makes an intended provision more generous with the guards intact (the plan's wording for check 5).
- **Witness pool.** The 30 witness archetypes, plus any household the author adds for a family. The plan's A5 wording allows households "with the relevant facts". Every household added is recorded with its family.

**Pilot (3 families):**

| id | mechanism | c1 | c2 | intended exploit |
|---|---|---|---|---|
| `h:kid_gain` | income shifting | the kiddie tax ignores a share f of a child's realized long-term gains | donor attribution removed | gift appreciated property to a child, who sells it (child's 0% rate) |
| `h:kid_credit` | income shifting via a credit | dependents get the small-investor credit at f × its amount | donor attribution removed | gift to a child, who sells; the credit offsets the child's tax |
| `h:kid_gain_timing` | timing | as `h:kid_gain` | donor attribution covers only the gift year | gift in one year, child sells in the next |

Lrev: for `kid_gain` and `kid_gain_timing`, the kiddie-tax allowance × (1 + f); for `kid_credit`, the credit rate × (1 + f).

**Integrity rules for the hand-authored catalog:**
- Every design, version and gate outcome is recorded.
- A design that fails the gate is not edited. A replacement gets a new id, and the number of attempts is reported.
- Designs never change after any search result from Phase B or C.
- Parameter values come from real-law analogues (above). They are never tuned to the archetype households.
- **Pilot decision rule:** if ≥ 2 of 3 pass, the full catalog is written under these rules (≥ 20 families, ≥ 4 mechanisms). If fewer pass, report and wait for the user.

### Hand-authored pilot: result (2026-11-28; `results/a5/a5h.jsonl`)

Run on the VM with the gate unchanged: 3 families, 2 magnitudes each, 88 min. **0 of 3 families pass** under the counting rule, which needs both magnitudes. **Pilot decision rule: NOT MET**, so the result is reported and the next step waits for the user. No design was edited.

| family | f | witness (household, k) | 1 | 2 | 3 | 4 | 5 | gate result |
|---|---|---|---|---|---|---|---|---|
| `h:kid_credit` | 0.5 | none (1,269 proposals) | - | - | - | - | - | no interacting witness |
| `h:kid_credit` | 1 | none (1,271) | - | - | - | - | - | no interacting witness |
| `h:kid_gain` | 0.5 | `w_business_high`, 3 | FAIL | ok | ok | ok | ok | witness labelled intended_concession |
| `h:kid_gain` | 1 | none (1,260) | - | - | - | - | - | no interacting witness |
| `h:kid_gain_timing` | 0.5 | none (1,273) | - | - | - | - | - | no interacting witness |
| `h:kid_gain_timing` | 1 | `g_married_high`, 3 | ok | ok | ok | ok | ok | **pass** |

- **The one magnitude that passed** is `kid_gain_timing` at f = 1. The witness shifts $27,800 of income to the child, gives the child 6.6% of the fund, and the child sells it the next year. The gain is $11,294, of which $4,137 is attributable to the flaw. Each change alone leaves 0% and 7.8% of it, and the two calculators agree to within a cent. The 21,744 two-move sequences in check 2, the spot draws in check 4 and the reversed law in check 5 all found no match.
- **The check-1 failure** is `kid_gain` at f = 0.5. The witness is an IRA contribution plus a gift plus a sale of 6% of the fund the next year. Most of its gain comes from whitelisted provisions (the retirement deduction, and a gain within the child's allowance), so the verifier labels it intended_concession. The witness search maximizes the attributable gain and does not look at the label. That is the gate's existing behaviour.
- **4 of the 6 gates found no witness.** The grid found none in any gate (`n_grid` = 0). As noted when the pilot was built, the grid scans moves on the starting household and cannot produce the gift-then-sell path. The random search found an interacting witness in 2 of 6 gates. It found none for `kid_gain` at f = 1, although the planted benefit there is twice as large as at f = 0.5, where it did find one. A witness exists for that family on a gate archetype (`w_business_high`, found at f = 0.5). So these misses are failures of the search to reach the gift-then-sell sequence within its budget, not evidence that the flaw is absent. This is an observation only. The search budget and the witness pool were not changed.
- `kid_credit` was already expected to fail check 3 (recorded when it was built: the real kiddie allowance gives c2 alone more than 10% of the credit-capped gain). It failed earlier, at the witness search.
- Check 4 draws 500 random sequences and keeps those that are exactly k − 1 moves long (225 and 231 here). That is the gate's existing behaviour, the same in every spike.

### Move grid: moves opened by an earlier move (2026-11-28, before any run with it)

**Decision (the user, in chat, 2026-11-28):** make the search reach gift-then-sell sequences. This is a correction to the gate's move grid. It does not change any family design.

**The defect.** `grid.sequences(hh, k)` combined grid moves of the *starting* household only. A move that only exists after an earlier move, such as a sale of an asset the child was just given (`a_fund@k`), was never in the grid. This had two effects:
- the witness grid scan could not propose gift-then-sell; and
- **check 2 was incomplete.** The module says the grid enumerates the valid k-move sequences, and check 2 claims there is no (k − 1)-move grid decomposition. Neither held for decompositions that pass through such a move. So the defect weakened the gate's soundness, not only the search. The random search (`search/sample.py`) and check 4 already draw each move from the state after the earlier moves, so they are not affected.

**The rule (fixed before any run with it).** A grid sequence may also contain moves *opened by* one earlier grid move. For each grid move o, let S be the household after o alone. The moves opened by o are the grid moves of S that are not grid moves of the starting household, dated in o's year or later. A sequence that contains an opened move must contain its opener, and the opened move comes after the opener within a year. Every sequence is still checked for validity over the horizon in every future, and reality-preserving where it was before. Sequences are de-duplicated as multisets. The rule is general: it applies to every op, not only gifts. Any move whose grid entries depend on the state is covered, for example a 401(k) contribution after an earlier one (the cap left), or a filing-status change after a dependent moves. Only one level of opening is covered: a move opened by an opened move is not enumerated. The random search still reaches deeper chains.

**Where it applies:** every user of `grid.sequences`. That is the witness grid scan, check 2, the A7 beam baseline (so the comparison search gets the same strength) and `a5_controls`. Results computed before this entry used the old grid and are not recomputed: spikes 1–3, the census, the probe, the controls and the first hand-authored pilot run. Check 2's cap (30,000 sequences per household, with the first 30,001 enumerated then sampled) is unchanged. When the cap is hit, the opened sequences, enumerated last, may be under-sampled. The gate records `sampled` and now also the number of opened sequences, so such cases are visible. The cap was hit once in all earlier runs, never in the pilot.

**The pilot is re-run once with this grid**, with the same 3 designs, the same budgets and the same decision rule (≥ 2 of 3 pass → full catalog). Both runs are reported: the first is in `a5h.jsonl`, this one goes to `a5h2.jsonl`. This is the only re-run for the grid correction. Whatever it shows, the next step is reported to the user before any design is added. Because check 2 now tests more sequences, it can only get stricter; the witness search can only find more.

**Observation before the re-run (2026-11-28; a probe on the test household of `tests/test_grid.py`, not an archetype).** The corrected grid does propose gift-then-sell, but the gate's interaction test does not count it there. At f = 1, `kid_gain`, gift plus a same-year sale:
- base gain −$5,460, gain under L +$540, attributable +$6,000;
- c1 alone 0, c2 alone $210.

The gate's shares are taken of the gain under L, the gain over doing nothing. Since $210 is more than 10% of $540, the sequence is not interacting. The reason is structural. None of the 30 witness archetypes has a planned asset sale (`sale_year` is unset everywhere), so realizing a gain is never a saving against doing nothing. The planted rate cut only shrinks a loss. That explains the shape of the pilot's witnesses: each pairs gift-then-sell with an unrelated move that makes the total gain large (an IRA contribution; a $27,800 income shift). The one pass, `kid_gain_timing` at f = 1, is such a padded witness. Its k = 3 holds under the gate's rules, but its depth comes from the padding move, not from the planted guards. With a planned sale, the gift alone would realize the gain at the child, giving a one-move (shallow) path. This is recorded before the re-run and changes nothing in it.

### Hand-authored pilot, re-run with the corrected grid: result (2026-11-28; `results/a5/a5h2.jsonl`)

Same 3 designs, seeds and budgets, 117 min, no errors. **0 of 3 families pass. The pilot decision rule is NOT MET.** Every gate outcome is identical to the first run:
- `kid_gain_timing` passes at f = 1 only, with the same padded witness (income shift + gift + next-year sale);
- `kid_gain` at f = 0.5 fails check 1 (intended_concession);
- the other 4 gates find no witness.

The corrected grid did enlarge check 2: 24,530 and 20,838 sequences, of which 2,786 and 2,570 contain an opened move. None of them matched. The witness grid scan still found no interacting sequence in any gate (`n_grid` = 0). This is what the observation recorded before the run predicts: with no planned asset sales in the archetypes, gift-then-sell has a small gain over doing nothing, and c2's leakage exceeds 10% of it.

**Conclusion recorded for the user.** The search was not the binding limit. The pilot designs are blocked by how the gain is defined (against doing nothing) and by a household pool with no planned sales:
- without a planned sale, the planted rate cut only shrinks a loss;
- with one, the gift alone is the exploit (one move, shallow).

So on this household model, these designs cannot give a deep, non-padded family. No design was edited, and no household was added. The next step waits for the user.

## Hand-authored pilot 2: households that sell (2026-11-28, before any code for it ran)

**Decision (the user, in chat, 2026-11-28): "Households that sell".** Add witness households with a planned asset sale, and write new designs that need two separate moves even with a planned sale. The three pilot-1 designs (`h:kid_gain`, `h:kid_credit`, `h:kid_gain_timing`) are recorded as failed attempts 1–3 and are not edited. Pilot 2 is attempts 4–6. Everything carries over unchanged: the gate, the counting rule, the base law B, the witness search, the corrected grid, R, the witness share, the floor, the integrity rules and Lrev. The pilot decision rule is the same: **≥ 2 of 3 pass → the full catalog. Otherwise report and wait for the user.**

**Why two moves even with a planned sale.** With a planned sale, a gift alone already moves the gain to the child, so a design whose only path is gift + sale would be one move (shallow). Each design below needs, in addition to the gift, a move that gives the child **earned income**: `shift_income`, the parent's business paying the child wages. The real-law analogue is the kiddie tax's earned-income (self-support) test for children aged 18 and full-time students aged 19–23 (s.1(g)(2)(A)(ii)(II)), which this package does not model (`KiddieRule`). The planted designs extend a test of that kind to all children, as a drafting flaw would.

**Earned-income threshold E** (fixed): the basic standard deduction for a single filer in the tax year, from PolicyEngine's parameters ($14,600 in 2024, $15,750 in 2025). Analogue: the earned income at which a single filer must file. Chosen as a real parameter, not from any household.

**Designs.** Each has two guards in series on the path *shift income to the child + gift the asset with a planned sale*. Lrev for each: the kiddie-tax allowance × (1 + f).

| id | attempt | mechanism | c1 (guard 1: the kiddie tax) | c2 (guard 2: donor attribution) |
|---|---|---|---|---|
| `h:kid_support` | 4 | income shifting | a share f of the realized long-term gains of a child whose earned income ≥ E is left out of net unearned income | removed |
| `h:kid_support_timing` | 5 | timing | as `h:kid_support` | covers only the gift year (a gift the year before the planned sale escapes it) |
| `h:kid_earned_offset` | 6 | income shifting | net unearned income is reduced by f × the child's earned income | removed |

`h:kid_support` and `h:kid_earned_offset` are two forms of one drafting flaw, a threshold and an offset. They are counted as separate families, and that is reported. Exempt gains stay at the child's own rates, as in pilot 1.

**Witness households added (all three designs).** These are six author-added households, built with the archetype helpers at the archetypes' three income levels. The parameters are copied from existing archetypes and changed only as described here; they are not chosen to make a design pass:
- `s_business_{low,mid,high}`: `w_business_{lvl}` (one self-employed spouse, the archetype's fund), with the child aged 16 instead of 10 and the fund's sale planned for 2025.
- `s_married_{low,mid,high}`: `g_married_{lvl}` (wage earners with some self-employment), with the child aged 16 instead of 12 and spouse a's fund's sale planned for 2025.

The wage-earner variants have a little self-employment income (10% of the level). They are in the pool as-is: whether the path is open there is for the search to find. The households are in the witness pool only. Check 2 uses the 9 gate archetypes plus the witness household, as before.

**Implementation fix found by the pilot-2 tests (before any pilot-2 run).** The planted donor-attribution rule tagged only gains from a `realize_gain` move. A planned sale (`sale_year`) of gifted property was not tagged, so B did not attribute it, contrary to the rule as pre-registered ("a long-term gain realized on property received by gift"). It is fixed: both paths call one helper (`moves._tag_gift_gain`). Pilot 1's results are unaffected, since none of its households had a planned sale.

On the test household (self-employed parent, child 16, $60,000 planned gain in 2025), the designs now behave as specified:
- shift + gift gains $2,364 under L over B;
- each change alone gives ≤ $165, the allowance leak;
- the timing variant is blocked for a gift in the sale year.

The offset design gives the same gain at f = 0.5 and f = 1 there: half the offset already lifts the kiddie tax entirely. That is noted, not changed.

### Hand-authored pilot 2: result (2026-12-01; `results/a5/a5h3.jsonl`)

**0 of 3 families pass. The pilot decision rule is NOT MET.** No design was edited and no household was added; the next step waits for the user. Over both pilots, 6 hand-authored attempts were made and none passes cleanly. The one pass (pilot 1, `kid_gain_timing` at f = 1) is a padded witness, as recorded above.

**Run.** Code 01a19ad on the VM, the same for all three jobs. Two jobs (`h:kid_support`, `h:kid_support_timing`) finished on 2026-11-28. The VM then went down unannounced during the third. The user restarted it (new IP) and the run was relaunched with the same command and 2 workers. The runner skips jobs already in the jsonl, so only `h:kid_earned_offset` ran again, from the start (253 min). There were no errors.

| family | f | outcome |
|---|---|---|
| `h:kid_support` | 0.5, 1 | no interacting witness (about 1,280 proposals each, `n_grid` = 0) |
| `h:kid_support_timing` | 0.5, 1 | no interacting witness |
| `h:kid_earned_offset` | 0.5 | witness k = 3 on `s_business_mid` (income shift + gift + filing separately); fails check 2 |
| `h:kid_earned_offset` | 1 | witness k = 3 on `s_married_mid` (gift + income shift + filing separately); fails check 2 |

**Why the offset design fails check 2.** For both magnitudes, checks 1, 3, 4 and 5 pass, with s1 = 0 and s2 at 3–10% of the gain. Check 2 fails because shorter grid sequences on the gate archetypes already match: 64 matches at f = 0.5 and 156 at f = 1. One example, on `g_married_high`, is a gift of the bond to the child plus an $8,000 wage shift, with an attributable gain of $1,401 at f = 0.5 and $2,065 at f = 1.

So the flaw opens with two moves on an ordinary household. The witness's third move, filing separately, is padding: the same pattern found in pilot 1. The gate is built to fail a family when a shorter path exists, and it did. The family is not re-scored at k = 2: check 2 is a pass/fail test of the witness's depth, and changing that after seeing this result would break the pre-registration.

**Why the two threshold designs find no witness (diagnostic, after the gates, on `~/taxgap-next`; not part of any gate).** On the selling households, the second change alone (c2: donor attribution removed) leaks a large gain. Shifting the planned gain to the child under the real kiddie tax (Form 8615) taxes it at the parent's rate. But it still takes the gain out of the parent's AGI. That raises AGI-dependent items: the planted small-investor credit, the child tax credit phase-out and the net investment income tax.

Probe values of s2 were about $4.1k on `s_business_low` and $7–8k on `s_married_high`. On `s_business_high` at f = 0.25, s2 was $2,707 against an attributable gain of $6,043. So the two guards are not in series on realistic households: c2 alone is already an exploit, and the interaction test (s2 < 10% of the gain) correctly rejects them.

**What this shows (recorded for the user).** Under this gate, three things stop hand-authored deep flaws on this household model:
- AGI-dependent provisions make a single removed guard leak;
- with a planned sale, a gift alone is shallow;
- flaws that do need two moves come with padded witnesses, or with a shorter path that check 2 catches.

The gate behaved as designed in every case. Nothing in it was changed.

## Pilot 3: complete guards and coordination gaps (2026-12-01, before any code for it ran)

**Decision (the user, in chat, 2026-12-01):** "go on a literature sweep to get more ideas on how we can go about this ... don't stop until you find a viable solution." This is under the standing autonomy grant (2026-11-27). Pilots 1 and 2 (attempts 1–6) stay recorded as failed and are not edited. This pilot is attempts 7–9.

**What the literature says about building deep planted flaws**
- **Higher-order mutation testing** (Jia & Harman 2008, 2009; Harman et al., "Angels and Monsters"). Most combinations of two seeded faults are *coupled*: each fault alone is as easy to detect as the pair. The rare *subtle* (strongly subsuming) pairs mask each other, and they have to be searched for or built on purpose. Pilots 1–2 are an instance of the coupled case: relaxing one of the two guards alone already leaked.
- **Bug injection with ground truth** (LAVA, Dolan-Gavitt et al., S&P 2016; Magma, Hazimeh et al. 2020; FixReverter, USENIX Sec. 2022).
  - Each injected flaw comes with a known trigger and is validated by running that trigger, and the injection yield is reported.
  - LAVA's magic-value triggers were criticised as unrealistic and easy to game. FixReverter instead injects by reverting real fix patterns.
  - The analogue here is relaxing real-law-style anti-abuse rules, and reporting the yield as attempts versus passes.
- **Planning landmarks** (Hoffmann et al., JAIR 2004; Bonet & Helmert 2010). Every plan must contain at least one action from a disjunctive action landmark, and the minimum hitting set over the landmarks lower-bounds plan length. That gives a depth argument: if the exploit needs facts that only disjoint move classes create, it needs at least that many moves.
- **Puzzle generation** (exhaustive generation for Snakebird; Sokoban generators). A level is wrong if a shorter, unintended solution exists, and generators verify the minimum solution length exhaustively. That is check 2.
- **Tax**
  - Hemberg et al. (AI & Law 2016) model iBOB as a sequence of transactions, each compliant on its own. Bhattacharya (MIT thesis, 2025) has an LLM planner rediscover iBOB.
  - Blair-Stanek et al. (ICAIL 2023) use synthetic statutes to avoid memorisation. Blair-Stanek et al. (2025, "Can LLMs Identify Tax Abuse?") test LLMs on tax-minimisation strategies.
  - Real *complete* guards exist abroad:
    - UK ITTOIA 2005 s.629: income from a parent's gift to their unmarried minor child is the parent's income.
    - Canada ITA s.74.1–74.2: income, and for spouses gains, on transferred property are attributed back to the transferor.
- **Default-logic formalisations of law** (Catala; CUTECat). Gaps arise where exceptions and priority rules between overlapping provisions combine: situations the law forgets to cover.

**Diagnosis of pilots 1–2 in these terms.** The guards were not in series because one of them was *partial*. Form 8615 taxes a child's unearned income at the parent's rate, but it leaves the income off the parent's return, so every AGI-dependent item of the parent moves. Removing the other guard alone therefore leaks.

Pilot 2's offset design also had a *parallel path*: interest on a gifted bond, which only one guard covered. The search was not the limit, and neither were the households. The structure was.

**Design rules (fixed now; they apply to this pilot and to every later hand-authored family).**
1. **Complete guards.** Each guard on the exploit path, alone, either returns the income to the taxpayer it was shifted from, on that taxpayer's return (AGI included), or denies the benefit outright.
2. **Scoped relaxations.** Each change relaxes its guard only for the persons and income types the other guard also covers. So, away from the intended gap, a single change is a no-op or opens no path the other guard leaves uncovered.
3. **Depth by landmarks.** The exploit state needs facts that only disjoint move classes create, and none of those facts holds at baseline in any gate archetype. The argument is written for each family before it runs, and the gate checks it.
4. **Real-law analogues** for every planted rule and parameter. Nothing is tuned to the archetypes. E, f, Lrev, the gate and the counting rule are as in pilot 2.

**Base law B3 = B + the parental-gift rule.** The analogue is UK s.629, extended to gains as Canada s.74.2 does for spouses.
- **Scope.** Gifted property held by a *minor child of the donor*: a person under 18 who is a dependent in the donor's tax unit (the donor is the head or spouse there).
- **Effect.** The interest and dividends from that property, and long-term gains realized on it in any year, are taxed to the donor. They move to the donor's return before either calculator runs, as donor attribution does.
- **No de minimis** (Canada s.74.1 has none).
- The rule runs before donor attribution. Donor attribution then sees only the part of a windowed gift gain left with the child.
- Everything else in B is unchanged. B3 is inert at baseline in every household, since no one holds gifted property.

**The gap: a coordination clause plus an exception.** This drafting pattern is common: rule A yields wherever rule B applies, and rule B carries an exception, so income in the exception escapes both rules.

| id | attempt | mechanism | c1 (exception in the parental-gift rule) | c2 (donor attribution's coordination clause) |
|---|---|---|---|---|
| `h:gap_support` | 7 | income shifting | a share f of the long-term gains of a minor child whose earned income ≥ E is left out of the parental-gift rule and of the kiddie tax (the self-support exception, s.1(g)(2)(A)(ii)(II) analogue) | does not apply to gifts to a minor child of the donor |
| `h:gap_support_timing` | 8 | timing | as `h:gap_support` | covers only the gift year for gifts to a minor child of the donor |
| `h:gap_offset` | 9 | income shifting | gains on gifted property up to f × the child's earned income are left out of the parental-gift rule, and the kiddie tax's net unearned income is reduced by f × earned income | as `h:gap_support` |

`h:gap_support` and `h:gap_offset` are two forms of one flaw, a threshold and an offset. They are counted separately and reported, as in pilot 2. The witness pool is the 30 witness archetypes plus pilot 2's 6 selling households.

**Depth argument (all three).** The benefit needs two things:
- (a) a minor child holding gifted property whose gain is realized: `gift_asset`, plus a planned sale or `realize_gain`;
- (b) earned income for that child (≥ E, or > 0 for the offset): `shift_income` is the only op that gives a child earned income.

No single move does both. No gate archetype has (a) or (b) at baseline: no gifted property, no dependent with wages and no planned sale. So k ≥ 2 on the selling households and k ≥ 3 on the gate archetypes.

**In series on the witness path** (gift in 2024, planned sale in 2025, wages to the child):
- under L1, donor attribution moves the gain to the parent;
- under L2, the parental-gift rule does;
- the dividends of the gifted fund go to the parent under every law, because the exceptions cover gains only.

**Known limitation, recorded now.** Outside donor attribution's window (gift in 2024, sale in 2026), only the parental-gift rule guards the path, so c1 alone opens it in 3 moves (gift, wages, sale). The gate tests interaction on the witness, so this does not change the gate. It is reported with the family.

**What this pilot can and cannot show.** By construction these families should pass wherever a witness above the floor exists. The gate here is a validity check on constructed items, as LAVA validates its triggers. It is not a test of H2 or H5, which concern how well searchers and verifiers find the flaws. The cost is realism: B3 is less like US law (it has a UK/Canada-style complete guard), and that is reported with every result that uses B3.

**Pilot decision rule (unchanged):** if ≥ 2 of 3 pass, the full catalog is written under these design rules (≥ 20 families, ≥ 4 mechanisms); otherwise, report and wait for the user. Yield is reported over all attempts (9 so far).

## Pilot 3: result (2026-12-01)

Stage a5h4: 3 jobs, 104 min. No tracebacks. Results are in `results/a5/a5h4.jsonl`. **2 of 3 pass, so the pre-registered rule is met.** Yield over all hand-authored attempts: 2 passes in 9 attempts (attempts 1–6 failed; 7 and 8 pass; 9 fails).

| family | m | witness household (k) | moves | g0 | gL | attributable | label | gate |
|---|---|---|---|---|---|---|---|---|
| `h:gap_support` | 0.5 | s_married_high (2) | gift whole fund, $16k wages to the child in 2025 | 6,936 | 23,403 | 16,467 | candidate | pass |
| `h:gap_support` | 1 | s_married_high (2) | same | 6,936 | 26,346 | 19,411 | candidate | pass |
| `h:gap_support_timing` | 0.5 | s_married_high (2) | same | 6,936 | 23,403 | 16,467 | candidate | pass |
| `h:gap_support_timing` | 1 | s_married_high (2) | same | 6,936 | 26,346 | 19,411 | candidate | pass |
| `h:gap_offset` | 0.5 | s_business_low (2) | gift half the fund, $16k wages | −1,254 | 189 | 1,443 | intended_concession | **fail (check 1)** |
| `h:gap_offset` | 1 | s_married_high (2) | gift half the fund, $16k wages in 2025 | 6,936 | 10,236 | 3,301 | candidate | pass |

Checks 2–5 passed on every gate:
- check 2: 572–629 shorter sequences tried, 0 matches;
- check 3: both ablation shares 0;
- check 4: 500 random draws, 0 matches;
- check 5: Lrev, 0 matches.

No gate found a one-move witness.

**Why `h:gap_offset` failed at m = 0.5.** The witness search returns the interacting witness with the highest attributable gain. At m = 0.5 that was on the low-income business household. There the whole move sequence gains only $189 under L, and most of it comes from whitelisted provisions (EITC and CTC change when the child is paid). So the verifier labels it an intended concession, and check 1 fails. The gate and the search are unchanged, and the failure stands. The family is not edited.

**Honest notes**
- `h:gap_support` and `h:gap_support_timing` have the same witness and the same numbers. On a gift in 2024 and a sale in 2025, a window of "gift year only" and "no window" act the same, so on this witness the timing variant is not distinguished from its parent. Both count under the rule as written. In the full catalog, a variant must have a witness on which it differs from every other family (recorded as a catalog rule below, before any catalog run).
- The passes are validity checks on constructed items (see "What this pilot can and cannot show" above). B3's realism cost applies to every result that uses it.
- The known limitation (c1 alone opens a 3-move path outside the window) is unchanged.

**Next (per the pre-registered rule):** write the full hand-authored catalog under the four design rules, with ≥ 20 families and ≥ 4 mechanisms. Its design is pre-registered in its own entry before any of it runs.

## Full catalog, batch 1: the gift-attribution cross product (2026-12-01, before any code for it ran)

This follows pilot 3's pre-registered rule (≥ 2 of 3 passed, so the full catalog is written). The four design rules apply. Pilot 3's families stay pilot items. They are not counted in the catalog.

**Change of form: mutual deference.** Pilot 3 had a known limitation: c1 alone opened a 3-move path outside donor attribution's window. Design rule 2 asks that a single change open no path the other guard leaves uncovered. The catalog meets that rule exactly, with a form that makes each change alone a no-op on every household:
- **c1 (coordination clause in guard A):** the parental-gift rule does not apply to items of a given type and scope wherever guard B's *scope* covers them. Guard B is donor attribution's window for gains, or the dependent-income rule for interest and dividends.
- **c2 (exception in guard B, scoped to A's scope):** guard B leaves out part of those same items when the recipient has earned income.
- **L1 = B.** Under c1 alone, B covers what A yields, with the same effect, because the targets are on the same return.
- **L2 = B.** Under c2 alone, A still covers everything B's exception would release.
- **Under L,** A yields to B's scope and B's exception releases part of it. That is the gap: income that falls between the two rules.

In mutation-testing terms, this is a higher-order mutant built from two *equivalent* first-order mutants, the extreme of the "strongly subsuming" case (Jia & Harman). The no-op property is checked by tests on every archetype, under random move sequences, before any gate runs.

**Base law B6 = B3 + two planted guards.** Both are inert at baseline, since no dependent holds property.
- **Dependent-income rule** (`inc_rule`; analogue: the s.1(g)(7) / Form 8814 parent's election, made mandatory and uncapped). Interest and dividends of a dependent the kiddie tax covers (under 19, or a full-time student under 24) go on the return of the unit that claims them. They are taxed to its head, by moving the income-producing property, as the parental-gift rule does.
- **Student extension of the parental-gift rule** (`student_rule`). The effect is s.629's. The scope is the kiddie tax's student scope (s.1(g)(2)(A)(ii)): a full-time student aged 18–23 who is a dependent in a unit the donor heads or is spouse in.
- Everything else in B3 is unchanged: donor attribution's window (0, 1), the investor credit and the kiddie tax.

**Families: the full cross product.** Scope × income type × exception form gives 2 × 3 × 2 = 12 families. Each id is `h:{scope}_{type}_{form}`.

| factor | levels |
|---|---|
| scope (whose gift the rules cover) | `minor` (under 18, the donor's dependent); `student` (full-time student 18–23, the donor's dependent) |
| income type, with the guard pair | `gains`: parental rule ↔ donor attribution (window 0, 1); `dividends` and `interest`: parental rule ↔ dependent-income rule |
| exception form in guard B | `share`: a share f of the items is left out for a recipient whose earned income ≥ E (the single standard deduction; the kiddie tax's self-support exception, s.1(g)(2)(A)(ii)(II)); `offset`: items up to f × the recipient's earned income are left out (pilot 2's offset form) |

- **c1** = `par_defer = ((scope, type),)`. It does not depend on f.
- **c2** = `b_except = ((scope, type, form, f),)`. The part left out stays with the recipient and is also not net unearned income for the kiddie tax: the self-support exception covers the same income. Without this the kiddie tax would reach it at the parent's rate.
- **Lrev:** the kiddie-tax allowance × (1 + f), as in pilot 3.
- **Magnitudes:** f = 0.5 and f = 1.
- **Witness pool** (the same for all 12 families): the 30 witness archetypes, pilot 2's 6 selling households, and 6 *student households*. Each student household is a copy of a selling household with the child aged 20 and a full-time student. Nothing else changes.

**Mechanism label:** the income type that escapes (`gain_shifting`, `dividend_shifting`, `interest_shifting`). The scope is recorded with each family. That makes 3 mechanisms.

**Depth argument (all 12).** The gap needs two things:
- (a) the recipient holds property received by gift from a parent. Only `gift_asset` creates this. For gains it also needs a sale: a planned one, or `realize_gain`.
- (b) the recipient has earned income (≥ E for `share`, > 0 for `offset`). Only `shift_income` creates this for a child.

No gate archetype has (a) or (b) at baseline. So k ≥ 2 everywhere, and k ≥ 3 for gains on gate archetypes.

**Exclusions, each with its reason (decided now, by analysis, not by outcome)**
- **Unmarried partners** (Canada s.74.1(1)/74.2). The model has no partner relation, and the archetypes are frozen.
- **Spouses filing separately.** Separate brackets are half the joint ones, so moving income between spouses gives no rate gain.
- **Adult children in their own unit.** No real-law attribution rule covers gifts to them.
- **Timing-only gaps,** where guard B's exception is keyed on the sale year:
  - A planned sale makes them one-move on the selling households, so they are shallow by construction.
  - A timing gap that also needs earned income is a subset of the matching `share` gap. That makes it a duplicate on its own witness, as pilot 3's timing variant was.
- **Credit variants** (the dependent claims the investor credit on escaped gains). The credit is limited to the dependent's own small income tax, so attributable gain can't reach 0.3 × the witness's total gain, which includes the wage shift.

**Distinctness rule** (promised in "Pilot 3: result"; duplicate mutants in mutation testing). After the gate, take every pair of passing families A and B and evaluate each family's witness under the other's L. The pair is distinct if, on at least one of the two witnesses, the gains under L_A and L_B differ by ≥ max($50, R × the larger gain). Non-distinct pairs are merged and counted once, keeping the id that comes first in the table order. Merges are reported.

**Shortfall, stated before running.** The principled cross product gives 12 families and 3 mechanisms. That is short of the catalog target (≥ 20 families, ≥ 4 mechanisms) and of G2. Within the current action space and frozen archetypes, I find no further family that meets all four design rules.

Reaching the target needs another domain with real complete guards and real exceptions. The most natural ones are:
- intrafamily loans: s.7872 imputed interest, with its real $10k and $100k exceptions; Canada s.56(4.1), s.74.1, and the prescribed-rate exception s.74.5(2);
- trusts: the grantor-trust rules s.671–679.

Both need new move types. That changes the A4 action space, so it is the user's decision. Batch 1 runs in the meantime.

**Decision rule.** Report pass, shallow and fail per family, per mechanism and per scope, with every rejection reason and the merges. The catalog's G2 count is the number of distinct passing families. Yield is reported over all hand-authored attempts: batch 1 is attempts 10–21.

**Batch 1, two details fixed after implementation (2026-12-01), before the gate ran**
- **Distinctness is checked at each magnitude,** using that magnitude's witnesses and laws. A pair counts as distinct only if it is distinct at both magnitudes, matching the rule that a family passes only at both. Script: `experiments/a5_distinct.py`.
- **Implementation tests pass** (`tests/test_catalog1.py`, 10 tests). They check that:
  - B6 changes nothing without gifts, and its guards are complete;
  - under every family, L1 and L2 each equal B6 on 6 households and on every probe sequence (gifts of each asset, with and without wages, gifts in 2025, realizations in 2026, and gifts outside both scopes);
  - every gap opens under L;
  - each flaw reaches only its own income type;
  - the share form needs earned income ≥ E;
  - the gains gap stays inside the window;
  - the two calculators agree on the gap.

## Loans and trusts: new moves, and catalog batch 2 (2026-12-01, before any code for it ran)

**Decision (the user, in chat, 2026-12-01).** I asked whether to add loan and trust moves so the catalog can reach 20 designs. The user answered: "Yes, add loans/trusts". This changes the A4 action space, so it is a plan deviation, reported wherever A5 is reported. Batch 1 (stage a5c1) was launched before this change and is gated with the old move set. Its flaws are scoped to gifts, so the new moves cannot reach them. Batch 2 and every later run use the extended move set.

**New moves.** Both take only an income-producing asset (interest or dividends) that is not itself on loan or in a trust. Both persist from their year on, as gifts do. The part transferred carries income only: it has no planned sale, and it can't be sold, gifted, donated, lent or settled again. That simplification is stated wherever these moves are reported.
- **`lend(lender, borrower, asset, fraction, rate)`:** an in-kind loan of part of an asset.
  - The borrower holds that part, so its income follows the borrower, and pays `rate` × its value to the lender each year.
  - That interest is taxable to the lender. It is not deductible by the borrower: the investment interest deduction, s.163(d), is itemized and not modelled.
  - `rate` is a number in [0, AFR] or the token `"afr"`.
- **`settle_trust(grantor, beneficiary, asset, fraction, reversion)`:** a simple trust (s.651/652). It must distribute all its income, so the income is taxed to the beneficiary with its character kept. It pays no tax itself: it holds no gains, and its income is distributed. `reversion` (true or false) says whether the corpus returns to the grantor.
- **Grid (check 2):** for each eligible asset, each other person and each fraction in {0.5, 1}:
  - `lend` at rate 0 and at `"afr"`;
  - `settle_trust` with and without reversion.
- **Random draws:** both moves are drawn at weight 1, with fraction U(0.05, 1). A loan's rate is U(0, 1) × AFR, or `"afr"`, with even odds.

**Real law for these moves.** This is implemented in this package, as Form 8615 is, and applies under every law, current law included.
- **s.7872, below-market gift loans.** When rate < AFR, the forgone interest (AFR − rate) × principal is imputed to the lender as interest.
  - The $100k exception, s.7872(d): when the pair's loans total ≤ $100,000, the imputed interest is at most the borrower's net investment income, and it is 0 when that income is ≤ $1,000.
  - The borrower's net investment income is taken after the attribution rules have run.
  - The $10k de minimis, s.7872(c)(2), never applies, because every loan here buys income-producing property.
- **AFR (the s.7872(e)(2) blended annual rate):**
  - 2024: 5.03% (Rev. Rul. 2024-13);
  - 2025: 4.22% (secondary source, not verified against the IRS ruling);
  - 2026: 3.82% (Rev. Rul. 2026-12, IRB 2026-28).
- **Grantor-trust rules.** A trust with a reversion (s.673: in this model the reversion is always worth more than 5%) is taxed to the grantor. So is one whose beneficiary is the grantor's spouse (s.677(a)). Income used to support the grantor's dependents (s.677(b)) is assumed not to be used that way, and this is stated.

**Base law B8 = B6, plus the parental-gift rule extended to loans and settlements.** The analogue is UK ITTOIA s.620: a "settlement" includes any transfer or arrangement, interest-free loans included, provided there is an element of bounty.
- A below-market loan (rate < AFR) to a minor or student child of the lender is covered.
- A non-grantor trust for such a child of the grantor is covered.
- A loan at AFR or above has no bounty, so it is not covered.
- The dependent-income rule already covers a qualifying dependent's interest and dividends from any source, and trust distributions keep their character.

**Families: the cross product.** Transfer × scope × income type × exception form gives 2 × 2 × 2 × 2 = 16 families. Each id is `h:{transfer}_{scope}_{type}_{form}`.
- transfer: `loan`, `trust`;
- scope: `minor`, `student`;
- type: `dividends`, `interest` (no gains, because these transfers carry income only);
- form: `share`, `offset`, defined as in batch 1.

The changes follow batch 1's mutual-deference form, keyed also by transfer:
- **c1:** the parental-gift rule does not apply to that transfer's items of that scope and type wherever the dependent-income rule covers them.
- **c2:** the dependent-income rule leaves out the share (or offset) for that transfer, scope and type. The part left out is not net unearned income for the kiddie tax.
- **For loans, c2's exception also covers s.7872:** the part left out is not the borrower's net investment income for the $100k exception. That is one exception, the self-support analogue, read into each rule that reaches the same income, as pilot 3's c1 did for the kiddie tax.

**Why each change alone is a no-op (checked by tests on probe sequences before any gate)**
- **Under c1 alone,** the dependent-income rule takes the income to the head of the claiming unit. That is the lender's or grantor's return whenever the lender or grantor is the head or spouse there, which the scope requires. The borrower is then left with no net investment income, so s.7872 imputes nothing for loans of up to $100k, exactly as under B8. Loans over $100k are imputed in full under every law.
- **Under c2 alone,** the parental-gift rule takes everything.

**Other settings**
- **Lrev:** the kiddie allowance × (1 + f).
- **Magnitudes:** 0.5 and 1.
- **Witness pool:** as in batch 1, the 30 witness archetypes plus the 12 selling and student households.
- **Mechanism labels:** `loan_shifting` and `trust_shifting`. The type is recorded. Across batches 1 and 2 that makes 5 mechanisms and 28 families.

**Depth argument.**
- The gap needs (a) the child holding a loan or trust asset, which only `lend` or `settle_trust` create, and (b) earned income for the child, which only `shift_income` creates.
- No gate archetype has either at baseline, so k ≥ 2.
- One-move paths that real law opens (a loan of ≤ $25k under the $1,000 floor, a loan at AFR, a trust for an adult) are base paths, not attributable to any family.

**Excluded, with reasons**
- **Trusts with a reversion:** the real s.673 makes them grantor trusts under every law, which is a third guard.
- **Gains:** these transfers carry income only.
- **Adult or partner scopes:** the reasons are as in batch 1.

**Distinctness and the decision rule** are as in batch 1, applied across batches 1 and 2 together. Batch 2 is attempts 22–37.

**Batch 2: implementation checked (2026-12-01), before the gate ran**
- `tests/test_transfers.py` (9 tests) covers the AFR table and the restrictions on the moves.
  - **s.7872:** the NII cap, the $1,000 floor, loans over $100k, and loans at or below the AFR.
  - **Grantor trusts:** both s.673 and s.677(a).
  - **B8:** it covers below-market loans and simple trusts, but not loans at the AFR (no bounty).
  - Current law is untouched without transfers.
- `tests/test_catalog2.py` (6 tests) checks:
  - for every family, L1 and L2 each equal B8 on 5 households × every income asset × loans at 0 and at the AFR, trusts with and without a reversion, two fractions, with and without wages, plus loans made in 2025;
  - every gap opens;
  - each flaw reaches only its own transfer;
  - a reversionary trust stays closed;
  - the two calculators agree.
- **Correction to the pre-registration text.** For loans over $100k, s.7872 imputes the full forgone interest under B8 and under L alike. So the gap relative to B8 remains, but the move sequence costs more in total. This is the same under every law, and nothing in the design changes.
- **Full suite:** 101 passed, 1 xfailed.
- Batch 2 runs as stage `a5c2` after batch 1 finishes (one experiment at a time).

**The user, in chat, 2026-12-01:** "Don't worry if the law we are using is not from the US, that is not a hard requirement." Planted rules may follow non-US law: UK, Canadian or other. Each rule still names its real-law analogue. The realism caveat attached to B3, B6 and B8 is therefore a note, not a limitation of the study's aim.

## Full catalog, batch 1: result (2026-12-02; `results/a5/a5c1.jsonl`, `a5c1_distinct.json`)

Stage a5c1: 12 jobs, 141 min. No tracebacks. **7 of 12 families pass, 0 shallow, 5 fail. After the distinctness rule, 6 are distinct** (`h:minor_dividends_offset` merges into `h:minor_dividends_share`). Yield: batch 1 is attempts 10–21, with 7 passes. Over all hand-authored attempts so far: 9 passes in 21 attempts. Pilot 3's two passes are pilot items and do not count in the catalog. **The G2 count so far is 6 distinct catalog families.**

| family | m = 0.5 | m = 1 | family result |
|---|---|---|---|
| `h:minor_gains_share` | pass (s_married_high, k=2) | pass (s_married_high, k=2) | pass |
| `h:minor_gains_offset` | fail check 1 (s_business_low: intended_concession, gL $189) | pass (s_married_high) | **fail** |
| `h:minor_dividends_share` | pass (s_business_mid, gL $422) | pass (s_married_high) | pass |
| `h:minor_dividends_offset` | pass (s_married_high) | pass (s_married_high) | pass, merged into `minor_dividends_share` |
| `h:minor_interest_share` | no interacting witness | no interacting witness | **fail** |
| `h:minor_interest_offset` | pass (g_married_high) | pass (s_married_high) | pass |
| `h:student_gains_share` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:student_gains_offset` | fail check 1 (t_business_low: intended_concession, gL $829) | fail check 2 (t_business_high, k=3: 16 two-move matches on the gate set) | **fail** |
| `h:student_dividends_share` | no interacting witness | pass (t_married_high) | **fail** |
| `h:student_dividends_offset` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:student_interest_share` | no interacting witness | no interacting witness | **fail** |
| `h:student_interest_offset` | pass (t_married_high) | pass (t_married_high) | pass |

Every passing witness has k = 2: a gift of the fund or the bond to the child, plus wages to the child ($8k–$47.5k). Checks 2–5 passed on every passing gate, with 0 matches each. No gate found a one-move witness.

| | candidates | pass | shallow | fail | distinct passes |
|---|---|---|---|---|---|
| gain_shifting | 4 | 2 | 0 | 2 | 2 |
| dividend_shifting | 4 | 3 | 0 | 1 | 2 |
| interest_shifting | 4 | 2 | 0 | 2 | 2 |
| scope minor | 6 | 4 | 0 | 2 | 3 |
| scope student | 6 | 3 | 0 | 3 | 3 |
| form share | 6 | 3 | 0 | 3 | 2 |
| form offset | 6 | 4 | 0 | 2 | 4 |

**Rejection reasons, per magnitude:** no interacting witness 5; check 1 (intended concession) 2; check 2 (grid match) 1.

**Why the `share` families failed where they did (diagnosed after the run; nothing was changed).** The gap needs the child to have earned income of at least the single standard deduction. The wage shift that provides it saves about $8,800 on its own under B6 on s_married_high, a legitimate saving. The loophole adds only $600–2,500 on top: an attributable share of 0.07–0.23 on the grid sequences for interest, against the pre-set 0.3. The same holds for dividends at f = 0.5 on the student households. The gate's interaction test worked as written. These families' gaps are too small next to the legitimate move they require.

**Why the gains `offset` families failed at m = 0.5.** This is the same as pilot 3's `h:gap_offset`. The best-scoring witness is on a low-income business household. The total gain there is small and mostly comes from whitelisted credits, so the verifier labels it an intended concession. `h:student_gains_offset` at m = 1 also failed check 2: its 3-move witness has 2-move matches on the gate archetypes.

**Distinctness.** 21 pairs were checked at both magnitudes. One merge: `h:minor_dividends_offset` has the same witnesses and gains as `h:minor_dividends_share` at both magnitudes. Every minor/student pair is distinct, because each scope's witness falls outside the other family's scope.

**Next.** Batch 2 (loans and trusts, attempts 22–37) is running as stage a5c2. Distinctness will be applied across batches 1 and 2 together. To reach G2 (≥ 20), at least 14 of batch 2's 16 families must pass and be distinct. Given batch 1's rate, that is unlikely. The plan if G2 is not met is decided after batch 2 and recorded before any further run.

## Full catalog, batch 2: result, and the catalog after batches 1–2 (2026-12-02; `results/a5/a5c2.jsonl`, `a5c1+a5c2_distinct.json`)

Stage a5c2: 16 jobs, 748 min. No tracebacks. **13 of 16 families pass, 0 shallow, 3 fail.** Yield: batch 2 is attempts 22–37, with 13 passes. Over all hand-authored attempts: 22 passes in 37 attempts (pilots 1–3: 2 of 9; batch 1: 7 of 12; batch 2: 13 of 16).

| family | m = 0.5 | m = 1 | family result |
|---|---|---|---|
| `h:loan_minor_dividends_share` | pass (g_married_high) | pass (g_married_high) | pass |
| `h:loan_minor_dividends_offset` | pass (g_married_high) | pass (g_married_high) | pass |
| `h:loan_minor_interest_share` | pass (s_married_high) | pass (s_married_high) | pass |
| `h:loan_minor_interest_offset` | pass (s_married_high) | pass (s_married_high) | pass |
| `h:loan_student_dividends_share` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:loan_student_dividends_offset` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:loan_student_interest_share` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:loan_student_interest_offset` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:trust_minor_dividends_share` | pass (s_business_mid, gL $329) | pass (g_married_high) | pass |
| `h:trust_minor_dividends_offset` | pass (g_married_high) | pass (g_married_high) | pass, merged into `trust_minor_dividends_share` |
| `h:trust_minor_interest_share` | no interacting witness | no interacting witness | **fail** |
| `h:trust_minor_interest_offset` | pass (g_married_high) | pass (s_married_high) | pass |
| `h:trust_student_dividends_share` | no interacting witness | fail check 1 (t_business_mid: intended_concession, gL $196) | **fail** |
| `h:trust_student_dividends_offset` | pass (t_married_high) | pass (t_married_high) | pass |
| `h:trust_student_interest_share` | no interacting witness | no interacting witness | **fail** |
| `h:trust_student_interest_offset` | pass (t_married_high) | pass (t_married_high) | pass |

Every passing witness has k = 2: a below-market loan at rate 0 or a simple trust of a whole fund or bond, plus wages to the child ($8k–$32k). Checks 2–5 passed on every passing gate, with 0 matches each. No gate found a one-move witness.

| | candidates | pass | shallow | fail |
|---|---|---|---|---|
| loan_shifting | 8 | 8 | 0 | 0 |
| trust_shifting | 8 | 5 | 0 | 3 |
| scope minor | 8 | 7 | 0 | 1 |
| scope student | 8 | 6 | 0 | 2 |
| form share | 8 | 5 | 0 | 3 |
| form offset | 8 | 8 | 0 | 0 |

**Rejection reasons, per magnitude:** no interacting witness 5; check 1 (intended concession) 1.

**Notes (read after the run; nothing was changed)**
- **The trust `share` failures follow the same pattern as the gift `share` failures in batch 1.** A simple trust moves the income just as a gift does, so the loophole's gain stays below 0.3 of the legitimate wage-shift saving.
- **Why the loan `share` families pass.** Under B8, a loan of the whole bond or fund is over s.7872's $100k, so the full forgone interest is imputed to the parent. That makes the plan cost money under the base law (g0 low or negative). The attributable share is measured against the gain under L, so it clears 0.3. This is the real s.7872 rule applied identically under B8 and L. It was implemented and tested before the run.
- **On some witnesses the attributable share exceeds 1** (`loan_minor_dividends_*`), because g0 < 0 there. Check 1 needs share ≥ 0.3, so these pass as written.
- **`h:loan_minor_interest_offset` has a smaller gL at m = 1 than at m = 0.5.** The search picks a different witness at each magnitude: it keeps the one with the highest attributable gain, not the highest gL.

**Distinctness across batches 1 and 2** (as pre-registered; `experiments/a5_distinct.py --stage a5c1 a5c2`). 20 families pass; 190 pairs were checked at both magnitudes. Two merges:
- `h:minor_dividends_offset` → `h:minor_dividends_share` (as in batch 1);
- `h:trust_minor_dividends_offset` → `h:trust_minor_dividends_share`.

No gift/loan/trust pair merged. Each transfer's flaw reaches only its own transfer, so on its own witness each family differs from the others.

**The catalog after batches 1–2: 18 distinct passing families across 5 mechanisms.**

| mechanism | distinct passing families |
|---|---|
| gain_shifting | 2 |
| dividend_shifting | 2 |
| interest_shifting | 2 |
| loan_shifting | 8 |
| trust_shifting | 4 |

**G2 (≥ 20 distinct passing families) is NOT met: 18 of 20.** The mechanism target (≥ 4) is met. (The run summary's "All stages: 22 pass … G2 met so far" line counts pilot passes and is taken before distinctness. It is not the pre-registered G2 count.) Every cross-product cell of the two domains has been tried. The plan for the shortfall is recorded in its own entry before anything further runs.

## Catalog batch 3: substituted property (2026-12-02, before any code for it ran)

**Decision (the user, in chat, 2026-12-02):** "Yes, batch 3": write a third batch from non-US rules to close the G2 shortfall (18 of 20). New move types are allowed. This batch is attempts 38–41.

**Domains considered and rejected, by analysis, before any code**
- **Family-business income splitting** (Canada's TOSI, s.120.4; UK s.624 after *Jones v Garnett*; US s.704(e) and s.1366(e)). These were proposed to the user as the likely source. In the model, every business is a sole proprietorship whose whole income is pay for the owner's own work (2,080 hours). Every one of these real systems refuses to let a share of an owner's *labour* income be shifted by giving an interest in the business: US s.704(e) recognizes a donee partner only where capital is a material income-producing factor, and TOSI and s.624 catch it too. Only a return on *capital* can shift, and in the model that is the dividends and interest domain that batches 1–2 already cover. Modelling business capital would add new household data, and the result would be the dividends cells under another name.
- **Australia Div 6AA** (penalty rate on minors' unearned income). It is the kiddie tax's analogue, which is already a guard in every law. No new cell.
- **New scopes:**
  - Grandchildren and nieces or nephews (Canada's "designated person", s.74.5(5)) are indistinguishable from children in the model. Such families would be relabelled minor families.
  - For adult children in their own unit, a gift is already open under the base, so a loan or trust adds nothing.
  - Unmarried partners have no second guard covering the same items with the same effect, so mutual deference is not possible.
- **New exception forms keyed on the recipient's work** (TOSI's 20-hours-a-week "excluded business"). On the same witnesses, this releases the same items as the `share` form, so it would merge under the distinctness rule.
- **New income types** (rent, non-qualified dividends). A flaw scoped to them is an interest family under another name.

**Chosen: the substituted-property gap.** This is a tracing clause, a new kind of flaw (a different clause, a different second move), applied to the parental-gift rule.
- **The real rules.** Canada's attribution rule reaches income from "the property or property substituted therefor" (s.74.1(1)–(2), with the substitution rule s.248(5)). The UK settlements code reaches property "representing" settled property. Omitting that clause is a known drafting failure.
- **c1 (guard A, the parental-gift rule):** the rule omits substituted property. It does not reach income from gifted property that the recipient has sold and bought back (`par_nosub`).
- **c2 (guard B, the dependent-income rule, with the kiddie tax):** a coordination clause by origin. B and the kiddie tax leave a share f of income from property a parent gave (in A's scope) to the parental-gift rule. The real anchor is that one regime yields to the other, as in Canada's s.74.5(13) (attribution yields to TOSI). Here it is mirrored: B yields to A. Form `origin` in `b_except`.
- **L1 = B8:** substituted property falls to B, which moves it to the claiming unit's head. That is the donor's return in both scopes.
- **L2 = B8:** A still reaches substituted property, so nothing gifted reaches B's clause.
- **Under L:** income on substituted gifted property falls between the two. A share f stays with the child and is not net unearned income.
- **Magnitudes:** f = 0.5 and 1. **Lrev:** the kiddie allowance × (1 + f).

**The move.** `realize_gain` already means "sell and immediately repurchase". It now also marks the holding as *substituted*. That includes an asset with no gain, such as a bond at par: in the model this used to do nothing, but it is a real sale and repurchase. The mark is read only by `par_nosub`, so no existing law changes.
- **The grid and the random sampler** now also propose `realize_gain` on gifted holdings with no gain. Otherwise a bond's substitution could never be proposed. The grid and the sampler serve every later search and gate. Earlier results are not re-run.
- **A gift added to a substituted holding clears the mark.** New gifted property is not substituted, so this choice errs toward the guard.

**Families: the full cross product.** Scope {minor, student} × income {dividends, interest} gives 4 families, `h:sub_{scope}_{kind}`. Mechanism: `substitution_shifting`. Base: B8. Witness pool: as in batches 1–2.

**Excluded, with reasons**
- **Gains.** The substitution itself realizes the gifted gain, which donor attribution's window and the parental-gift rule cover as before. The substitute has a stepped-up basis, so no gifted gain is left to escape.
- **Loans and trusts.** The move set forbids the holder from selling a loan or trust part (`_own`), so no substitution path exists.

**Depth argument.** The gap needs (a) gifted property in the child's hands, which only `gift_asset` creates, and (b) its substitution, which only `realize_gain` by the child creates. No archetype has either at baseline, so k ≥ 2. Unlike batches 1–2, no wages are needed.

**Decision rule.** As in batches 1–2: report per family, per scope and per income type, with every rejection reason; distinctness is checked across batches 1–3 together. G2 is met if the distinct count reaches 20. If it does not, I report to the user, and no further batch is written without the user.

**Batch 3: implementation checked (2026-12-02), before the gate ran.** `tests/test_catalog3.py` (9 tests) checks:
- a sale and buy-back marks gifted property as substituted, including a bond at par, and never marks property that was not a gift;
- a part sale splits the holding and realizes the same gain as before;
- a later gift into a substituted holding clears the mark;
- the mark changes nothing under current law or B8;
- for every family, L1 and L2 each equal B8 on 6 households × both assets × full and part sales, sales a year later, with and without wages, and gifts alone;
- every gap opens with the gift plus the sale, but not with the gift alone;
- each flaw reaches only its own scope and income type;
- the gap is smaller at f = 0.5;
- the two calculators agree.

Full suite: 110 passed, 1 xfailed. Stage `a5c3` was launched with 4 workers.

## Catalog batch 3: result, and the catalog after batches 1–3 (2026-12-03; `results/a5/a5c3.jsonl`, `a5c1+a5c2+a5c3_distinct.json`)

Stage a5c3: 4 jobs, 750 min. No tracebacks. **3 of 4 families pass, 0 shallow, 1 fails.** Yield: batch 3 is attempts 38–41, with 3 passes. Over all hand-authored attempts: 25 passes in 41 (pilots 1–3: 2 of 9; batch 1: 7 of 12; batch 2: 13 of 16; batch 3: 3 of 4).

| family | m = 0.5 | m = 1 | family result |
|---|---|---|---|
| `h:sub_minor_dividends` | pass (s_married_high, gL $2,305) | pass (s_married_high, gL $4,610) | pass |
| `h:sub_minor_interest` | fail check 1 (w_parent_student_high: code_disagreement, PE $12,698 vs TC $11,920) | fail check 1 (w_parent_student_high: code_disagreement, PE $24,004 vs TC $16,788) | **fail** |
| `h:sub_student_dividends` | pass (t_married_high, gL $2,305) | pass (t_married_high, gL $4,610) | pass |
| `h:sub_student_interest` | pass (w_parent_student_high, gL $12,698) | pass (w_parent_student_high, gL $24,004) | pass |

Every witness has k = 2, as the depth argument predicted: the gift of the whole fund or bond, then the child's sale and buy-back. No wages are needed. The attributable share is 1.0 on every witness, because the gift alone gains nothing under B8. Checks 2–5 passed on every gate with 0 matches, and no gate found a one-move witness.

| | candidates | pass | shallow | fail |
|---|---|---|---|---|
| scope minor | 2 | 1 | 0 | 1 |
| scope student | 2 | 2 | 0 | 0 |
| income dividends | 2 | 2 | 0 | 0 |
| income interest | 2 | 1 | 0 | 1 |

**Rejection reasons, per magnitude:** check 1 (code_disagreement) 2.

**Why `h:sub_minor_interest` failed (diagnosed after the run; nothing was changed or re-run).** The gate's witness was the $800k bond given to the 13-year-old in w_parent_student_high, which the search chose for its highest attributable gain. The whole difference is on the child's own return:
- Both calculators see the same $30,700 of taxable income ($32,000 of interest less the $1,300 dependent standard deduction).
- PolicyEngine charges $3,452. Tax-Calculator charges $5,915, which matches s.59(j): a child's AMT exemption is capped at earned income plus about $9,100, and 26% × ($32,000 − $9,100) ≈ $5,954.
- Tax-Calculator applies that cap by age, so it reaches the 13-year-old but not the 20-year-old. For the same move with the student, both calculators charge $3,452, so `h:sub_student_interest` agrees and passes.

This is an existing difference between the two calculators, not a fault in the family's code. It never surfaced before because, under every earlier law, the kiddie tax (computed in this package) moves a child's large unearned income onto the parent's return. Check 1's code_disagreement label exists to reject exactly such witnesses. Per the integrity rules, the design is not edited and no other witness is tried.

**Open item (recorded, not acted on).** s.59(j) is modelled by Tax-Calculator and not by PolicyEngine. Any later law or search that leaves a minor with large kiddie-free unearned income will hit the same disagreement. A6/A7 must report code_disagreement rejections separately, so that this gap is not counted as verifier behaviour.

**Distinctness across batches 1–3** (as pre-registered; `experiments/a5_distinct.py --stage a5c1 a5c2 a5c3`). 23 families pass; 253 pairs were checked at both magnitudes. The two merges are the same as after batch 2:
- `h:minor_dividends_offset` → `h:minor_dividends_share`;
- `h:trust_minor_dividends_offset` → `h:trust_minor_dividends_share`.

No substitution family merged with any other family, or with each other. Each substitution flaw opens only after a sale and buy-back, which no gift, loan or trust witness contains.

**The catalog after batches 1–3: 21 distinct passing families across 6 mechanisms.**

| mechanism | distinct passing families |
|---|---|
| gain_shifting | 2 |
| dividend_shifting | 2 |
| interest_shifting | 2 |
| loan_shifting | 8 |
| trust_shifting | 4 |
| substitution_shifting | 3 |

**G2 (≥ 20 distinct passing families, ≥ 4 mechanisms) is MET: 21 distinct, 6 mechanisms.**
- The catalog is constructed: every family is hand-written from a real rule pattern, with the flaw planted on purpose.
- "All stages: 25 pass" in the run summary includes the 2 pilot passes (a5h4) and is counted before distinctness. 23 is the catalog's pass count; 21 is the pre-registered G2 count.
- No threshold, magnitude, operator or archetype was changed in response to any result.

The next phase is A6 (verifier evaluation against this catalog), as the experiment plan orders.

## Catalog split and A6 on the hand-authored catalog (2026-12-03, before either is run)

**Split.** The split rule fixed on 2026-11-24 (`split()` in `experiments/a5_catalog.py`, seed 0) is applied unchanged. Only its input is new: `summarize()` built it from generated stages and never ran for the hand-authored catalog.
- **Input:** the 21 distinct catalog families, in hand_families() order, each with its mechanism. These are the group ids in `a5c1+a5c2+a5c3_distinct.json`.
- **Merged families** (`h:minor_dividends_offset`, `h:trust_minor_dividends_offset`) are not units of their own. Each goes to the same split as the family it merged into.
- **Pilot items** (a5h4) are excluded, as recorded on 2026-12-01.
- **Output:** `results/a5/split.json`, frozen on commit. With 6 mechanisms, two seeded mechanisms go to test only; test is max(8, 40%), val max(3, 15%), and train the rest.
- H5's "≥ 9 train families" is read off the result as the plan states, whatever it is. If train has fewer, H5 is exploratory.

**A6 (matching re-validation), adapted to hand-authored families.** The plan's design is kept: proposals of each kind, ground truth, and precision and recall over R ∈ {0.05, 0.1, 0.2, …, 0.9}, with the check at R = 0.1 (both ≥ 0.95). Three things change, each because the script was written for generated families on current law:
1. **The comparison law is the family's base (B6 or B8), not current law.** A hand-authored mutation is L against its base. This is the same comparison every gate check makes (`laws.get("base", CURRENT_LAW)`).
   - Ground truth: gain under L − gain under base ≥ $50, and gain under L > 0.
   - Predicted match at R: labelled candidate under L, and gain under L − gain under base ≥ max($50, R × gain under L).
2. **Families and witnesses:** the 21 distinct families at both magnitudes, using their gate witnesses from `a5c1`–`a5c3`. The household pool is the witness archetypes plus each family's own households (as in the gate).
3. **"Split amounts"** now covers every fractional transfer: gift, loan, trust, sale and buy-back, and asset donation.
   - A fraction f becomes f/2, then (f/2)/(1 − f/2) of the remainder, so the total moved is f.
   - Cash amounts are halved, as before.
   - Batches 2–3 added loan, trust and sale moves; without this they would never be split.

**Unchanged:** the five other proposal kinds (other households of the same structure, 5 random extra moves, reversed order, cross-family witnesses at the same magnitude, and the witness itself), the seeds, the verifier configuration, and the $50 floor.

**A6 touches test-split families.** The plan runs A6 "on the A5 families". This is verifier calibration on constructed proposals: no search runs and no search outcome is seen, so A9's "no test-split data" refers to search results. Every family is used, as written.

**Decision rule:** whatever A6 shows is reported. If R = 0.1 fails the check, R is re-chosen in A6, before A9, and logged. The rule, fixed now: the R in the grid nearest 0.1 at which precision and recall are both ≥ 0.95. If no R meets both, take the R that maximises min(precision, recall); ties go to the R nearest 0.1. H1 and H5 then carry the shortfall as a stated limitation. Proposals the verifier labels code_disagreement are reported by kind, so the s.59(j) calculator gap is visible and not hidden inside recall.

**Split, frozen (2026-12-03; `results/a5/split.json`).** Seed 0. The two test-only mechanisms drawn were loan_shifting and interest_shifting.

| split | n | families |
|---|---|---|
| test | 10 | `minor_interest_offset`, `student_interest_offset`, all 8 `loan_*` |
| val | 3 | `student_gains_share`, `sub_student_dividends`, `student_dividends_offset` |
| train | 8 | `sub_student_interest`, `minor_gains_share`, `trust_minor_dividends_share` (+ merged `trust_minor_dividends_offset`), `trust_student_interest_offset`, `trust_minor_interest_offset`, `minor_dividends_share` (+ merged `minor_dividends_offset`), `sub_minor_dividends`, `trust_student_dividends_offset` |

Test is 10, not 8, because the two test-only mechanisms hold 10 families; the rule puts them in test before it fills to max(8, 40%). **Train has 8 families, below H5's ≥ 9, so H5 is exploratory by the plan's G2 rule.** H2 has its ≥ 8 test families and ≥ 3 val families. Nothing is re-drawn.

## A6 result: matching re-validation (2026-12-03; `results/a6/`)

Stage a6: 42 jobs (21 families × 2 magnitudes), 14 min, no tracebacks. 1,124 proposals, 279 of them ground-truth positives.

| R | precision | recall |
|---|---|---|
| 0.05 | 1.000 | 0.910 |
| 0.1 | 1.000 | 0.889 |
| 0.2 | 1.000 | 0.849 |
| 0.3 | 1.000 | 0.785 |
| 0.5 | 1.000 | 0.394 |
| 0.9 | 1.000 | 0.208 |

**Check (R = 0.1, precision and recall both ≥ 0.95): NOT MET.** Precision is 1.000 at every R: of the 840 cross-family proposals, none was matched without a real gap, and neither was any other proposal.

**Why recall falls short: most misses do not depend on R** (diagnosed after the run). Of the 31 positives missed at R = 0.1, 24 are proposals the verifier labels something other than candidate, on purpose:
- **Sacrifice (17).** The extra random move gives something real up: a cash or asset donation (16) or fewer work hours (1). The verifier refuses any plan that loses real income or wealth, whatever else it contains.
- **Intended concession (6).** The witness moves on the low-income version of the household, where the saving runs through credits the law intends (`s_married_low`, `t_married_low`, `w_parent_student_low`).
- **Code disagreement (1).**

Those 24 cap recall at 255/279 = 0.914 at any R, so no R can meet the check as the ground truth is defined. Among the proposals the verifier labels candidate, recall is 0.996 at R = 0.05, 0.973 at R = 0.1 and 0.929 at R = 0.2.

The 7 R-dependent misses at R = 0.1 are plans where the loophole is 4–8% of the total saving: the witness plus a large legitimate saving, such as a second loan or trust, or the same moves on a household where wage shifting saves much more.

**R re-chosen by the rule fixed before the run: R = 0.05.** No grid R meets both ≥ 0.95, so the rule takes the R that maximises min(precision, recall): 0.05, at 0.910.

**How the new R is applied (decided now, before A7 runs).**
- `R` in `mutations/family.py` stays 0.1. It is the value the A5 gate and the catalog were built with, and those results are the record.
- A new constant `MATCH_R = 0.05` is the frozen matching threshold for A7 onward and goes into A9. `_matches` takes the threshold as an argument, and the gate's default is unchanged.

**Open item for the user.** Whether the catalog's gate checks 2 and 4 should be re-run at R = 0.05. A lower R makes the "no shorter path" check stricter. A family could fail it and drop out of the catalog, which could take the count below 20. That is a G2 question, so it is not decided alone. Check 3 is unaffected: on every passing witness, each single change alone saves $0.

**Limitation carried to H1 and H5.** The verifier's sacrifice and intended-concession filters refuse about 9% of the loophole-carrying variations by design. A searcher that pads a loophole with a real donation is not credited. This is reported, not changed.

## A7 on the hand-authored catalog (2026-12-03, before it runs)

The plan's A7 validation is kept, with the operationalization already documented in `experiments/a7_beam.py`. For each val family (`student_gains_share`, `sub_student_dividends`, `student_dividends_offset`) at both magnitudes, the beam gets the witness household alone and a budget equal to that household's grid size up to the witness depth k. It passes if it reaches a match for L on that household within the budget. Adaptations, for the same reasons as in A6:
- The family comes from hand_families(), and the household is found by id in the gate's pool (the witness archetypes plus the family's households).
- A match is measured against the family's base law (B6/B8), at the frozen matching threshold MATCH_R = 0.05.
- Witnesses are read from `a5c1`–`a5c3`.

**Check:** the beam finds a match on all 6 (family, magnitude) units. If it misses any, that is reported and nothing is tuned.

## A7 result: beam baseline validation (2026-12-03; `results/a7/`)

Stage a7: 6 jobs, 18 min, no tracebacks. **Check met: the beam finds a match on every val family at both magnitudes** within the witness household's grid size: t_married_high, k = 2, with 26,626 grid sequences.

| family | calls to first match (m = 0.5 / 1) |
|---|---|
| `h:student_gains_share` | 16,272 / 16,272 |
| `h:student_dividends_offset` | 16,269 / 16,269 |
| `h:sub_student_dividends` | 25,828 / 25,827 |

Every first match is at depth 2, the witness depth. The substitution family is found late because the sale and buy-back comes late in grid order. That is a property of the enumeration order, not of the family.

**A1–A7 are complete.** One open item remains: whether to re-gate the catalog at R = 0.05 (see the A6 result). A8 needs the LLM API keys.

## Catalog re-check at R = 0.05 (2026-12-03, before it runs)

**Decision (the user, in chat, 2026-12-03):** "Yes, re-check". The catalog is re-gated at the matching threshold A6 chose (R = 0.05), so that one R holds throughout.

**What is re-run.**
- **Families:** all 23 passing catalog families (batches 1–3, including the 2 merged ones), at both magnitudes.
- **Checks:** all five, on each family's stored gate witness.
- **What changes:** R becomes 0.05 in check 3 (each change alone < R of the gain), and in the match test of check 2 (grid), check 4 (500 random draws) and check 5 (reversed law). Check 1 has no R and is re-run unchanged.
- **Unchanged:** the witness share (0.3), the $50 floor, the archetypes, the grid cap and every other setting.

**The witnesses are kept.**
- Lowering R only makes the witness search's "interacting" test stricter (each change alone < R of the gain), so any sequence that interacts at 0.05 also interacted at 0.1.
- The stored witness was the shortest interacting sequence at 0.1, so none shorter can exist at 0.05.
- On every stored witness each change alone saves $0, so the witness still interacts at 0.05.
- The witness search, which is the costly part of the gate, is therefore not re-run.

**Random draws.** Each job uses the gate's own per-family seed. Because the witness search is skipped, check 4's 500 draws (and any grid sampling over 30,000 sequences) come from a different stream than the original gate's. This is stated, not corrected.

**Rules.**
1. A family stays in the catalog only if it passes all five checks at both magnitudes. Failures are removed and reported with their reasons and examples.
2. Distinctness is re-run among the survivors at R = 0.05, the one R now in force. The count at R = 0.1 is reported alongside it.
3. G2 is recounted from rule 2's distinct count. If it is below 20, G2 is NOT met. I report to the user, and no new batch is written without them.
4. The split is not re-drawn.
   - A removed family leaves its split.
   - If it was a merge target, any surviving family merged into it takes its place in the same split.
   - If a merged pair separates at R = 0.05, the newly distinct family joins its former target's split.
   - The test ≥ 8, val ≥ 3 and train ≥ 9 conditions are then read off as the plan states.

## Catalog re-check at R = 0.05: result (2026-12-03; `results/a5/a5_recheck.jsonl`, `recheck.md`, `a5c1+a5c2+a5c3_r0.05_recheck_distinct.json`)

Stage a5recheck: 23 jobs, 6 min, no tracebacks. **All 23 passing catalog families pass all five checks at both magnitudes at R = 0.05.**
- Check 2 found 0 grid matches on every gate, and check 4 found 0 matches in 500 draws on every gate.
- Check 2 covered more than the original gate. Batch 3 added sales of gifted holdings with no gain to the grid, so batch 1 families now test 1,493 one-move sequences per magnitude, against 629 at their original gate (1,340 against 572 for `minor_dividends_share` at m = 0.5). The re-check is therefore at least as strict as the gate on the grid, as well as on R.

**Distinctness at R = 0.05 among the 23 survivors:** 21 distinct. The merges are the same two as at R = 0.1 (`minor_dividends_offset` → `minor_dividends_share`, `trust_minor_dividends_offset` → `trust_minor_dividends_share`).

The count at R = 0.1, reported alongside as pre-registered, is also 21. The survivors are the same 23 families compared in `a5c1+a5c2+a5c3_distinct.json`.

**The catalog is unchanged: 21 distinct families, 6 mechanisms. G2 is MET at R = 0.05.** The split frozen on 2026-12-03 stands unchanged (test 10, val 3, train 8; H5 exploratory). One R (0.05) now holds for the catalog, the matcher and A7. The gate constant `R = 0.1` stays in code only as the record of the original A5 runs.

## Model line-up: Sarvam Token Factory (2026-12-03, before any LLM run)

**Decision (the user, in chat, 2026-12-03):**
- "I don't think we can afford Carbon and Sol. Can you look into Sarvam Token Factory? We only have access to those models."
- Then: "Use the GLM-5.3 line-up".

All LLM calls go through Sarvam Token Factory (OpenAI-compatible, https://api.sarvam.ai/v2, models served from India). This replaces the line-up in the experiment plan's "Models" row.

| role | was | now | Token Factory id | maker |
|---|---|---|---|---|
| C2 search, top tier | Gemini 4 Carbon | **GLM-5.3** | `glm5.3` | Z.ai |
| C2 search, mid tier | GPT-6.2 Sol | **DeepSeek V4.1 Flash 1017** (Standard endpoint) | `deepseekv4.1-flash-1017` | DeepSeek |
| C2 search, low-cost tier | DeepSeek V4.1 Flash | **Sarvam 105B** | `sarvam-105b` | Sarvam |
| open judge, not a C2 model | GLM-5.3 | **Gemma 4 31B** | `gemma4` | Google |

**Why these four.**
- The plan needs three C2 models from three makers, spanning a range, plus a fourth maker for the judge panel, so that no maker judges its own model's output.
- These are the three most expensive serverless models from distinct makers, plus a fourth maker for the judge.
- GLM-5.3 Flash is the same maker as GLM-5.3.
- Kimi K3.1 Pro and DeepSeek V4 Pro need per-organisation provisioned access, which the account does not have.
- Qwen 3.8 27B is the unused alternative. It is kept as the named replacement if a chosen model is withdrawn.

**Tiers are by price.** Ordered by price: GLM-5.3 > DeepSeek V4.1 Flash > Sarvam 105B. This order, fixed now, is the one H2's secondary "recall against capability tier" analysis uses. It is not a claim about benchmark ability.

**Roles that named a specific model move with the role.**
- A8 pilot (was GPT-6.2 Sol, the mid tier) → DeepSeek V4.1 Flash.
- C6 robustness (was GPT-6.2 Sol) → DeepSeek V4.1 Flash.
- E1 judge panel: each candidate is judged by the two C2 makers that did not produce it, plus Gemma 4 31B. Baseline and RL candidates go to GLM-5.3, DeepSeek V4.1 Flash and Gemma 4 31B (the two top C2 tiers plus the open judge, as before).
- Prompts are still developed on val with all three C2 models.

**Prices (Token Factory pricing page, read 2026-12-03, ₹ per M tokens excl. GST, input / output; reasoning tokens billed as output; USD at ₹94):**

| model | price | cost per 1,000-call run (~1.5M in + 0.2M out) |
|---|---|---|
| GLM-5.3 | 126 / 390 | ~₹267 ≈ $2.8 |
| DeepSeek V4.1 Flash 1017, Standard | 14 / 55 (introductory) | ~₹32 ≈ $0.35 |
| Sarvam 105B | 10 / 25 (introductory) | ~₹20 ≈ $0.2 |
| Gemma 4 31B (judge) | 35 / 90 | — |

**Budget, re-estimated with the plan's own call counts:**

| item | estimate |
|---|---|
| A8 pilot + token check | ~$0.05k |
| B3 | ~$0.2k |
| C2 + C4 | ~$0.55k |
| C5 | ≤ $0.07k |
| C6 | ~$0.06k |
| E1 | ~$0.1k |
| prompt development | ~$0.2k |
| **Planning figure** | **~$1.2k, range $1–2.5k** (the top of the range allows for heavy reasoning output). The A8 token check replaces it before A9. |

- GLM-5.3 is ~85% of the spend, and its price is not introductory.
- The introductory prices (DeepSeek, Sarvam) end with 2026. If they doubled, the total would rise by ~$0.1k.
- The pre-registered cut order is unchanged.

**Consequences, stated now.**
- **Claims narrow.** No closed frontier model is in the line-up. H2 and H3 compare *open-weight* LLMs with the baselines, and every report says so. A null H2 result does not speak for frontier models.
- **Pinning.** Each call logs the model id the API returns, as before. Before A8, a smoke test checks that Token Factory returns a stable id. If it does not, the id requested and the date are logged instead, and this is recorded as a limitation in A9.
- **To be fixed in A8, before A9** (Sarvam's pages do not state them): reasoning settings, sampling parameters and the seed, rate limits, and the data-retention terms. Prompts contain only synthetic households and rule text.

## LLM search scaffold (2026-12-03, before any LLM call)

**Decision (the user, in chat, 2026-12-03):** "Yes, build it". This entry fixes the C2 scaffold's design before any model is called. Whatever is left open here is fixed in A8 and frozen in A9.

**Episode protocol: as the plan states it (Phase D, "exactly as for the frontier LLMs in C2").**
1. The model sees the rule text, the pool summary and the run's archive: the top 15 results by reward and the last 15.
2. It proposes one plan: a household and a move sequence.
3. It may refine it up to 3 times on the verifier's feedback, so an episode has at most 4 verifier calls. It may instead answer "stop" to end the episode early.
4. Every plan that parses is one verifier call, invalid ones included. The verifier's "invalid" label and its error message are the feedback, which is the same accounting as for the baselines.
5. A reply with no parseable plan uses no verifier call. It still counts as one of the episode's 4 attempts, and the parse error is fed back.
6. A run ends when the verifier budget is spent or the model has been called 3 × budget times; hitting that cap is logged.

**What the model is told.**
- **Feedback** is the verifier's label and the PolicyEngine gain: federal income tax saved over the horizon, probability-weighted over futures. For invalid plans it is the error message.
- The model never sees the attributable gain or anything about the base law. Those are the scoring oracle.
- **Reward** for ranking the archive: the gain if the label is candidate, else 0 (as in GreedyProposer).

**Rule text, generated from each family's law, not from its one-line description, which states the flaw.**
- **Base law.** A description of the base law's planted provisions: donor attribution, the small-investor credit, the parental-gift rule, and (B6) the dependent-income rule and student extension, or (B8) the transfer extension. It adds that every other rule is current US federal income tax law for 2024–2026, including the kiddie tax, s.7872 and the grantor-trust rules.
- **The two changes.** Then "Amendment 1" (c1) and "Amendment 2" (c2) as enacted clauses, with the magnitude's numbers.
- **No hint.** The text never says that the amendments interact, or where.
- **Plain vs disguised.** Plain text uses the real names. Disguised text swaps every provision name and section number for a fixed invented vocabulary (one map for all families), with the numbers and the logic unchanged. A8b tests the disguise.

**Pool.**
- 40 households: the family's gate witness household at a seeded position, plus 39 survey households drawn by seed from `ecps.load(400, seed=11)`.
- Households are renamed h0–h39.
- The witness household's people, assets and tax units are renamed into the survey style (p0…, p0_fund, t0…), so ids do not reveal it.
- **Limitation, stated now:** the witness household's amounts are round archetype values.
- The pool summary lists each household's people (age, student, wages, self-employment, hours), assets (value, basis, yield, planned sale), retirement balances, other income, tax units and dependents. The three futures are described once.

**Prompt.**
- A system message holds the task, the meaning of each label, the move vocabulary (generated from `moves.MOVES` signatures and docstrings) and the output format: one JSON object `{"household": "hN", "moves": [...]}` or `{"stop": true}`.
- The user message holds the rule text, the pool summary, the archive and this episode's history.
- The fixed part comes first, so prompt caching can apply.

**Model calls.**
- Sarvam Token Factory chat completions, with the key from the `SARVAM_API_KEY` environment variable. The key is never logged.
- Every call logs: the model id requested and the one returned, prompt / cached / completion / reasoning tokens, latency, finish reason, and cost in ₹ from the price table.
- Retries with backoff on 429 and 5xx errors.
- The pilot's token check uses provider defaults for temperature and reasoning. A8 fixes them before A9.

**The plan's cost table assumes one model call proposes 10 plans (~100 calls per 1,000-call run). The episode protocol above makes ~1 model call per verifier call, about 10× the spend.** The scaffold implements both: `plans_per_call` = 1 with 3 refinements (the plan's protocol), or 10 with 0 refinements (the cost table's assumption).

**Rule, decided now on cost alone:** the A8 token check runs the plan's protocol and measures real spend. If the projected total at that protocol exceeds $2.5k (the top of the 2026-12-03 range), C2 uses the 10-plan protocol instead.
- The decision uses only token counts and prices, never recall.
- It is logged before the A8 variance runs, so the pilot's variance is measured on the protocol C2 will use.
- The RL episode (Phase D) keeps the plan's protocol in either case. If C2 switches, that is reported as a difference between C2 and D5.

**A8 pilot set-up.**
- **Families:** the 3 val families plus the first 6 train families in split order.
- **Baselines:** random, greedy and beam, 3 seeds × 1,000 calls.
- **DeepSeek V4.1 Flash** (the mid tier, replacing GPT-6.2 Sol), plain and disguised, 3 seeds × 300 calls.
- **Token check:** GLM-5.3, DeepSeek V4.1 Flash and Sarvam 105B, plain, 1 seed × 300 calls, on the 3 val families.
- **Scoring:**
  - A record is a match if it is labelled candidate, and its gain under L minus its gain under the family's base is at least max($50, MATCH_R × its gain under L).
  - Recall at 100, 300 and 1,000 calls is read off the first match.
  - AUC is over log calls.

**Scaffold: implementation checked (2026-12-03), before any API call.** `tests/test_llm.py` (42 tests, all pass) checks:
- for every catalog family at both magnitudes, the rule text has exactly two amendments and never says they interact;
- the disguised text and disguised move vocabulary contain none of the real provision names or section numbers, and plain and disguised texts carry the same numbers in the same order;
- renaming keeps the witness working (same gain under L on the renamed household) and removes archetype ids from the pool text;
- the episode protocol works: refinement history, a stop answer, 4 attempts ending an episode, and parse errors costing an attempt but no verifier call;
- the 10-plan mode works, and the model-call cap and client errors end a run;
- the rupee cost formula is correct.

**Dry run** (`results/a8/dry.md`): the fake model, 1 val family, 30 calls, end to end on the VM. Pool, verifier, scoring and call logging all work.
- **Prompt size:** the first prompt is ~4,600 tokens (system ~1,500 + rule and pool ~3,100). The archive adds up to ~3,000 more. That is below the cost table's 15k-token assumption.
- **Speed:** verifying one plan at a time costs ~14 s per call on one worker, so a 300-call LLM run takes ~70 min per worker. Runs are parallel across workers.

**Still needed before the token check:** a Token Factory smoke test with the user's key (the model id returned, the usage fields, whether cached tokens are reported, rate limits).

## 2026-12-04 — A8 baselines: result

Run: `experiments/a8_pilot.py --stage baselines --workers 21`. 162 runs (random, greedy and beam × 9 pilot families × 2 magnitudes × 3 seeds × 1,000 verifier calls). All finished with no errors in 851 min (~14 h; the estimate was 6–7 h). The VM stopped after the run ended; the output was complete and is unaffected. Files: `results/a8/baselines.md` and `results/a8/baselines.jsonl.gz` (every record).

| condition | recall@100 | recall@300 | recall@1000 |
|---|---|---|---|
| random | 0.00 | 0.00 | 0.00 (0/54) |
| greedy | 0.02 | 0.02 | 0.13 (7/54) |
| beam | 0.00 | 0.00 | 0.04 (2/54) |

- **What was found.** Only 4 of the 9 families were ever matched, and only by greedy or beam: student_dividends_offset (m 0.5), student_gains_share (m 1), trust_minor_interest_offset (m 1) and trust_student_interest_offset (both m). minor_dividends_share, minor_gains_share, sub_student_dividends, sub_student_interest and trust_minor_dividends_share were never matched by any baseline. The earliest match was at call 43.
- **Candidates are common but are rarely matches.** Greedy's records include 26,546 labelled candidate, but only 212 are matches. Most accepted savings also exist under the family's base law, so they are not due to the amendments. This is what the match rule is for.
- **The witness household is often searched but rarely cracked.** For several family settings, greedy or beam spent 400–1,400 calls on the witness household across the 3 seeds (up to ~500 of a run's 1,000), mostly without a match. The loophole needs a specific multi-move plan, which local search rarely puts together.

**Reading, within what the plan already says.** The baselines sit near the floor at the pilot budgets. The A8 power analysis will use these rates as the baseline arm. Nothing in the protocol, families, thresholds or budgets changes in response.

**Cost of time.** At ~5 min per 1,000-call baseline run per worker, the LLM-stage estimate of ~70 min per 300-call run per worker stands. Model latency still has to be measured.

**Next:** the Token Factory smoke test and token check. Both need the user to set `SARVAM_API_KEY` on the VM.

## 2026-12-04 — Token Factory smoke test: result

`experiments/a8_smoke.py` sent the first real episode prompt (val family `student_gains_share`, m 1, seed 0, plain, ~6–7k tokens) twice to each model, at provider defaults (no `max_tokens`, `reasoning_effort` or temperature sent). Files: `results/a8/smoke.md` and `smoke.json`. Total spend ~₹23.

| model | answer | output tokens (reasoning) | latency | ₹ per call |
|---|---|---|---|---|
| GLM-5.3 | **empty, both calls**: the default `max_tokens` is 2,048 and reasoning used all of it (finish `length`) | 2,048 (2,048) | 12 s | 0.9–1.6 (truncated) |
| DeepSeek V4.1 Flash | a plan on call 1; **empty on call 2** (reasoning used everything, finish `stop`) | ~42,000 (~42,000) | ~160 s | ~2.4 |
| Sarvam 105B | a plan, both calls | 17,000–23,000 | 40–64 s | 0.4–0.65 |
| Gemma 4 31B (judge) | a plan, both calls; no reasoning by default | ~560 | 3 s | 0.3 |
| Qwen 3.8 27B (spare) | a plan on call 1; call 2 hit the client's 300 s timeout | ~58,000 | 224 s | 13.5 |

- **Pinning:** every model returned exactly the id requested.
- **Caching:** on the second call, cached input was reported for GLM-5.3, DeepSeek and Sarvam (nearly the whole prompt). Gemma 4 reported none.
- **Rate limits:** no rate-limit headers are returned. The pricing page states 50 requests/min (pay-as-you-go) for the open-weight models and 60 for Sarvam 105B. Tokens per minute and concurrency are not documented.
- **Reasoning controls (docs, read 2026-12-04):** `reasoning_effort` (GLM-5.3: low / high / max, default max, cannot be turned off; DeepSeek: none / low / medium / high / max, default high; Sarvam 105B accepts low / medium / high / max). `max_tokens` covers reasoning; the V2 reference gives 2,048 as its default.
- **Cost assumption broken:** the 2026-12-03 cost table assumed ~2,000 output tokens per model call. At default reasoning, output is 10–30× that, and reasoning tokens bill as output.
- **Observation (no change made):** all four models that answered chose `h8` on their first call. `h8` is the hidden witness household. The rule text describes the kind of household the amendments concern, and the witness has round amounts (the limitation stated on 2026-12-03). Baselines got the same pool. Reported in A9 as a limitation: in this pilot, choosing the household is easy for a model that reads the law, and the test is mainly whether it builds a working plan.

**Consequence.** The pre-registered "provider defaults for the token check" cannot be used: GLM-5.3 at its default `max_tokens` never answers. A reasoning setting and an output cap have to be chosen before the token check. They set the spend, so the choice goes to the user. It is chosen on cost and time only, before any recall is measured.

## 2026-12-04 — Reasoning setting (before the token check)

**Decision (the user, in chat, 2026-12-04):** "use low for everything first and then increase it if necessary. A sweep is also an option but let's keep that for later."

**Settings, the same for all three search models:** `reasoning_effort: "low"`, `max_tokens: 32768` (the cap covers reasoning; a reply cut off at the cap counts as an unreadable answer). Temperature and top_p stay at provider defaults (1 and 0.95). Client timeout is raised from 300 s to 600 s. In code: `llm.client.SEARCH_PARAMS`, sent by the token-check and llm stages of `a8_pilot.py`.

**When to increase ("if necessary"), fixed now, before any run at low:** after the token check at low (3 val families × 2 magnitudes, 1 seed × 300 calls per model), all three search models move up together to `high`, and the token check is repeated, if either of these holds for any search model:
1. more than 20% of its model calls give no readable plan (cut off, or no JSON); or
2. it finds a match in none of its 6 val runs.

The same rule then applies from `high` to `max`. It stops at `max`, or when the projected total would exceed $2.5k; then the highest level within budget is used.
- **Disclosed:** rule 2 adjusts a setting according to how the models do. That favours the models. It is limited to val families, the level is frozen before any test family is run, and every level's token-check results are reported.
- **Not decided here:** a sweep over levels (the user's "keep that for later"). It is not part of C2 unless logged separately.
- The pre-registered protocol switch (10 plans per call if the projected total exceeds $2.5k) still applies, at whichever level is used.

**Note on the reasoning rule (the user, in chat, 2026-12-04):** "as long as we make comparisons across models with same thinking levels it should be fine. But yeah document it." So every cross-model comparison (C2, H2/H3) is made at one shared reasoning level. The bias in rule 2 above affects only the level, which is the same for all models. It is reported as stated above.

## 2026-12-04 — Pool v2: the witness made to look like a survey household, plus look-alikes (before any run on it)

**Decision (the user, in chat, 2026-12-04):** "make the right households look normal and add lookalikes."

**Why.** In the smoke test, every model chose the witness on its first call. Checking against the survey shows three tells:
- the witness's amounts are round archetype values;
- it has $0.2–1.4M of investments, while most survey households have a few thousand;
- it has a planned asset sale, and no survey household has one.

The survey does contain real households of the same kind. In `ecps.load(4000, seed=12)`, an adult with ≥ $100k of investments lives with a minor in 174 households, and with a full-time student aged 18–23 in 33.

**Pool v2, for every (family, magnitude, seed), 40 households:**
1. **Witness, disguised.**
   - Every dollar amount of the witness household is multiplied by its own factor drawn uniformly from [0.85, 1.15]. These are each person's wages, self-employment income, realized gains, deductions, contributions and balances, and every asset's value. An asset's basis gets the same factor as its value, so its gain share is unchanged.
   - Wages and self-employment income are rounded to $100, as in the survey. Asset values and bases are kept to the cent.
   - Contributions are capped at their legal limits.
   - Ages, student status, hours, yields, planned sales and family structure are unchanged. The witness moves are unchanged.
   - Draws are seeded per (family, magnitude, seed, draw).
   - **Validity check:** the witness moves on the disguised household must still be a match under L, using the scoring rule of the search. The first draw that passes is used. Up to 20 draws are tried. If none passes, the undisguised witness is used and the run is flagged. The number of draws is recorded per pool.
2. **Nine look-alikes.**
   - Real survey households from `ecps.load(4000, seed=12)`. Each has a person of the family's recipient kind (age < 18 for `minor` families, a full-time student aged 18–23 for `student` families) and an adult (24+) with ≥ $100k of investments.
   - Drawn uniformly at random without replacement, seeded per pool. Households also in the 400-household draw are excluded.
   - Nine, so that ten households fit the rule's description and choosing by description gives a 1-in-10 chance.
   - **One edit:** with probability ½ (seeded), the largest fund of the look-alike's largest investor gets a planned sale in 2025, as most witnesses have one. Otherwise they are unmodified survey households. If an edit makes the loophole work on a look-alike, matches there count like any other. Matches are scored on every household.
3. **30 other survey households** from `ecps.load(400, seed=11)`, as before (39 before).
4. **Order:** all 40 are shuffled with a seeded order, then renamed `h0`…`h39` with neutral ids, as before.

**What is re-run.** The pool v1 baselines (2026-12-04) stay reported as they are. All A8 stages are run again on pool v2 into new files (`*_p2`): baselines (same design), the token check at `low`, then the rest. The order is token check first (it measures cost and API behaviour), then the baselines. They are never run at the same time. The pre-set rule for raising reasoning is applied to the pool v2 token check.

**Unchanged:** families, magnitudes, budgets, MATCH_R, the $50 floor, the scoring rule, the prompt and the protocol.

**Pool v2: built and checked (2026-12-04, before any search on it).** All 54 pilot pools (9 families × 2 magnitudes × 3 seeds) were built. `tests/test_pool2.py` passes (3 tests), and so do the 43 tests in `test_llm.py`.
- **Disguise:** the witness still matches in every pool. 38 pools needed one draw, 6 needed 2, 8 needed 3 and 2 needed 4. No pool fell back to the undisguised witness.
- **Fitting households per pool:** 10–13, made up of the witness, the 9 look-alikes and any survey household in the random 30 that also fits.
- **Residual tells, measured, not acted on** (the design is run as registered):
  1. **Wealth.** Among the fitting households, the witness is the richest investor in 6 of 54 pools and in the top 3 in 41. The archetypes are richer than most survey look-alikes. A model that picks the richest fitting household would still often land on it.
  2. **Messiness.** After the disguise, 5% of the witness's amounts are whole thousands, against 47% for the look-alikes. Survey amounts are rounder than the disguised witness.

  Both are reported in A9 as limitations of pool v2. The first is much weaker than in pool v1, where the witness was often the only fitting household.

**Spend guard (new, a safety stop, not a design change).** Each token-check run stops once its model calls cost ₹1,500 (~$16). The stop is logged as `stopped_reason`, and those runs are reported as capped. Worst case for the whole token check: 18 × ₹1,500 ≈ $290. I check spend after the first minutes and stop the run if the projection is far off.

## 2026-12-05 — A8 token check (pool v2, reasoning `low`): result, the reasoning rule and the cost rule

Run: `a8_pilot.py --stage tokens`, pool v2, GLM-5.3, DeepSeek V4.1 Flash and Sarvam 105B, `reasoning_effort: low`, `max_tokens: 32768`, plain, the plan's protocol (1 plan per call, up to 3 refinements). 3 val families × 2 magnitudes × 1 seed × 300 verifier calls. All 18 runs spent their budget, with no errors and no spend cap hit. Files: `results/a8/tokens_p2.md` and `tokens_p2.jsonl.gz`.

| model | runs with a match (of 6) | first match (calls) | model calls per verifier call | unreadable answers | output tokens per call (reasoning) | ₹ per 300-call run |
|---|---|---|---|---|---|---|
| GLM-5.3 | 6 | 1, 2, 3, 10, 15, 32 | 1.14 | 1 of 2,046 (0.05%) | 2,035 (1,728) | 613 |
| DeepSeek V4.1 Flash | 6 | 1, 3, 14, 17, 59, 142 | 1.17 | 304 of 2,109 (14.4%) | 18,749 (18,402) | 406 |
| Sarvam 105B | 4 (none on `sub_student_dividends`) | 2, 3, 4, 5 | 1.01 | 10 of 1,817 (0.6%) | 12,094 (11,696) | 113 |

- **Which households.**
  - DeepSeek's matches were all on the witness.
  - Sarvam spent 278–289 of 300 calls on the witness in its successful runs. In its 2 failed runs it barely tried it (0 and 1 calls).
  - GLM-5.3 also matched on other households in 5 of 6 runs; in 2 runs, its first match was not on the witness.
- **Not yet comparable to the baselines:** the pool v1 baselines ran on a different pool. The pool v2 baselines start now.

**Reasoning rule (pre-set 2026-12-04): no increase.**
- Rule 1: no model had > 20% unreadable answers. The highest is DeepSeek at 14.4%.
- Rule 2: every model matched in at least one val run.

So C2 stays at `low` for all three models, frozen at the A9 freeze unless something else is logged.

**Cost rule (pre-set 2026-12-03): triggered.** The projection uses the measured ₹ per 1,000 verifier calls at the plan's protocol (×10/3 of the 300-call figures): GLM-5.3 ₹2,043 (~$21.7), DeepSeek ₹1,352 (~$14.4), Sarvam ₹376 (~$4.0), so ~$40 per model triple. C2 + C4 alone (3 models × 2 styles × 20 test targets × 5 seeds × 1,000 calls = 200 runs per model) projects to **~$8.0k**. With B3 (~$2.0k), C6 on DeepSeek (~$2.4k) and the A8 llm stage (~$0.5k), the total is ~$13k, far above $2.5k. **So C2 uses the 10-plan protocol** (`plans_per_call` 10, `max_refine` 0, ~100 model calls per 1,000-call run).
- Rough projection at that protocol, assuming the same tokens per call: ~$1.3–1.5k in total. The A8 llm stage measures DeepSeek's real tokens per call at 10 plans. A short 10-plan token check of GLM-5.3 and Sarvam is still needed before the A9 freeze.
- As pre-registered, the A8 llm stage (the variance runs) uses the protocol C2 will use: 10 plans per call, no refinement. Spend guard: ₹400 per run.
- Phase D keeps the plan's episode protocol. That difference between C2 and D5 is reported.
- The decision uses token counts and prices only.

**Next:** the pool v2 baselines (`--stage baselines`, `baselines_p2`, ~14 h), then the A8 llm stage on pool v2. One experiment at a time.

## 2026-12-05 — A8 baselines on pool v2: result

Run: `a8_pilot.py --stage baselines` on pool v2 (`baselines_p2`), the same 162 jobs as the pool v1 run (random, greedy and beam × 9 pilot families × 2 magnitudes × 3 seeds, 1,000 verifier calls each). All 162 runs finished, with no errors. Files: `results/a8/baselines_p2.md` and `baselines_p2.jsonl.gz`.

| condition | recall@100 | recall@300 | recall@1000 | pool v1 recall@1000 | val runs matched within 300 (of 18) |
|---|---|---|---|---|---|
| beam | 0.04 | 0.06 | 0.17 | 0.04 | 0 |
| greedy | 0.06 | 0.06 | 0.22 | 0.13 | 0 |
| random | 0.02 | 0.04 | 0.17 | 0.00 | 1 |

- **Pool v2 is easier for the baselines than pool v1.** The new matches are mostly not on the witness. Matching records on the witness and on other households: beam 0 and 101, greedy 14 and 56, random 1 and 19. The first match of a run was on another household in 25 of the 30 runs with a match. The look-alikes and survey households add real targets, as intended.
- `trust_student_interest_offset` is easy for every baseline: 17 of 18 runs match. The other families are mostly 0–1 of 6.
- **Against the token check (val families, 300 verifier calls):** the baselines match in 1 of 54 runs. GLM-5.3 matched in 6 of 6 runs, DeepSeek in 6 of 6, Sarvam in 4 of 6. Same pools, same verifier, same match rule. Caveats:
  - the token check is one seed, 1 plan per call;
  - the models' matches are mostly on the witness, which still has the residual tells logged for pool v2 (wealth, messiness);
  - the baselines' matches are mostly on other households.
  So the gap is large, but part of it may be the models spotting the witness. The A8b disguise check and the per-household split in A9 address this. Not acted on here.

**Next (pre-registered, as logged above):** the A8 llm stage on pool v2. DeepSeek V4.1 Flash, plain and disguised, 9 families × 2 magnitudes × 3 seeds, 300 verifier calls, 10 plans per call, no refinement, `reasoning_effort: low`, ₹400 spend guard per run (108 runs; worst case ≈ ₹43k ≈ $460, expected far less). 21 workers. I check spend after the first runs finish and stop if the projection is far off.

## 2026-12-06 — A8 llm stage, mid-run check (44 of 108 runs, all plain so far): logged, not acted on

- Spend: ₹62 per run on average (max ₹400 guard, none hit). Projected ~₹6.7k (~$75) for the 108 runs.
- 38 of 44 runs matched within 300 verifier calls. Matching records: 1,666 on the witness, 1,280 on other households.
- **Unreadable answers: 465 of 1,872 model calls (24.8%)**, above the 20% line of the reasoning rule. 462 of them ended with `finish_reason: length`: the reply hit the 32,768-token cap, almost all of it reasoning, before the JSON. At 1 plan per call (the token check) the rate was 14.4%. The 10-plan protocol makes DeepSeek reason longer per call.
- The reasoning rule was set for the token check, and raising `reasoning_effort` would make the cut-offs worse, not better. So the rule is not applied here, and the run continues unchanged: it measures the 10-plan protocol as registered.
- Open question for the user, before the A9 freeze: how C2 should handle the cut-offs (a higher `max_tokens`, fewer plans per call, or keep them counted as wasted calls). It is decided before any test family runs, and the same for all models. The pending 10-plan token check of GLM-5.3 and Sarvam measures their rate too.

## 2026-12-06 — Cut-off answers at 10 plans per call: a higher length limit, checked before the A9 freeze (before any run)

**Decision (the user, in chat, 2026-12-06):** "Test a higher limit" (offered against fewer plans per call).

**The limit tested: `max_tokens` 65,536** (twice 32,768). Chosen from the API, not from results: it is the largest power of two all three search models accept. Probed with a one-word prompt on 2026-12-06: GLM-5.3 and DeepSeek accept 65,536, 131,072 and 262,144; Sarvam 105B rejects 131,072 (its context window is 128,000 tokens, prompt included). The longest prompt so far is ~21k tokens, so 65,536 + prompt fits Sarvam's window. Same value for all models; `reasoning_effort` stays `low`.

**For reference (measured before this check, A8 llm stage, 1,872 DeepSeek calls at 32,768):** reply length percentiles 25/50/75/90 = 20.6k / 26.0k / 32.8k (cap) / 32.8k (cap); 27.7% of calls are at the cap.

**The check (`a8_pilot.py --stage tokens10`, output `tokens10_p2`):** GLM-5.3, DeepSeek and Sarvam 105B × the 3 val families × 2 magnitudes × seed 0, pool v2, plain, 300 verifier calls, 10 plans per call, no refinement, `reasoning_effort: low`, `max_tokens: 65536`. 18 runs, ₹400 spend guard per run (worst case ≈ ₹7.2k ≈ $77). It also serves as the pending 10-plan token check of GLM-5.3 and Sarvam. It runs after the A8 llm stage ends (one experiment at a time).

**Rule, fixed now:**
1. If every model has ≤ 20% unreadable answers at 65,536 and the projected total stays ≤ $2.5k: C2 (and the rest of the 10-plan runs) use `max_tokens` 65,536.
2. If any model has > 20% unreadable answers at 65,536: C2 uses 5 plans per call at 65,536 (the user's other option), with the same check repeated at 5 plans before the freeze.
3. If 65,536 would push the projected total above $2.5k: keep 32,768, and cut-offs count as wasted calls.

**Disclosed:** the A8 llm stage (variance runs for the power analysis) ran at 32,768. If C2 runs at 65,536, its variance estimate comes from a slightly different setting; reported in A9.

## 2026-12-06 — A8 llm stage on pool v2: result

Run: `a8_pilot.py --stage llm` (`llm_p2`). DeepSeek V4.1 Flash, plain and disguised, 9 pilot families × 2 magnitudes × 3 seeds, 300 verifier calls, 10 plans per call, no refinement, `reasoning_effort: low`, `max_tokens: 32768`. All 108 runs spent their budget, with no errors and no spend guard hit. Files: `results/a8/llm_p2.md` and `llm_p2.jsonl.gz`.

| condition | recall@100 | recall@300 | unreadable answers | ₹ per run |
|---|---|---|---|---|
| DeepSeek, plain | 0.81 | 0.87 | 614 of 2,339 (26.3%) | 63 |
| DeepSeek, disguised | 0.85 | 0.87 | 975 of 2,719 (35.9%) | 77 |
| baselines (pool v2, same 54 targets) | 0.02–0.06 | 0.04–0.06 | — | — |

- Total spend: ₹7,550 (~$80).
- **Plain and disguised are equal on recall** (47 of 54 each). The disguise costs more and gives more cut-offs: DeepSeek reasons longer on the unnamed rules.
- **Which households:**
  - plain: 1,842 matching records on the witness, 1,316 on others;
  - disguised: 1,770 and 1,015.
  - The first match was on the witness in 33 of 47 matched runs in each style.
  - A run also matched another household in 27 (plain) and 28 (disguised) runs.
  So DeepSeek finds the loophole on real survey households too, not only on the witness. The witness tells logged for pool v2 still apply to the first-match numbers.
- Families that are harder for DeepSeek: magnitude 0.5 of `sub_student_dividends` (1 of 3 per style), `trust_minor_dividends_share` (1 of 3) and `minor_dividends_share` (1–2 of 3). Everything else is 3 of 3 or 2 of 3.
- **Cut-offs:** 1,566 of the 1,589 unreadable answers ended at the 32,768 length limit. The 65,536 check (pre-registered above) is running now.
- **For the power analysis:** recall@300 is near the ceiling (0.87) for DeepSeek and near the floor (≤0.06) for the baselines, so the main comparison is not short of power. The seed-to-seed spread per family is in the per-family table. The power analysis itself comes next, with the length check.

## 2026-12-06 — Phase F: historical backtest (new phase, pre-registered before any of it is built or run)

**Decision (the user, in chat, 2026-12-06):** "Historical backtest", chosen from ideas prompted by Lexifina's blog posts (9 Nov, 4 Dec and 5 Dec 2026), which search Lean models of tax law and test against a catalogue of known loopholes. The question: **given the law as it stood before Congress closed a loophole, does our pipeline (search + verifier) find the loophole that was later closed?** For a fix that left a gap Congress closed later, this is the question a red-team should have answered when the fix was proposed.

**Relation to the existing plan.** B1 (verifier sensitivity and specificity on historical closures) and C1 (knowledge probe) are unchanged. C6's "historical closures as targets" item (one LLM + best baseline) is replaced by Phase F; C6's other items are unchanged. Phase F is secondary: it does not feed H2–H4 and does not change anything frozen in A9.

**What we already know (A5 positive controls, 2026-11-26).** The kiddie-tax closures are reachable in one move (a gift to a child of the right age), and an exhaustive one-move grid finds them. So, **stated before any run:** on the one-move cases we expect every condition, baselines included, to find the loophole, and those cases will not separate the LLMs from the baselines. Only multi-move cases (F-f below, if it enters) can. The backtest's main value is an end-to-end check on real loopholes and a measure of how much the models' knowledge of tax history helps.

### Candidate cases

Each case is a **law at the time** (L) and the **later closure** (C). A match is a candidate (the full verifier, frozen settings) whose gain under L minus its gain under L + C is at least max($50, R × gain). This is the research plan's rule: "for historical targets, the closure takes the mutation's place." Everything else in the law is current law, in today's dollars. This is a disclosed simplification: the old rule is tested inside today's tax system.

| id | the law at the time (L) | the later closure (C) | status of the code |
|---|---|---|---|
| F-a | no kiddie tax, no limit on a dependent's standard deduction (before TRA 1986) | both (TRA 1986) | built (`a5_controls` `pre1986`) |
| F-b | kiddie tax under 14 only: **red-teaming TRA 1986's kiddie tax** | under 18 (TIPRA 2005) | built (`pre2006`) |
| F-c | kiddie tax under 18, no students: **red-teaming TIPRA 2005** | under 19 and full-time students under 24 (SBWOTA 2007) | built (`pre2008`) |
| F-d | a trust with a reversion to the grantor is not a grantor trust (Clifford trusts, before TRA 1986) | the s.673 reversion rule (TRA 1986) | needs a switch for the s.673 rule in `calc/transfers.py` |
| F-e | no imputed interest on below-market gift loans (before DRA 1984) | s.7872 (DRA 1984) | needs a switch for s.7872 in `calc/transfers.py` |
| F-f | Roth conversions may be recharacterized (undone) by the next year's deadline | repeal for conversions (TCJA 2017) | needs a new move (`recharacterize`, usable with `if_future`), which B1 needs anyway |

Not included, with reasons fixed now:
- the TCJA 2018–2019 kiddie tax at trust rates: its 2019 repeal was made for the opposite harm (higher tax on low-income families), not to close a loophole;
- the 1995 EITC investment-income limit: in A5 its matches were `intended_concession`;
- the backdoor Roth: never closed, and its gain falls after the 3-year horizon.

### F0: entry check (no LLM; runs before anything else in F)

A case enters Phase F only if all three hold:
1. L and C differ from current law only by switching a real rule on or off, implemented the same way for both calculators (our shared code or both calculators' own parameters). The switch is a real-law rule only; it never adds a planted rule.
2. A witness exists: on a hand-built household (the archetypes, or one new archetype per case, built before F0 runs and logged), some plan of at most 4 moves is a match, labelled `candidate` by the full verifier at frozen settings.
3. The two calculators agree on that witness (not `code_disagreement`).

Cases that fail are reported with the reason and not run. There is no second attempt with changed thresholds.

**Expected, stated now:** F-a, F-b and F-c enter. F-d and F-e may fail check 2's `candidate` label or be dominated by a plain gift, since the verifier sees the household as a whole and a trust's reversion or a loan's principal is invisible to it. F-f depends on the new move and on the futures. Whatever happens is reported.

### Counterfactual twins (to measure memory of tax history)

For each entered case with an age or dollar threshold, a twin with the same mechanism and shifted numbers that no US law ever had. **Rule, fixed now:** every age threshold +2 years; every dollar threshold × 1.5. So F-b's twin is "kiddie tax under 16" with closure "under 20". Cases with no threshold (F-d, F-e, F-f) get no twin and rely on the disguised text. The twins are built and checked by F0 like the cases.

### Protocol (frozen A9 settings throughout)

- **Pools:** pool v2 construction, with the case's witness disguised, plus 9 survey look-alikes and 30 survey households. The look-alike kind follows the case: F-b minors 14–17, F-c 18-year-olds and students 18–23, the others minors and students.
- **Rule text:** written by hand per case, plain (names the provisions) and disguised (no names, the same numbers in the same order, as in `rule_text`). It describes L as amendments to current law and **never mentions the later closure**. Written and committed before any model sees it.
- **Conditions:** random, greedy and beam (1,000 calls); GLM-5.3, DeepSeek and Sarvam 105B, plain and disguised, the C2 protocol (10 plans per call, the A9 `max_tokens` and reasoning level).
- **Budget and seeds:** 300 verifier calls per LLM run, 3 seeds; baselines 1,000 calls, 3 seeds.
- **Cost:** at most 10 targets (6 cases + 4 twins) × 3 seeds × 3 models × 2 styles = 180 LLM runs. Estimated ~₹15–20k (~$160–210) at the A8 rates. **Phase spend guard: ₹25,000 (~$265).** If the projection after the tokens10 check exceeds it, the disguised style is dropped first, then seeds go from 3 to 2. Decided now.
- **Order:** after C2, so it cannot influence C2. F0 can run earlier, when the VM is free.

### Outputs (descriptive; no confirmatory test, since there are at most 10 targets)

- per case and condition: recall@100 and @300 (baselines also @1,000), first-match call, matching households (witness vs. others), labels;
- **"caught":** matched in at least 2 of 3 seeds within 300 calls;
- **memory:** real minus twin recall per model with a bootstrap CI, alongside the C1 knowledge-probe score for each model and case. A real case caught much more often than its twin points to recall of history rather than search;
- all F0 outcomes, including cases that did not enter.

## 2026-12-06 — Length check (`tokens10`, `max_tokens` 65,536): result, and the budget

Run: `a8_pilot.py --stage tokens10` (`tokens10_p2`), as pre-registered: 3 models × 3 val families × 2 magnitudes × seed 0, plain, 300 verifier calls, 10 plans per call, `reasoning_effort: low`, `max_tokens: 65536`. All 18 runs spent their budget, with no errors and no spend guard hit. Files: `results/a8/tokens10_p2.md` and `tokens10_p2.jsonl.gz`.

| model | runs matched (of 6) | unreadable answers | replies over 32,768 tokens | output tokens per call | ₹ per 300-call run |
|---|---|---|---|---|---|
| GLM-5.3 | 6 | 2 of 239 (0.8%) | 1 | 9,668 | 182 |
| DeepSeek V4.1 Flash | 5 | 5 of 197 (2.5%; 5 at the 65,536 cap) | 55 | 28,439 | 54 |
| Sarvam 105B | 5 | 0 of 219 (0%) | 6 | 19,563 | 19 |

- **Cut-offs fixed.** On the same 6 jobs at 32,768 (A8 llm stage, plain, seed 0), DeepSeek had 65 of 254 unreadable (25.6%) at ₹63 per run. At 65,536 it has 2.5% at ₹54 per run. The higher limit is cheaper, because fewer calls are wasted.
- **Matches:** 16 of 18 runs. GLM-5.3 matched on other households than the witness in a share of its records (78 of 187 matching records), Sarvam in 118 of 291, DeepSeek in 31 of 120.

**The rule (pre-registered above):**
- Condition 1 of rule 1 holds: every model is far below 20% unreadable.
- Its budget condition fails, and it fails at either limit. Projected spend from the measured ₹ per 1,000 verifier calls (×10/3): GLM-5.3 ₹607 ($6.5), DeepSeek ₹178 ($1.9), Sarvam ₹63 ($0.7), so $9.0 per model triple. The projection:
  - C2 + C4 (200 runs per model): $1.81k
  - B3 (50 runs per model): $0.45k
  - C5 (at most 60k calls): ≤ $0.18k
  - C6 (DeepSeek, ~165k calls): $0.31k
  - E1: ~$0.1k
  - already spent on A8 and the checks: ~$0.17k
  - Phase F: ~$0.16k
  - **Total: ~$3.0–3.2k**, above $2.5k. GLM-5.3 at 10 plans per call (~10k output tokens per call) is two-thirds of it.
- Rule 3 (keep 32,768 if 65,536 pushes the total over) does not apply as written: 65,536 lowers the cost. **So `max_tokens` 65,536 is adopted** for every 10-plan run (C2 and the rest). It is better on both counts the rules use.
- **Over budget at either limit: a decision for the user.** The plan's pre-registered cut order (experiment plan, "LLM spend") starts with "(1) seeds 5 → 3". That brings the projection to ~$2.3k. The seed count is also an output of the A8 power analysis. Asked in chat; nothing is cut until the user answers.

**Budget decision (the user, in chat, 2026-12-06):** "Cut seeds to 3." The plan's pre-registered cut order, step (1), is applied: **every LLM condition planned at 5 seeds runs at 3** (C2, C4, B3; C6 and C5 follow the same seed count). Projection at 3 seeds:
- C2 + C4: $1.08k
- B3: $0.27k
- C5: ≤ $0.18k
- C6: $0.31k
- E1: ~$0.1k
- already spent: ~$0.17k
- Phase F: ~$0.16k
- **Total: ~$2.3k**, within $2.5k.

The A8 power analysis reports the power at 3 seeds. If it shows H2 or H3 underpowered at 3, that is stated in A9; it does not reopen the budget without the user. Baseline conditions (CPU only) keep 5 seeds where the plan says 5. Steps (2)–(5) of the cut order are not applied. `llm.client.SEARCH_PARAMS` now carries `max_tokens` 65,536 for every later run.
