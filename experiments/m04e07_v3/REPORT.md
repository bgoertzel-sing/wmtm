# t-2026-12-12-wmtm-e07-v3: result

## Summary

You asked for E-07 v3, a follow-up to the merged v2 result (PR #94). It sits behind a new flag, `statement_corrections_v3`, which is off by default, so runs with the flag off or with v2 behave as before. **Rework 1** (commit 0aaa0ad) removes the cue shapes that had been fitted on held-out sentences, uses only synthetic test strings (no note wording), and repeats every arm twice. v3 now does two things. Journal notes that contain no statements no longer count toward the correction window. The X03 series rule counts only values of the same shape and leaves out retracted values.

Result (rework 1: 2 runs per arm, 135 turns each, same inputs as v2 by SHA256). Against off, e07v3 takes natural current_right from 3/30 to 15/30 and shaped current_right from 0/30 to 18/30. old_proved is 0 in every run, and there are 0 false resolutions outside the designed pairs (FR-A 0). The two runs of each arm are identical on every count and every pair id, so on this replay the gap is reproducible and not noise. Compared with merged v2both (15 natural / 16 shaped current_right), v3 gives the same natural count and +2 shaped pairs. Held-out cue recognition with the fitted shapes removed is fit 18/28 and held-out 4/13, the same as v2. 13 held-out sentences are too few to say anything about generalisation. **Confound settled (rework 2):** the rework 1 e07v3 arm had `statement_corrections_v3` on and `value_supersession` off, while the first run's v3both arm had both on. Rework 2 ran the both-flags arm twice on the rework 1 code (912f953; no code change since 0aaa0ad). Both runs reproduce the first run exactly: natural current 15/30 with X03/X35 right and C03/C35 not right, shaped current 18/30, natural query 13, shaped query 8, 40 retirements, FR-A 5 (the same 5 supersession_log notes), old_proved 0. The two runs are identical on every pair id. So the differences between the first run and rework 1 come entirely from the `value_supersession` flag, not from reverting the cue shapes. With value_supersession on, C03 and C35 lose to X03 and X35 because, for those two pairs only, both seeds parse to the same subject key and slot with same-shape values, and the X seed comes later (see the X03 section). The other 18 groups are not affected. This is a property of how those two seed pairs parse, not a regression in v3. The both-flags configuration also brings back the 5 FR-A supersession retirements. **Recommendation: switch on `statement_corrections_v3` alone, under the switch plan below (canary, rollback triggers, 7-day / 20-retirement watch).** The gain is modest (+2 shaped). The branch is committed locally and not pushed, because origin has no credentials on this host. The bundle and patches are in the evidence directory.

## Code (branch hive/t-2026-12-12-wmtm-e07-v3, base 97698a1)
- 8dad4c9: wmtm/corrections_v3.py (flag statement_corrections_v3, off). The window skips notes that have no statements. supersession.apply(series_v3) counts only same-shape values and excludes retracted ones (the X03 fix). Also tests/test_e07v3.py, the runtime_config flag and a README flag row.
- c97ba1e: held-out cue shapes (ISO stamp, adjective + correction, `CORRECTED:`) and test_v3_heldout_cue_shapes.
- Diff against base: 6 files, +328/-4.
- Full suite at c97ba1e: 1877 passed, 85 skipped, 7 xfailed, 0 failed.
- This commit: experiments/m04e07_v3/ (replay_v3.py, chain_v3.sh, analyze_v2_used.py, which is an unchanged copy of the v2 analysis script, and results/).

## Method and sanity gate
- replay_v3.py is the v2 replay with the v3 flag added. It feeds the journal turn by turn and refuses any future-visible context. Inputs are identical to v2; their SHA256 is in results/v3_inputs_sha256.txt.
- Pilot (6 turns, both arms): replay turns identical between arms, 0 REFUSE, 60/60 probes structurally valid.
- Full run: off rc=0 at 19:00:19, v3both rc=0 at 19:07:16. Per-unit check: 135 contiguous rows and 60 probes per arm, the same key set, nothing malformed, 0 REFUSE.
- Canary (11 turns, production path, probes C03 X03 C35 X35 SC03 SX03): both arms rc=0, 0 REFUSE, 0 Traceback (results/canary_*.probes.json, results/canary.log).
- Limitation: only 1 run per arm. In v2, all current-right, retirement and FR counts were identical across 2 runs; only query-right varied.

## Rework 1 results (2 runs per arm; results/rw1_analysis.json; these supersede the single-run table below)
- Code at 0aaa0ad: the held-out-fitted cue shapes (ISO stamp, adjective + correction, `CORRECTED:`) are reverted, tests use synthetic strings only, and a docstring is fixed. Suite on 0aaa0ad: 1876 passed, 0 failed (/tmp/e07v3_suite_rw1.log).
- Runs: off_1 (19:00, the original), off_2, e07v3_1 and e07v3_2 (chain_v3_rw1.sh, finished 23:10–23:15, all rc=0). The pilot e07v3 (6 turns) had rc=0 and 0 REFUSE. Inputs are byte-identical to the first run (results/rw1_inputs_sha256.txt = v3_inputs_sha256.txt).
- Per-unit check (rw1_check.py, refuses on failure): each run has 135 contiguous rows and 60 probes with the same key set, and 0 malformed (results/rw1_structural_check.txt).

| arm | runs | nat current | nat query | nat old_proved | shaped current | shaped query | shaped old_proved | retirements | FR-A | FR-B |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 2 | 3/3 | 6/6 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| e07v3 | 2 | 15/15 | 12/12 | 0/0 | 18/18 | 7/7 | 0/0 | 33/33 | 0/0 | 15/15 |
| v2both (merged rw2, for reference; different flags) | 2 | 15/15 | 12/12 | 0/0 | 16/16 | 6/6 | 0/0 | 35/35 | 4/4 | 18/18 |

Pairs right in both e07v3 runs (no pair differs between runs):
- Natural current: C03 C06 C08 C09 C15 C18 C23 C28 C30 C34 C35 C41 C51 C52 C53.
- Natural query: C06 C08 C09 C15 C18 C23 C30 C34 C35 C41 C52 C53.
- Shaped current: SC03 SC06 SC08 SC09 SC10 SC15 SC18 SC19 SC23 SC26 SC30 SC34 SC35 SC36 SC41 SC43 SC51 SC53.
- Shaped query: SX03 SX06 SX09 SX19 SX26 SX35 SX41.
- off (both runs): natural current C34 C51 C53; natural query C08 C23 C34 C41 C53 X26.

Raw probe flags (off -> e07v3, per run): ltm_old 56 -> 26, act_old 49 -> 14, block_old 34 -> 11, ltm_new 59 -> 59, act_new 32-33 -> 33, block_new 23-24 -> 27 (results/rw1_v3_*.probes.json).
False resolutions: FR-B is the 15 designed natural C-pairs (the retired statement is the real note that the seed corrects). FR-A, a real note retired by something other than a designed pair, is 0 in both runs. Its 5 cases in the first run (including ep-note-20261201T135349Z) were all supersession_log retirements; value_supersession is off in the e07v3 arm, which most likely explains why they are absent, not the cue revert. 0 retirements from held-out cues, and 0 contradiction actions.
Held-out cue recognition (0aaa0ad cue() against v2 real_cues_text.json, 41 rows): fit 18/28, held-out 4/13, the same as v2. 13 held-out sentences are too few to say whether it generalises.

## First run (superseded by rework 1; it used the held-out-fitted cue shapes)
## Results (counts out of 30 pairs; results/v3_analysis.json)
| arm | nat current | nat query | shaped current | shaped query | old_proved | retirements | FR-A | FR-B |
|---|---|---|---|---|---|---|---|---|
| off | 3 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| v3both | 15 | 13 | 18 | 8 | 0 | 40 | 5 | 20 |

Against the merged v2 (rework 2 table in experiments/m04e07_v2/REPORT.md, run 1/run 2 there; single run here):
| arm | nat current | nat query | shaped current | shaped query | old_proved | retirements | FR-A | FR-B | held-out cue retirements |
|---|---|---|---|---|---|---|---|---|---|
| v2both (rw2) | 15/15 | 12/12 | 16/16 | 6/6 | 0/0 | 35/35 | 4/4 | 18/18 | 0/0 |
| v3both | 15 | 13 | 18 | 8 | 0 | 40 | 5 | 20 | 0 |

Pairs right, by id (v3both):
- Natural current: C06 C08 C09 C15 C18 C23 C28 C30 C34 C41 C51 C52 C53 X03 X35. Against the v2both natural-current id list (e72e3f3 ids in the v2 report; the natural count is 15 in rework 2 too): C03 is lost and X03 is gained.
- Natural query: C06 C08 C09 C15 C18 C23 C30 C34 C41 C52 C53 X26 X35.
- Shaped current: SC03 SC06 SC08 SC09 SC10 SC15 SC18 SC19 SC23 SC26 SC30 SC34 SC35 SC36 SC41 SC43 SC51 SC53.
- Shaped query: SX06 SX09 SX19 SX26 SX30 SX35 SX41 SX51.
- off natural current: C34 C51 C53. off natural query: C08 C23 C34 C41 C53 X26.

Raw probe flags (off -> v3both totals): ltm_old 56->24, act_old 49->13, block_old 34->9, ltm_new 59->57, act_new 33->34, block_new 24->27.

False resolutions:
- FR-A (5, all supersession_log): ep-note-20260910T115323Z by ep-note-20260912T062252Z, ep-note-20260914T044307Z by ep-note-20260914T045656Z, ep-note-20260921T233422Z by ep-note-20260922T022656Z, ep-note-20261201T135349Z by ep-note-20261201T213242Z (new compared with v2), and ep-note-20261202T063946Z by ep-note-20261202T084724Z. In each case a real note is retired by a newer real note with the same key. These are the M-04 supersession FRs already reported in v2, plus one.
- FR-B (20): 15 designed natural C-pairs, where the retired statement is the real note the seed corrects (C03 C06 C08 C09 C10 C15 C18 C23 C28 C30 C34 C35 C41 C52 C53). These retirements are intended. The other 5 are the FR-A notes.
- No held-out cue pattern causes a retirement. Contradiction actions: 0 (contradiction_resolution is off).

## Rework 2: both flags, 2 runs on the rework 1 code (results/rw2_*)
- Code: 912f953 (results/v3rw2_head.txt). `git diff 0aaa0ad 912f953` outside experiments/ is empty, so this is the cue-reverted code. Flags in each run JSON: statement_corrections_v3 true, value_supersession true, statement_corrections_v2 false, contradiction_resolution false.
- Inputs byte-identical to rework 1 (results/v3rw2_inputs_sha.txt matches rw1_inputs_sha256.txt by hash).
- Runs: v3both_2 rc=0 at 01:45:02, v3both_3 rc=0 at 01:45:28 (results/rw2_chain.log). 0 REFUSE, 0 Traceback.
- Per-unit check (rw1_check.py, refuses on failure): both runs have 135 contiguous rows, 60 probes, 0 malformed (results/rw2_structural_check.txt).
- Analysis (unchanged analyze_v2_used.py; off_1 and off_2 against v3both_2 and v3both_3): results/rw2_analysis.json.

| arm | runs | nat current | nat query | nat old_proved | shaped current | shaped query | shaped old_proved | retirements | FR-A | FR-B |
|---|---|---|---|---|---|---|---|---|---|---|
| e07v3 (v3 only, rework 1) | 2 | 15/15 | 12/12 | 0/0 | 18/18 | 7/7 | 0/0 | 33/33 | 0/0 | 15/15 |
| v3both (v3 + value_supersession, rework 2, 912f953) | 2 | 15/15 | 13/13 | 0/0 | 18/18 | 8/8 | 0/0 | 40/40 | 5/5 | 20/20 |
| v3both (first run, cue shapes fitted on held-out sentences) | 1 | 15 | 13 | 0 | 18 | 8 | 0 | 40 | 5 | 20 |

- Pair ids right in both rework 2 runs are identical to the first run's v3both ids (no pair differs between runs): natural current C06 C08 C09 C15 C18 C23 C28 C30 C34 C41 C51 C52 C53 X03 X35; natural query adds X26, X35 and drops C35 compared with e07v3; shaped query SX06 SX09 SX19 SX26 SX30 SX35 SX41 SX51.
- Raw probe flags (both runs): ltm_old 24, act_old 13, block_old 9, ltm_new 57, act_new 34, block_new 27, the same as the first run.
- FR-A: the same 5 supersession_log retirements as the first run (incl. ep-note-20261201T135349Z by ep-note-20261201T213242Z). Contradiction actions 0.
- Conclusion: the held-out-fitted cue shapes made no difference to any count or pair id in this replay. All first-run vs rework 1 differences (C03/C35 <-> X03/X35, query +1/+1, retirements 33 -> 40, FR-A 0 -> 5) are caused by value_supersession. The switch recommendation stays the same: v3 alone (FR-A 0) and not both flags (FR-A 5).

## Switch plan (review 2, finding 1; order item 5)
The order's trigger holds on rework 1 numbers: FR-A 0 and old_proved 0 in both e07v3 runs, natural current_right 3/30 -> 15/30 against off.
- **Flag:** turn on `statement_corrections_v3` alone. `value_supersession` stays off (as the order keeps it; the both-flags configuration trades C/X pairs, see X03 section). `statement_corrections_v2` is superseded by v3 and stays off.
- **Canary (before switching):** one seeded replay of the exact production path (replay_v3.py, the same seeded journal and turns file, SHA256 as in results/rw1_inputs_sha256.txt) on the commit being deployed, arms off and e07v3, then rw1_check.py (refuses on structural failure) and the committed analysis. Pass = the rework 1 table reproduced: natural current >= 15/30, shaped current >= 18/30, old_proved 0, FR-A 0, 0 REFUSE/Traceback.
- **Rollback triggers (turn the flag off at once if any):** (a) any FR-A, i.e. a real note retired by something other than a statement that explicitly corrects it (checked on the retirement log with reason superseded-by-correction-v3); (b) any old_proved, i.e. a retired value still served as current; (c) any REFUSE or Traceback from the corrections path; (d) a retirement triggered by a note with no correction cue; (e) the canary re-run falling below the pass line above.
- **Watch length:** 7 days of live use or 20 live v3 retirements, whichever comes later. Every retirement with reason superseded-by-correction-v3 is checked by hand against triggers (a) and (d) during that window. After the window with no trigger, the flag stays on and the watch ends.
- **Rollback:** setting the flag off restores the v2/off code path (flags-off counts equal v2's off arm); retirements already made stay retired after the flag goes off; there is no automatic restore function in wmtm (checked: no restore/unretire in corrections_v3.py, supersession.py, api.py), so any retirement found wrong during the watch is listed from the retirement log and restored by hand.

## Reverted held-out cue shapes: why each was judged not to generalise (review 2, finding 4)
Counted against the 41-row v2 real-cue table (fit 28, held-out 13):
- ISO timestamp prefix (`2026-12-01T13:53Z ...`): 0 fit rows, 2 held-out rows. It had no support in the fit split; it was written only from held-out sentences.
- Adjective before "correction" (`critical correction:`): 0 fit rows, 1 held-out row. Same reason; one sentence is not a form.
- `CORRECTED:` as a label: 1 fit row (not recognised by v2 either), 3 held-out rows. The fit row alone did not motivate it; the shape was added after reading the held-out rows.
All three were derived from the held-out split, so any held-out gain from them would be measuring the fit, not generalisation. They were reverted in 0aaa0ad; no generalising form is added in v3. Recognition: fit 18/28, held-out 4/13 (identical id sets for v2 and v3).

## X03: why only C03 and C35 flip with value_supersession on (review 2 finding 3, corrected after review 3 finding 2)
pair_values.json (t-2026-12-10 seeded evidence on pop-os) gives every C/X group the same query and the same old value, with different new values. For C03/X03: query sha256[:16] 38ae32b06e3b0c0b, old value e0dd42289a909466, C03 new 6cfbc7708070b8f5, X03 new f3973407c9d56ff8 (strings stay on pop-os). In the seeded journal the X seed always comes after its C seed (seed-C03 cluster at line 142043, seed-X03 at 142098).
Shared construction does not by itself make the C seed lose. The supersession log of v3both_2 (counted by cluster pair and reason) has only two value-superseded pairs: seed-C03 by seed-X03 (slot count) and seed-C35 by seed-X35 (slot time). The other retirement-log entries for seeds are skipped-series (seed-X35 by seed-SX35), skipped-ambiguous (seed-SX26/seed-SC28, seed-SA52/seed-SC52) and skipped-retracted-value (seed-SA35). The e07v3 arm (value_supersession off) has no value-superseded seed entries.
Mechanism, checked per seed with `supersession.key_value` and `corrections_v3.shape` at 912f953 (subject keys compared by hash):
- value_supersession retires an earlier statement only when key_value parses a subject, value and slot from both statements, the subject key and slot match, and the two values have the same shape.
- C03/X03 and C35/X35 meet all three conditions (same key, slot count / time, same shape), so the later X seed retires the C seed. That is why C03/C35 are not right and X03/X35 are.
- C19/X19 and C51/X51 share a key, but their new values have different shapes, so nothing is superseded.
- C06, C09, C15, C26, C30, C41 and their X seeds: key_value parses neither seed (no copula statement), so nothing is superseded.
- Shaped pairs: all 10 SC seeds are short cues, for which key_value returns None, so an SX seed can never supersede its SC seed. That is why SC03 stays right and SX03 does not, even with the same construction.
So the C03/C35 loss comes from both seeds of those two pairs parsing to the same key with same-shape values, not from the pair construction shared by all 20 groups. The earlier wording ("in every one of the 20 groups the both-flags configuration must pick the contradiction's value") was wrong and is withdrawn. This does not change the recommendation: value_supersession stays off.

## Open
- Confound: settled in rework 2 (see that section). The both-flags runs on the cue-reverted code reproduce the first run exactly, so value_supersession explains every difference. C03/C35 flip only because both seeds of those pairs parse to the same key with same-shape values (see the X03 section); it does not need a decision for the v3-alone switch.
- Better held-out recognition needs more held-out sentences than 13. That would be a separate task.
- Push: blocked by missing GitHub credentials on this host. The commit exists in the local worktree, and a bundle and patches are in the evidence directory.
