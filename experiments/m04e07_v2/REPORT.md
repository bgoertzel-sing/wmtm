# t-2026-12-12-wmtm-m04-e07-v2: result

## Summary

You asked for E-07 v2 (corrections recognised in real cue forms, inside a journal-note window, matched on subject and slot) and M-04 value supersession (a newer value for the same key retires the older one). Both are built behind flags that are off by default (`statement_corrections_v2`, `value_supersession`). Both were measured in a turn-by-turn replay with 4 arms and 2 runs per arm on e72e3f3; the e07v2 and v2both arms were then re-run twice on 00a441c, the code under review (rework 1). Retirements and current-right counts are identical across runs; query-right differs by one pair in a few cells (see Rework 1).

Recommendation: **needs work.** `statement_corrections_v2` improves the probes (current_right goes from 3/30 to 15/30 on natural pairs and old_proved is 0). On shaped pairs it went from 0/30 to 15/30 on e72e3f3, but only to 1/30 on 00a441c, the code under review (rework 1 re-run, see below): this was a regression: 00a441c dropped the alive/same-slot/same-shape rival filter (rework 2 restores it in 69b4f26; static shaped 18 superseded / 2 ambiguous; re-run on 69b4f26, 2 runs each, identical: e07v2 shaped current 13/30, natural 14/30, FR-A 0; v2both shaped 16/30, FR-A 4; see Rework 2). However, the sanity gate that this report relied on does not pass on the code the chain ran. A re-run of the pilot11 v2both canary on 00a441c retires the designed C03 and SX03 pairs but not X03: seed-C03 → seed-X03 is logged as skipped-series by the series rule in 6e2468e, so the old value stays in LTM. **Keep `value_supersession` off.** It retires 4 real journal notes that no correction targets. Open: X03 under the series rule, and 0 retirements in the held-out real-cue clusters (statically, 4 of the 13 held-out cues are recognised, so the real-cue coverage of E-07 v2 is still unproven on live text). Rework 1 re-run on 00a441c (2 runs each): e07v2 natural current 15/30, shaped current 1/30, 0 designed-pair false resolutions (FR-A 0), old_proved 0; v2both shaped current 9/30, FR-A 4. Rework 2 (69b4f26): the remaining replay shortfall (shaped 13 vs static 18, plus natural C52) comes from runtime-appended notes being counted in the WINDOW=2 target window (ablation, results/rw2_window_ablation.txt). A fix that skips notes with no statements is the open next step; it is not applied here.

Idea from Khellar Crawford's Parser Clerk (built from scratch in wmtm; no Clerk code copied).

## Code (branch hive/t-2026-12-12-wmtm-m04-e07-v2, base 2bfa232)
- 082d376: wmtm/corrections_v2.py (flag statement_corrections_v2), wmtm/supersession.py (flag value_supersession), api.py hook, runtime_config, README flag rows, tests/test_e07v2_supersession.py.
- 6e2468e: supersession treats a key with more than 2 distinct values as a series of readings, never superseded unless the newer statement is an explicit correction. This removed 196 static real-note retirements.
- e72e3f3: series tests and a README row. 84b0c64: replay, chain and analysis scripts, plus the static tables (ids and counts only).
- Full suite on the branch: 1866 passed, 85 skipped, 7 xfailed, 0 failed (base: 1848 passed).

