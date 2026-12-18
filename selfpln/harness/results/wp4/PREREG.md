# WP4, Experiment 3 on WMTM's own history: pre-registration

Task t-2026-12-18-selfpln-wp4-history. Written on 18 December 2026 and committed before the library was run on any
history (document A.2 rule 5). Before this commit the library was run once, on a made-up four-line knowledge base with
no data from any history, to check that the question form below gets an answer (scratch file, not kept). The table
(`replays.csv`), the inventory and the curation in this folder were built before this was written; they hold outcomes,
and their totals were seen while they were built. Nothing below was chosen after a library answer.

## 1. What is asked

At each step of a WMTM feature's development, what could the agent have known about the next version before it was
run, and should it have asked for a replay? (Document 6.3.) For every step of every history with per-case outcomes the
library is given only what was on record then (section 4), says whether the pass line is still known to be met (if so,
no replay is asked for) and forecasts the new version's rate on each case group. Then the full replay is revealed.

## 2. Histories

`histories.json` lists 47 histories with 226 versions (`build_table.py`). Taken through: the 41 histories that have
per-case outcomes for at least two versions after the curation of section 3; 130 steps, 276 pass-line questions (one
per step and case group), 45 distinct declarations with a checkable code.

| family | histories taken through |
|---|---|
| E-07 / M-04 | e07-history, e07-both-flags-history, e07v2-arms (off, sup), m04e07v1-seeded-arms, e07-canary11, e07-backport-equiv-off, m04e07v1-real9-arms, m04e07v1-real30-arms, m04-direct-real22 |
| recall | gap12-tests-1110, floor-replay-1110, recall-probe-s20261111, recall-probe-s20261113 |
| R-02, P-05, R-10, R-08 | r02-reader, r02-countrule, p05-reader, p05-countrule, r10-reader-admitted, r08-same-turn |
| memory | m02-flagoff-identity, m03-flagoff-identity-9ae53b4, m03-rebase-flagoff-identity-7c53db1, m03-write-once, m05-flagoff-identity, m05-flagoff-synthetic-200 (rerun), m06-weight0-identity, m06-spotcheck, m09-flagoff-recall-identity (rerun), m12-flagoff-identity, m12-spotcheck |
| G-01 | g01-open23, g01-markercand27, g01-slots408 |
| S1/S2, prequery, guards | s1-bundle-reader75, s12-s2all, pqc-kbcache-answers, pq-note-image, pq-stable-order, writeback-once, snapshot-note-guard, improvise-filter-p02 |

Not taken through: p01-classlinks and m07-forgotten-derivs (totals only, see README), e07v1-seeded-harness-reruns
(versions of the harness, not of the agent), e07v3-arms (every version already enters under another history),
m02-fresh-instance-tests and m07-new-tests (the cases are tests written in the same commit as the version).

## 3. Curation (`curation.json`)

Structural choices only, made from the inventory's descriptions: duplicates of one replay under two histories are
dropped (A.2 rule 7); of replicate runs of one version, the first is kept; each version is compared with the version
it was made from (`parent`; for sets of settings, the step-0 setting); groups of cases that did not exist at step 0
are dropped (gap12: tests written with the change). Six declaration codes were changed where the inventory's code did
not say something checkable about these cases; each has its reason in the file.

## 4. What is on record at a step, and what the library is given

A step is a version w made from a version v. Steps are taken in the order of w's code commit time.

- The case-by-case outcomes of v on the cases all versions of the history share. (v was replayed before or together
  with w; w's outcomes are never used before its forecasts are in the ledger.)
- w's declaration (section 5).
- The record of declarations: every distinct declaration whose step's result was committed strictly before w's code
  commit time, with whether it was right. Two histories with the same declaration (same source, commit, flags, code)
  count it once; it is right only if it is right in all of them.
- The pass line (section 6).

For each case group g of the step, two questions, each in an Atomspace of its own, depth 100:

(a) `(Implication (Being w) (Knows K))` from

    (Contract K theta)
    (Sentence ((Implication (Being v) (Passes K)) (stv s_v 1.0)) (replay-j))      ; s_v = k/n of v on all the line's cases
    and, if the declaration says g is untouched and the record is not empty:
    (Sentence ((Implication (Reports (As v (Passes K))) (As v (Passes K))) (Counted r n)) (declarations-j))
    (Sentence ((Implication (Being w) (Reports (As v (Passes K)))) (stv 1.0 1.0)) (said-j))

An answer means "known to be met: no replay"; no answer means "replay". The library's rules decide (verified,
one-case under (Being w), still-knows); nothing is added to it.

