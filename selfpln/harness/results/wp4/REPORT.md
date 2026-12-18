# WP4: one table of WMTM's past replays, and Experiment 3 (its own history)

Task t-2026-12-18-selfpln-wp4-history. Branch hive/t-2026-12-18-selfpln-wp4-history, from main d36f3d4.
Pre-registration: `PREREG.md`, commit aa31a83 (2026-12-18 10:13:59 UTC), before the first library run on any history
(the first ledger line is 10:14:59 UTC). Ids, counts and hashes only.

## 1. What was asked, and the pass lines

At each step of a WMTM feature's development, could the agent have known, before the new version ran, that it still
meets its pass line, and so have skipped the replay? Pass lines from document 6.3: (P1) no version slips through that a
full replay would have rejected; (P2) over histories with margin to spare, at least a third of the replays turn out not
to have been needed; (P3) once twenty declarations are collected, their value comes out with a 90% interval no wider
than 0.3. Rivals: always replay; never replay; replay when the declaration says a case of the line is touched. All as
written in PREREG.md before the run.

## 2. Versions

| item | value |
|---|---|
| WMTM | main d36f3d4 (the table's sources span commits of 2026-11-10 to 2026-12-14, named per line) |
| library | `selfpln/library/lib_selfpln.metta` v1.1, unchanged (`git diff d36f3d4 -- selfpln/library` is empty) |
| PeTTa / PLN | 76ae601fadde375ee1198451c7502047e2634ef8 / ab458c96c8c5500175545cca4960216bf4bbe43c (origin trueagi-io/PLN) |
| SWI-Prolog, Python | 9.3.36; 3.13.7 with numpy 2.5.5, scipy 1.18.1 (the WP0 environment) |
| harness | main's harness plus `experiments/wp4/`; depth 100; no random draws |
| machine, time | Intel i7-1165G7, Pop!_OS 22.04, shared; each Experiment 3 run 10 to 11 s wall clock |

## 3. Counts

- Table: 47 histories, 226 versions, 28 187 lines (README.md). 83 versions carry a declaration made before their result,
  56 distinct.
- Experiment 3: 41 histories with per-case outcomes for two or more versions, 130 steps, 274 pass-line questions (two
  of the 276 counted in PREREG drop out: in r08-same-turn the group idsetA has no case that every version shares),
  1 390 forecasts per round (274 pass-line, 1 116 rate forecasts for library and the two rivals). No parse or LLM
  calls; no live agent; no verdicts.
- Left out, with reasons in PREREG.md and `curation.json`: 2 totals-only histories (p01-classlinks,
  m07-forgotten-derivs), 4 by structure (harness-only versions, a duplicate history, two histories whose cases are tests
  written with the change), duplicate and replicate versions (rule 7), and 8 rebased versions that kept no outcome.

## 4. Results

Two readings of "on record", both on the same table. **Primary (strict, round 2):** the results of the version a step
was made from count only if they were committed strictly before the step's code commit; this holds at 29 of the 130
steps. **Beside it (as pre-registered, round 1):** they count if they came from an earlier or the same replay (all 130
steps). Section 6 says why the strict reading is primary.

Replay decisions (identical in both readings):

| policy | steps | below the line | slips | no replay | histories with margin: no replay and not needed / steps (not needed) |
|---|---|---|---|---|---|
| always replay | 130 | 28 | 0 | 0 | 0 of 37 (28) |
| never replay | 130 | 28 | 28 | 130 | 28 of 37 (28) |
| replay when the declaration says a case of the line is touched | 130 | 28 | 1 | 21 | 2 of 37 (28) |
| **library** (Contract rule, declarations as reports) | 130 | 28 | **0** | **1** | **1 of 37** (28) |

- **P1: PASS.** No slips in 130 steps. The declaration rival has one slip: pq-stable-order, version
  D_stable_order_images, declared no change, below the line on group s1_1 (20 of 21, where the line is 21 of 21).
- **P2: FAIL.** Six histories have margin (e07-history, e07-both-flags-history, e07-canary11, g01-markercand27,
  recall-probe-s20261111, recall-probe-s20261113). Their 37 steps include 28 replays that were not needed. The library
  skipped 1: e07-both-flags-history v3both (declared no change; natural 15 of 30 and shaped 18 of 30 both before and
  after; the line is the off arm's 3 of 30 and 0 of 30).
- **P3: PASS.** 45 distinct declarations (twenty or more), 32 right. The library's belief is
  (Implication (Reports declared) declared) (stv 0.711 0.978): credence 0.71, 90% interval [0.59, 0.81], width 0.22.
  Counted by history (A.8, histories as the unit, 23 groups) the between-history variance is estimated at 0, so the
  belief is the same: 32.0 of 45.0, [0.59, 0.81]. By code: no_change 20 of 21 right, touches_some 3 of 3, restores 3 of
  4, touches_named 2 of 5, improves 4 of 12.

Rate of the new version on each group (90% intervals, scored on the replay; "said" = forecasts not "cannot say"):

| method | strict: said of 274 | holds | width | as pre-registered: said of 274 | holds | width |
|---|---|---|---|---|---|---|
| library, every case counted | 13 | 1.00 | 0.44 | 41 | 1.00 | 0.50 |
| one record (the old count) | 70 | 0.89 | 0.18 | 274 | 0.85 | 0.23 |
| new record (nothing known) | 274 | 0.89 | 0.99 | 274 | 0.89 | 0.99 |
| library, by conversation (98 forecasts from 2+ conversations) | 1 | 1.00 | 0.25 | 8 | 1.00 | 0.61 |
| one record, by conversation | 3 | 1.00 | 0.15 | 98 | 0.85 | 0.24 |

The library answers only where a declaration links the two versions. Where it answers, its intervals hold every time.
They are about twice as wide as the one-record rival's. The worst group for one record is writeback-once, where 0 of 1
held. Where cases come from conversations, the library rarely gets as far as an answer, so counting by conversation
moves little here.

## 5. Whether it passed

Experiment 3 fails on P2. The library let no bad version through, but it asked for a replay at 36 of the 37 steps
where it could have saved one, and 28 of those replays were not needed.

What qualifies this:

1. The library can only skip when the margin plus the link exceeds 1 (`still-knows`, `Left`). With declarations as
   the link, the link's strength is the share of right declarations, about 0.7, so a step needs a margin above about
   0.3. Few lines had that much. Two kinds of line could never be cleared:
   - Every flag-off "identical to main" line (rate 1) has margin 0, although no-change declarations were right 20 of
     21 times.
   - The steps with large margins mostly declared that they touch the line's cases. Under the rule, "improves" gives
     no link.
2. The link uses the strength of the record, not its lower end. A short record can open the gate on its own. In round
   1, recall-probe-s20261111 F50 had 2 of 2 declarations on record, which gives a link of 1.0, and three of its five
   groups were "known" with any margin at all. The step was replayed anyway because the other two groups were
   declared touched. This was noted in PREREG section 9 and is a property of the library.
3. Declarations are 0.71 right overall, but the kinds differ a great deal: no_change 20 of 21, improves 4 of 12. The
   library pools all kinds into one record (as pre-registered), which undervalues no-change declarations. These are
   the ones the Contract rule uses.
4. The six histories with margin are few, and all are from E-07, G-01 and recall.

## 6. What did not work, and changes after the pre-registration

1. **First run crashed before any library call.** A group with no case shared by every version (r08 idsetA) divided
   by zero. Groups without shared cases are now dropped. No ledger had been written.
2. **Round 1** (pre-registered reading of "on record"). Checking U1 afterwards showed the problem. At 6 steps, the
   parent's results were committed later than, and in a different commit from, the step's code (for example
   e07-history: the off arm on e72e3f3 was measured after e07-v1 was built). At 49 more steps, the parent came from
   the same replay as the step. The order makes a forecast that uses results not yet on record useless, so round 2
   uses the strict reading.
   - The strict reading only removes information, so it cannot help the library.
   - The decisions are the same in both rounds.
   - In the strict reading, at 2 steps the parent was on record but the step-0 rate that sets the default line was
     not (e07-history e07-v2, pqc-kbcache-answers kbcache_gcfix). The library asked for a replay at both, so this
     changes no decision.
3. **Curation error found after round 1.** The pass line of g01-open23 (8 of 23, from the g01c stop rule) had been
   applied from step 0. By PREREG section 6 it binds only the g01c versions (from step 9). This is corrected in
   `curation.json` and both rounds were run again.
   - Effect: 8 fewer steps below the line (36 to 28), and 8 fewer slips for "never replay".
   - The library, the declaration rival and P1 to P3 are unchanged.
   - The ledgers from before the correction are kept, unchanged, in `superseded/` (round 1 and round 2). All numbers
     here come from the final runs: `e3_replays.txt` with `e3_ledger.jsonl`, and `e3_replays_strict.txt` with
     `e3_ledger_strict.jsonl`.
4. **Not rerun:** P-01 and M-07 stay totals only (README, Reruns).
5. **Order not found locally.** For several histories, the pass line comes from the order as restated in the task's
   report; the source is named in `histories.json`.

## 7. How to run it again

    cd selfpln/harness
    python3 experiments/wp4/build_table.py <wmtm checkout> <rerun dir> results/wp4        # README: reruns
    export PATH=<swipl-9.3.36>/bin:$PATH LANG=C.UTF-8                                    # and unset every WMTM_*
    python3 experiments/wp4/e3_replays.py results/wp4 <PeTTa> ../library/lib_selfpln.metta <new ledger> strict > e3_replays_strict.txt
    python3 experiments/wp4/e3_replays.py results/wp4 <PeTTa> ../library/lib_selfpln.metta <new ledger> > e3_replays.txt

The outputs agree line for line with the committed ones (checked: both final runs repeated into scratch ledgers give
identical text files; ledgers differ only in their time stamps and hence their hash chain). Hashes are in `results/wp4/SHA256SUMS`.
Tests run on the final tree: `library/run_tests.py` 112 passed, 0 failed; `harness/tests/test_harness.py` six lines
"passed" (ledger, functions, questions, copies, skills, probes).

## 8. What I would do next, and whether 6.3 is right

- **Score declarations by kind.** Give the Report rule a record per declaration code, or per code and feature, since
  no_change and improves differ this much. Re-test on new histories, not on these.
- **Let the Contract rule use the lower end of a link.** It now uses the link's strength, so a 2-of-2 record opens the
  gate. The lower end of the link's interval would be the cautious choice, and it would also stop small records from
  doing that.
- **Settle what an identity line is worth.** For "identical to main" lines, a no-change declaration can never clear
  margin 0. Either such lines are always replayed, which is cheap since the replays are short, or 6.3's "a third not
  needed" should be counted only over lines with real margin. As written, P2 counts the hard cases together with the
  easy ones.
- **Put commit and result dates in every report.** Only 29 of 130 steps had their parent's results on record before the
  step's code. The repository's habit of running both arms in one replay makes "what was known before" thin.
  Recording both dates in each report would make the next WP4 cleaner.
