# Declarations scored by kind: results

Task t-2026-12-29-selfpln-declarations-by-kind. Rule and forecast: RULE.md (commit 669d038), committed before the code
(cb0cf8e, 4e8b7c6). All numbers are from one run of the code at 4e8b7c6.

## Summary

The question was whether the library stops asking for replays that aren't needed, without letting bad versions
through, if it learns how reliable each kind of declaration is. On WMTM's past replays it makes no difference: 1 of 37
replays saved and no slips, with the option on or off. These histories suggested the change, so this is a description,
not a test. What blocks the savings there is mostly that versions sit exactly on their pass line, or that nothing was
declared; no rate for declarations can change that.

No new WMTM history with case-by-case results has been committed since, so there is no independent test. On made-up
histories the option saves many more replays when kinds really differ and there is some margin, but it lets more bad
versions through, most of all when a reliable kind turns bad. **Recommendation: leave it off by default.** What would
change this is at least 29 suitable steps from at least 6 new histories.

## 1. The option

`Truth_Declared` in lib_selfpln.metta (version 1.2) gives the truth of a declaration from the record of earlier ones.
Off (the default), it counts all declarations together, as v1.1 users did by hand. On, a kind has its own rate, counted
by history (A.8), and borrows from the other kinds as far as kinds are alike. The rule has no constant to choose.

With the option off: the 112 tests of v1.1 pass, and the WP4 tables are byte-identical to the stored ones (strict and
plain); the ledgers are equal in every field but the time and the hash chain built on it.

## 2. WP4 rerun, on and off (descriptive only: these histories suggested the change)

| 130 steps, 41 histories | off | on | always replay | trust the declaration |
|---|---|---|---|---|
| replays rightly saved, of 37 steps with margin (28 not needed) | 1 | 1 | 0 | 2 |
| replays skipped, all steps | 1 | 1 | 0 | 21 |
| slips | 0 | 0 | 0 | 1 |

The plain reading gives the same table (descriptive too). Of 1390 forecasts, 17 change (strict; 49 in the plain reading), and no decision
"known" or "replay" changes. WP4's second pass line (a third of the replays saved) still fails.

Why: the Contract rule needs margin + rate > 1 on every group. Only 11 of the 130 steps have a usable margin on every group:
3 have no declaration, 7 have one that doesn't call every group untouched, and 1 is saved either way. Of the 21
no-change steps, 20 have a group without a usable margin.