(b) `(Implication (Being w) passG)` from `(Counted k n)` of v on g (and the same two report sentences when they apply),
once with every case counted and once counted by conversation (A.8, `e2_time.by_conversation`, unchanged) where the
cases come from two or more conversations. Rivals for (b), on the same evidence: one record (v's count, ignoring the
change) and a new record (no knowledge, (stv 0.5 0)). All forecasts are written to `e3_ledger.jsonl` (format B of
the document) before any outcome of the run is computed; then each is settled with the replay.

## 5. Declarations

A declaration is what was said before the result about the version's effect on these cases, coded in the inventory
(source path or commit given, never quoted): none, no_change, touches_named (exactly these cases change),
touches_some, improves, restores, regress_ok. Over the declaration's groups (all groups if it names none):

| code | says a group g is untouched when | is right when |
|---|---|---|
| no_change | g is in its scope (or it has none) | no case changed |
| touches_named | no named case is in g | the set of changed cases equals the named cases that are in the history |
| touches_some | g is outside its scope (scope given) | some, but fewer than half, of the cases changed |
| improves, restores | g is outside its scope (scope given) | more cases right after than before |
| regress_ok | g is outside its scope | not more right after than before |
| none | never (nothing said) | not a declaration; not counted |

What declarations are worth is `(Implication (Reports declared) declared)` from (Counted right total) over the
distinct declarations, asked of the library and read as its 90% interval. Primary: counted by history (A.8 with the
history as the unit, since declarations within one history hang together); beside it: every declaration counted.

## 6. Pass lines of the histories

Where a pass line was written before the run (order or report; `contract` in histories.json, with its source), it is
used from the step it was written for (e07-history: the deployed version, step 6, because the line was first written
after v3's result). A line over all cases is applied as the same rate to each group. Everywhere else the line is: no
worse than step 0 on each group (the rate of the history's first version). A version is rejected by a full replay if it
is below the line on any group.

## 7. Rivals for the replay decision (6.3)

1. Always replay. 2. Never replay. 3. Replay when the declaration says that a case of the line is touched: no replay
only if the declaration says every group is untouched (section 5); no declaration means replay.

## 8. Pass lines of the experiment (6.3) and what counts against the library

- P1. No version slips through: no step where the library asks for no replay and the full replay rejects the version.
  One slip fails P1.
- P2. Over histories with margin to spare (some step whose parent was strictly above the line), the library asks for
  no replay, rightly, on at least a third of their steps.
- P3. Once twenty declarations are collected, the 90% interval of what declarations are worth is no wider than 0.3.
  Counted by history is the primary reading; if fewer than twenty, this is said and P3 is not judged.
- Also against the library: a rival that has no more slips than the library but saves more replays (reported as
  such); rate forecasts whose 90% intervals hold on less than 80% of steps (reported beside the rivals; not a 6.3
  pass line).

## 9. Fixed in advance

Library `lib_selfpln.metta` v1.1 as on main (sha256 in SHA256SUMS of selfpln/, unchanged by this task); PeTTa
76ae601fadde375ee1198451c7502047e2634ef8; PLN ab458c96c8c5500175545cca4960216bf4bbe43c (fetched by the library);
SWI-Prolog 9.3.36; Python harness of main d36f3d4 plus `experiments/wp4/`. No random draws, no seeds; one run.
A known property, written down before the run: the Contract rule `still-knows` uses the strength of the link
(here the share of right declarations), not its lower end, so a short record of right declarations can be enough for
"known". That is the library as it is; this experiment tests it.
