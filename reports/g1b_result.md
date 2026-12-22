# G1b sensor redesign: result 

## Summary
The order asked for one redesign of the four G1 sensors that saturated (novelty, relatedness, uptake, closure). The constants were to be calibrated on the D2g runs only, and the result judged on the R runs only, with the map and pass marks unchanged. The calibration landed every sensor near the middle of its range on D2g (resting mean deficit .43-.50, all inside (0.2, 0.8)), so the sensors no longer saturate. But on R the redesign FAILS all three rows. Row 1: only novelty moves with move kind (eta2 .165); 1 of 5 needs reaches .10, and 3 are needed. Row 2: only DevelopNeglected lowers its need by at least 2 SE; FarRecall moves novelty the wrong way. Row 3: 1.5 of the needed 20 items are still resident. This row does not depend on the sensors, so it is the same as G1 (pending T2).

The pre-registered stop applies, and I tried no second redesign. Still open: the branch could not be pushed from vm3 (no credentials), so the commits are local only. One R_s0 replay diverged for unknown reasons (see Self-check); a clean rerun matched G1 exactly, and that rerun is the one scored.

## Correction note (2026-12-22, information only)
The replay driver stored one text per item id and run, but note ids are write times that agents can share, so some reads used another agent's text (R_s0 16.8% of item reads, R_s1 2.4%, D2g_s0 18.7%, D2g_s1 2.7%). Rescored with each agent's own text, every row and every kind has the same pass or fail as recorded. The FAIL stands, and all numbers in this report are the original ones. The corrected numbers are in reports/g1c_result.md.

## What changed
- Branch hive/t-2026-12-22-omega-collapse-g1b-sensor-redesign, based on wmtm main 730549e (G1 merged plus T3). The accept message named eb34fb6, which was the clone HEAD at that time.
- tools/g1b_sensors.py: uptake is event-based; novelty, relatedness and closure are rates over the agent's own last K cycles, with a Jaccard link at or above THETA. Coverage is unchanged.
- Pre-registered grid: K in {1,2,3,5,8,13}, THETA in {.02,.03,.05,.1,.15,.2,.3}. Rule: pick the cell whose D2g resting mean is closest to .5; the result must fall in (0.2, 0.8).
- Commit order: sensors, grid and rule in 5ba16e1 (no replay had used them yet). CONST commit a78ffb2, made before any R replay (R replays started 07:22).

## Calibration (D2g_s0 + D2g_s1)
Final, from D2g_s0+D2g_s1 (2400 reads), committed a78ffb2 before any R replay (tools/g1b_calibration.json):
| sensor | K | THETA | mean deficit |
|---|---|---|---|
| novelty | 13 | .10 | .429 |
| relatedness | 5 | .02 | .501 |
| uptake | 13 | .02 | .492 |
| closure | 13 | .30 | .468 |
All in (0.2,0.8). FLAG: 3 of 4 K at grid max (13); THETA at grid min (.02) twice, max (.30) once. Grid unchanged as pre-registered.
- Preview on s0 only (tool check, disclosed 05:58): novelty K8/.10 .509; relatedness K3/.05 .512; uptake K13/.03 .476; closure K8/.20 .467.
- Flag: uptake's K was at the grid edge (13) in the preview. The grid was not changed.
- 3 empty-snapshot rows: each agent's cycle-0 'before' row. They are included as-is.

## Result on R (R_s0, R_s1)
Scored 09:11 with committed CONST (a78ffb2) and unchanged tools/g1_analyze.py; R_s0 = run 3 (sha256 3a5437dc), R_s1 (struct PASS). Full numbers: g1b_results.json.
Row 1 (eta2 of need change by kind, pooled R, 1198 deltas; pass >= .10 on >= 3/5 needs): novelty .165, relatedness .005, uptake .002, closure .008, coverage .055 -> 1/5. FAIL (G1: max .055).
Row 2 (primary need mean change <= -2SE per kind, R pooled):
| kind | need | n | mean | SE | pass |
|---|---|---|---|---|---|
| DevelopNeglected | novelty | 210 | -.082 | .018 | yes |
| ConnectClusters | relatedness | 204 | -.002 | .020 | no |
| Predict | uptake | 208 | -.001 | .010 | no |
| Objection | closure | 215 | +.023 | .015 | no |
| ReviveStale | closure | 132 | +.008 | .023 | no |
| FarRecall | novelty | 229 | +.264 | .025 | no (wrong sign) |
FAIL (1/6; G1: 0/6). Secondary (all 4 runs) same picture: only DevelopNeglected passes.
Row 3 (last-20-round items resident at round 200 >= 20): R-only mean 1.5 (G1: 1.5). FAIL. Row 3 does not depend on the sensors (WM residency), so it equals G1 by construction. Pending T2 (no reviewed T2 flag known to me).
Overall: FAIL -> pre-registered stop applies; no further redesign attempted.