## Method
- replay_v2.py feeds the journal turn by turn and refuses any future-visible context. The arms are off, e07v2 (statement_corrections_v2 only), sup (value_supersession only) and v2both. There are 2 runs per arm and 135 turns per run. The chain ran on code e72e3f3 from 21:04 to 04:52.
- Sanity gate (corrected in rework 1): the pilot11 canary cited earlier ran before the series rule (6e2468e); it logged 145 value-superseded against 4 now, so it did not test the code the chain ran. Re-run on 00a441c (obs rw1, rc=0, 0 REFUSE, 0 Traceback): C03 pass (seed-C03 retires the real note it corrects; new value in LTM), SX03 pass (seed-SA03 value-superseded by seed-SX03), **X03 fail** (seed-C03 → seed-X03 skipped-series; old value stays in LTM; the chain's v2both probes agree, X03 ltm_old=True). All 8 chain runs returned rc=0 with 0 REFUSE and 0 Traceback lines (results/chain_v2.log).
- Metrics as in analyze_seeded.py (rework 8b probes): current_right = the new value is in LTM and the old one is not; query_right = the query block holds the new value and not the old one; old_proved = something derived from the old value.
- False resolutions use both of the earlier definitions. FR-A: any retirement whose (retired, retiring) pair is not a designed pair. FR-B: any retirement of an unseeded (real journal) note.
- Inputs (sha256) are in results/v2_inputs_sha256.txt. The held-out cue split uses seed 20261212: 28 fit cues and 13 held-out cues.

## Results on e72e3f3 (counts out of 30 pairs; run 1 = run 2 in every cell; e07v2/v2both shaped columns superseded by Rework 1)
| arm | nat current | nat query | shaped current | shaped query | old_proved | retirements | FR-A | FR-B | held-out cue retirements |
|---|---|---|---|---|---|---|---|---|---|
| off | 3 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| e07v2 | 15 | 12 | 15 | 5 | 0 | 30 | 1 | 14 | 0 |
| sup | 5 | 7 | 9 | 7 | 0 | 16 | 4 | 6 | 0 |
| v2both | 15 | 12 | 17 | 6 | 0 | 37 | 5 | 18 | 0 |

Pairs right, by id:
- e07v2 natural current: C03 C06 C08 C09 C15 C18 C23 C28 C30 C34 C35 C41 C51 C52 C53. Shaped current: SC06 SC09 SC10 SC18 SC19 SC23 SC26 SC30 SC34 SC35 SC36 SC41 SC43 SC51 SC52. Shaped query: SX06 SX09 SX19 SX41 SX51.
- sup natural current: C03 C28 C34 C51 C53. Shaped current: SC03 SC06 SC09 SC15 SC19 SC26 SC30 SC41 SC51.
- v2both natural current: the e07v2 set minus C35, plus X35. Shaped current: SC03 SC06 SC09 SC10 SC15 SC18 SC19 SC23 SC26 SC30 SC34 SC35 SC36 SC41 SC43 SC51 SC52.
- Natural current_right in no flag arm: C10 C19 C26 C36 C43, and every X pair except X35 (v2both only). C10 is retired by E-07 v2 but its probe still fails current_right.

False resolutions, by id:
- FR-A e07v2: seed-SX26 retired by seed-SC28. SC28 was skipped as ambiguous in the static check, but in the live replay it fired on the window.
- FR-A sup: ep-note-20260910T115323Z by ep-note-20260912T062252Z, ep-note-20260914T044307Z by ep-note-20260914T045656Z, ep-note-20260921T233422Z by ep-note-20260922T022656Z, and ep-note-20261202T063946Z by ep-note-20261202T084724Z. All four are real notes retired by real notes.
- FR-B e07v2: 14. All of them are designed natural C-pairs (C03 C06 C08 C09 C10 C15 C18 C23 C28 C30 C34 C35 C41 C52), where the retired old statement is the real journal note that the seed corrects. These are intended retirements; they count only because FR-B is defined over the retired note.
- FR-B sup: the 4 FR-A notes above plus the designed C03 and C28. FR-B v2both: the 14 from e07v2 plus the 4 sup real notes.
- contradiction actions: 0 in every arm (contradiction_resolution is off).

## Rework 1 re-run on 00a441c (runs 1 and 2; results/rw1_analysis.json)
| arm | nat current | nat query | shaped current | shaped query | old_proved | retirements | FR-A | FR-B |
|---|---|---|---|---|---|---|---|---|
| e07v2 | 15/15 | 12/13 | 1/1 | 1/1 | 0/0 | 15/15 | 0/0 | 14/14 |
| v2both | 15/15 | 12/12 | 9/9 | 7/6 | 0/0 | 28/28 | 4/4 | 18/18 |

Cells are run 1/run 2.

- Determinism: retirements, FR-A, FR-B, old_proved and all current-right counts are identical across the two runs. Only query-right differs: e07v2 natural X26 (12 vs 13), and v2both shaped SX03/SX30/SX51 (7 vs 6). These are recall-stage differences in the query path, not supersession differences.

- The table above replaces the e07v2 and v2both shaped columns of the e72e3f3 table: those numbers do not describe the code under review.
- Natural pairs are unchanged. Shaped e07v2: SC09/SX09 only. Shaped v2both current: SC03 SC06 SC09 SC15 SC19 SC26 SC30 SC41 SC51.
- Cause (CORRECTED in rework 2; the rework-1 diagnosis was wrong): commit 00a441c replaced the rivals comprehension in wmtm/corrections_v2.py and silently dropped the conditions alive / same slot / same value shape, so any keyed statement in the window with a different subject became a rival, whatever its slot or shape and even if already retired. Static check on the seeded journal, shaped group: HEAD b95c868 1 superseded / 19 skipped-ambiguous; filter restored (69b4f26) 18 / 2 (SA52/SC52, SX26/SC28); review-1 code 47de9aa 19 / 1. So 17 of the 19 shaped skips came from the dropped filter, not from the union window. The shaped columns of this table therefore measure a regression and are superseded by Rework 2.
- Reading: the union window (finding 2 of review 1) is kept in 69b4f26 and still blocks the SX26-by-SC28 false resolution; with the documented filter restored it costs only one shaped pair (SA52/SC52).
- The rework-1 'open decision: precision vs shaped recall' was a false dilemma and is withdrawn.

## Rework 2 on 69b4f26 (review 2)
- Finding 1: rival filter restored (alive, same slot, same shape) with the union window kept; 3 synthetic tests (other-slot rival, other-shape rival, dead rival) fail on b95c868 and pass on 69b4f26. Static shaped: 18 superseded, 2 skipped-ambiguous; natural 15 (obs/rw2/static_retire_rw2.json).
- Finding 2: note-derived literals removed from tests/test_e07v2_supersession.py, wmtm/corrections_v2.py and wmtm/supersession.py; every replacement literal counts 0 in the journal copy.
- Static vs replay gap (static 18 shaped superseded, replay pair 1 13): in replay the runtime appends notes (ep-note-<replay date>*, 79 in pair 1, with an empty parsed event_note) between some seed SA/SC pairs. corrections_v2 counts these as journal notes in WINDOW=2, so for SA03/08/15/43/53 (2 to 13 appended notes in between) the target falls out of the window. Ablation on the pair 1 replay journal (experiments/m04e07_v2/ablate_window_rw2.py, results/rw2_window_ablation.txt), changing one thing: as-is 13 superseded + 2 skipped; empty-event_note clusters treated like writeback 18 + 2, the same 5 ids added. The gap comes from the target window depending on journal layout, not from the rival filter. Candidate fix (not applied, so the rw2 runs stay on 69b4f26): skip notes with no statements when counting the window, as writeback is skipped already.
Re-run (e07v2, v2both x2) on 69b4f26 (obs/rw2, all 4 runs rc=0, 0 REFUSE, 0 Traceback; results/rw2_analysis.json). Cells are run 1/run 2.

| arm | nat current | nat query | shaped current | shaped query | old_proved | retirements | FR-A | FR-B | held-out cue retirements |
|---|---|---|---|---|---|---|---|---|---|
| e07v2 | 14/14 | 12/11 | 13/13 | 8/7 | 0/0 | 26/26 | 0/0 | 13/13 | 0/0 |
| v2both | 15/15 | 12/12 | 16/16 | 6/6 | 0/0 | 35/35 | 4/4 | 18/18 | 0/0 |

- Compared with rw1 (00a441c): e07v2 shaped current goes from 1 to 13 (SC06 SC10 SC18 SC19 SC23 SC26 SC30 SC34 SC35 SC36 SC41 SC51 added), with FR-A still 0. v2both shaped current goes from 9 to 16 (SC10 SC18 SC23 SC34 SC35 SC36 SC43 added). old_proved is still 0.
- Natural e07v2 lost one pair: C52 (15 to 14). This has the same cause as the static vs replay gap above. On the pair 1 replay journal, treating empty-event_note clusters as writeback brings natural from 13 to 15 corrections, and C52 is the one added. So the WINDOW=2 layout sensitivity affects natural pairs as well as shaped pairs.
- Query-right differs between runs in e07v2 natural X26 (12 vs 11) and shaped SX30 (8 vs 7). These differences come from the recall stage, as in rw1. All retirements and current-right counts are identical across runs.
- Remaining shaped gap to static 18: SA03/08/15/43/53. The ablation attributes all of it to the appended replay notes in the window. The candidate fix (skip notes with no statements when counting WINDOW) is not applied in this rework.


## Recommendation per flag
- statement_corrections_v2: enable in shadow; keep it off in production defaults until live cues are seen to fire (0 retirements from the 41 real cue clusters so far).
- value_supersession: keep it off. Even with the series rule, it retires real readings that were never corrected. If it is revisited, it should require an explicit correction cue, which would make it a subset of E-07 v2.

## Files
experiments/m04e07_v2/results/: v2_analysis.json, rw1_analysis.json, rw2_pair1_analysis.json, rw2_analysis.json, rw2_window_ablation.txt, v2_<arm>_<run>.probes.json (ids, booleans, counts and flags only; paths removed), chain_v2.log, v2_inputs_sha256.txt. SHA256SUMS covers results/ and the scripts.