(Correction after review 1: RULE.md says 11 steps have a margin "above 0". Counted exactly it is 26. The other 15 have a
margin under 0.000001, from pass lines stored as rounded rates, and no rate on record can use that. In the strict
reading, 8 of the 26 have the parent's results on record. RULE.md is left as committed.)

Forecast against result (descriptive, same histories): savings, slips, pq-stable-order and the pass line came out as forecast. I also gave 0.6 to a
few single groups changing between "known" and "replay"; none did.

## 3. The pq-stable-order case

Version D was declared "no change" and scored 20 of 21 on one group where the line is 21 of 21. On record then: 21
declarations, 16 right; no-change 11 of 11.

| | rate given to the declaration | margin needed | margin there | decision |
|---|---|---|---|---|
| off | 0.762 | more than 0.238 | 0 | replay |
| on | 0.849 | more than 0.151 | 0 | replay |

So the new rule would not have let it slip. But it was the missing margin that caught it, not the rate: the option
trusts this declaration more, and it was wrong. With a line at least 0.16 lower, the option would have skipped the
replay; the version's loss (0.048) would then have been within the margin.

This holds for the plain reading. In the strict reading the parent's results were not on record at that step, so the
library asks for the replay for that reason too.

## 4. New histories: none, so no test

I searched main and all branches on the remote for files added after the WP4 table (2026-12-18 10:14Z). Histories of
WMTM versions with case-by-case outcomes: **0**. What there is:

- working-memory turnover, designs D0 to D14 (12-21 to 12-23): totals per run only. The transcripts and per-case
  outcomes aren't in the repository;
- agenda replays (12-21): event logs of flag on and off, with no pass line;
- the g1 files in tools/: totals and counts;
- selfpln/watch/evidence (12-20): forecasts and settles for the switches e07-v3, s1 and stepB1. Not a case-by-case
  history of versions, and those switches are already in WP4's table;
- WP3, WP6, WP7: synthetic conversations under different settings, not a history of versions;
- WP5: seasons of 40 changes, so chains of versions, but on synthetic conversations and with planted declarations, all
  of one kind. With one kind on record the option gives the same count as v1.1, so WP5 can't tell on from off.

Needed (RULE.md section 3): 29 steps with a declaration that calls every group untouched and a margin on every group,
from at least 6 histories. WP4's 130 steps held one such step with a usable margin, so ordinary histories will give them slowly. Pass lines
with some margin, and a declaration written with every change, would help more than waiting.

## 5. Made-up histories with known reliabilities

2000 repeats per cell, seed 20261229. **slip**: % of steps where the replay was skipped and the version was below the
line. **saved**: % of the replays not needed that were skipped. Margin 0.2, one declaration per history, all record
sizes together; the last column is on less off, with two standard errors. All margins and sizes: synthetic.txt.

| setting | asked kind | on: slip / saved | off: slip / saved | trust: slip | slips, on less off |
|---|---|---|---|---|---|
| kinds differ | no-change (right 0.95) | 2.1 / 54.2 | 0.5 / 14.2 | 3.9 | +1.6 ± 0.2 |
| | touches-some (0.75) | 3.9 / 22.0 | 0.7 / 3.2 | 19.4 | +3.2 ± 0.3 |
| | improves (0.35) | 10.1 / 18.7 | 15.6 / 30.5 | 51.9 | -5.5 ± 0.4 |
| histories differ too | no-change | 3.6 / 48.5 | 0.6 / 9.6 | 7.3 | +3.0 ± 0.3 |
| all kinds the same (0.7) | no-change | 3.1 / 13.5 | 2.5 / 10.4 | 24.4 | +0.7 ± 0.2 |
| sparse, worse than the others | no-change (0.35) | 23.7 / 46.1 | 38.8 / 76.9 | 51.8 | -15.1 ± 1.0 |
| sparse, better | no-change (0.95) | 1.0 / 24.7 | 1.0 / 24.7 | 3.9 | 0.0 ± 0.0 |

By the number of earlier declarations of the asked kind (margin 0.2; slip / saved):

| earlier | kinds differ: on | off | kinds the same: on | off | sparse and worse: on | off |
|---|---|---|---|---|---|---|
| 0 | 0.0 / 0.5 | 0.0 / 0.2 | 2.9 / 12.3 | 2.5 / 11.3 | 41.5 / 80.3 | 39.7 / 79.0 |
| 1 | 0.1 / 0.8 | 0.1 / 0.8 | 4.0 / 17.3 | 5.2 / 20.7 | 15.6 / 30.5 | 43.4 / 79.8 |
| 2 | 0.6 / 20.8 | 0.1 / 1.1 | 3.4 / 16.1 | 4.0 / 16.3 | 14.2 / 28.5 | 33.4 / 72.2 |
| 5 | 3.4 / 76.6 | 0.1 / 0.8 | 5.7 / 23.1 | 2.5 / 8.7 | | |
| 10 | 2.7 / 84.5 | 0.1 / 2.7 | 2.1 / 12.2 | 1.1 / 7.8 | | |
| 20 | 4.0 / 96.7 | 0.4 / 14.2 | 2.7 / 9.9 | 1.4 / 5.9 | | |
| 50 | 3.8 / 99.9 | 2.9 / 79.8 | 1.1 / 3.9 | 0.5 / 2.6 | | |

- **Sparse kinds.** The fallback doesn't protect a kind with no record: if the others are reliable and the new kind
  isn't, 4 in 10 steps slip, on or off. A lower confidence doesn't help, because the Contract rule looks at the
  strength only. One declaration on record already cuts the slips to about a third of those with the option off.
- **A kind that turns bad** (right 0.98 for 20 declarations, then 0.5; margin 0.2):

| declaration | on: slip / saved | off: slip / saved |
|---|---|---|
| 1-10 | 0.9 / 63.3 | 0.0 / 2.3 |
| 11-20 | 1.6 / 98.7 | 0.2 / 13.4 |
| 21-30 (now bad) | 33.5 / 84.1 | 5.5 / 12.9 |
| 31-40 | 10.8 / 26.7 | 0.9 / 2.1 |
| 41-50 | 1.9 / 4.5 | 0.1 / 0.2 |

  With one declaration per history the option first asks for a replay after 10 bad-phase declarations (median; 19 at
  the 90th percentile), with five per history after 2 (12).

## 6. Recommendation: off by default

RULE.md section 5 set two conditions for "on" in advance. (a) Enough new histories with more savings and no more
slips: there are none. (b) No added slips beyond chance in *same*, *sparse* and *turns bad*: it adds some in *same*
(+0.7 ± 0.2) and many in *turns bad* (+28.0 ± 0.6 in the first ten). Neither is met. The option stays available for
someone who collects a record by kind and can bear those slips.

The slips in section 5 come largely from the Contract rule using the strength of a link and not its lower end: a short or
borrowed record counts as much as a long one. So that other WP4 idea matters here. It isn't approved, and I haven't
built or tested it.

## 7. Limits

- SWI-Prolog 10.0.0 here, 9.3.36 in WP4. The v1.1 library gives the stored WP4 results on it exactly.
- The synthetic runs use a Python copy of the rule and of the decision margin + rate > 1. Against the library: 150
  random records, no decision differs, rates equal to 1e-16. How much a wrong declaration loses (evenly 0 to 1) is my
  assumption; smaller losses mean fewer slips for both.
- "Right" for improves and restores means more cases right than before, as in WP4. It says little about the groups the
  declaration calls untouched.
- The order asked for one light job at a time on vm3. Several times two of mine ran side by side for short periods
  (tests beside replays or synthetic runs, and once tests beside the check script of my other task).
- SWI-Prolog was not compiled on vm3: it is the prebuilt conda-forge package swi-prolog 10.0.0, unpacked into my scratch
  folder with micromamba in a few seconds. PeTTa is a git clone.
- The first runs overlapped an edit of the library file by a second thread of mine. They were thrown away; everything
  here was run from a clean export of the commit.

## 8. Reproduce

From selfpln/harness, with PeTTa 76ae601 at $PETTA:

    python3 ../library/run_tests.py $PETTA                                        # 124 passed, 0 failed
    python3 experiments/wp4/e3_replays.py results/wp4 $PETTA ../library/lib_selfpln.metta L.jsonl strict off
    python3 experiments/wp4/e3_replays.py results/wp4 $PETTA ../library/lib_selfpln.metta L2.jsonl strict by-kind
    python3 experiments/wp4_kinds/synthetic.py check $PETTA ../library/lib_selfpln.metta
    python3 experiments/wp4_kinds/synthetic.py run

`-` instead of `strict` gives the plain reading. Use a new ledger file each time. Data and scoring are WP4's
(results/wp4), the way of counting is that of e2_time.py (A.8).