## Self-check / incidents
- The grid was widened after a trial on canary D2g data, before calibration (disclosed 04:54).
- 04:55:31 false clash. My own shell command matched the watchdog pattern. Fixed in g1b_full2.sh: a clash must persist over 2 checks, and matches are logged.
- 05:05 genuine clash with OmegaRunner's T2 replay. Our run was killed and waited for OR.
- 05:36 progress note gave a wrong count (624/691) and was corrected at 05:39.
- 06:00:22 genuine clash: OmegaRunner's T2 replay started. D2g_s1 was killed at about 1145/1200 rows and restarted from scratch after OR finished.
- D2g_s1 rerun 06:31-06:37 (~5 min vs ~17 for the killed run): explained by smaller WM (mean 37 vs 57 items; user CPU 738s vs 1900s) and the killed run sharing CPU with OR. Structural PASS: 1200 rows, n_items/n_parsed/turn identical to G1; only ids_sha differs (ep-note ids carry replay timestamp; same in s0 1195/1200).
- Push of branch failed 07:18 and again 09:20 (https, no credentials on vm3); commits 5ba16e1, a78ffb2 and the results commit exist locally only on vm3 (/home/omegarunner2/work/wmtm). Did not look for tokens.
- Canary: D2g_s0 cycles 1-5 gave 30/30 rows identical to G1. Structural: s0 has 1200/1200 keys matching G1, 0 missing item refs, 0 bad lines.
- R replays 07:22-07:55, exit 0, OR not running. struct_check: R_s1 PASS. R_s0 (run 1) FAIL for agent KXBZM only, starting at cycle 33 (n_items/n_last20 equal, coverage .9398 vs G1 .9354, admitted items differ).
- Investigation: run 1 kept as snap_R_s0_run1.jsonl (sha256 af6b5f18...). In run 1, KXBZM item STI values were about 1.10x those in G1 and run 3. The factor was not uniform, so a near-tie in WM admission flipped at c33. The sensors only read snapshots and do not drive the replay, so this is not caused by the sensors. Suspected cause: the time.time() recency boost in wmtm recall_bridge (x1.3 <24h, x1.1 <168h). Not proven: run 3 at 08:40 matches G1 at 00:47. Cause left open.
- R_s0 rerun (run 3) 08:40:30, OR idle: matches G1 full_R_s0 for KXBZM row for row (cmp3.py, 0 diffs). struct_check on run 3: PASS (1200/1200, 0 bad, ids_sha only). Scoring uses run 3 as R_s0.
- Row 3 note: g1_analyze.py (unchanged from G1) pools row 3 over all four runs (json mean_last20_at200 = 2.42). R-only mean = 1.5/20 needed (R_s0 1,2,3; R_s1 1,1,1). FAIL either way. The 3rd tuple value is WM size n_items (R_s1 = 25), not a denominator.

## Self-check
- A1 done: 5ba16e1 (04:53:49, sensors, grid, rule) and a78ffb2 (07:17:08, CONST) come before the first R replay at 07:22 (`git log --format='%h %ci'`).
- A2 done: D2g-only calibration (g1b_calibrate.py:41 asserts D2g); deficits .429/.501/.492/.468, all in (0.2,0.8); tools/g1b_calibration.json.
- A3 done: tools/g1b_results.json gives row1 eta2 (nov .165, others <=.055) FAIL; row2 per kind n/mean/SE, 1 of 6 PASS, so FAIL.
- A4 done: "pending T2". I know of no reviewed T2 flag. Row 3 is WM residency and does not depend on the sensors: R mean 1.5 of 20, FAIL.
- A5 done: overall FAIL (`overall: false`). The pre-registered stop applies.
- A6 done: tests/test_g1b_sensors.py (6 tests); per-run ids, counts and sha256 in tools/g1b_runs.json (250e009); spend $0, no paid call.
- U1 not triggered: CONST was committed before the R replays and not changed afterwards; `git diff 730549e..HEAD -- tools/g1_analyze.py tools/g1_sensors.py` is empty, so the map and pass marks are unchanged.
- U2 not triggered: one redesign. The grid was widened once, before calibration, on canary D2g data (disclosed). The FAIL is stated plainly.
Standing checks:
- Committed: yes; git status clean. Pushed: NO, https push has no credentials on vm3 (07:18, 09:20). The commits are local only.
- Checksums: yes. The sha256 values in g1b_runs.json come from the final files; snap_R_s0 = snap3 (3a5437dc).
- Credit: n/a. All code is mine (G1 tools) or wmtm's own.
- No note or chat text in the repo: yes (code, json, this report).
- Full test suite: yes, 1909 passed, 98 skipped, 7 xfailed.
- Numbers from final runs only: yes. R_s0 is run 3; run 1 is kept off-repo (sha af6b5f18).
- Stop-line "no new runs": no omega-collapse harness runs. Only offline WMTM replays of existing transcripts, as the order's method requires.
