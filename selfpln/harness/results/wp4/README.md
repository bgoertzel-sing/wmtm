# WP4: one table of WMTM's past replays (Experiment 3)

Task t-2026-12-18-selfpln-wp4-history, branch hive/t-2026-12-18-selfpln-wp4-history, started from main d36f3d4.
Ids, counts, hashes, flag names and commit hashes only: no text of notes, messages, parses or goals. Where a case id
of the live store could be built from words (m03-write-once) it is replaced by `id-` and the first 12 hex digits of
its sha256.

## Files

| file | what |
|---|---|
| `replays.csv` | one line per version and case (`per_case`, or `per_case_rerun` for the two reruns below), or per version with totals (`totals_only`, marked; `totals_only_superseded_by_rerun` where a rerun replaced them). Columns: history, feature, step, version, commit, flags (relative to the history's step 0), case_group, case_id, conversation, outcome, k, n, granularity, source (repo path, /srv/hive-evidence path, `git:<branch>:<path>`, or `rerun:<file>`), source_sha256 |
| `inventory/histories_<family>.json` | per history: feature, task ids, outcome measure (which field of which file), case set, versions with commit, commit and result dates, flags, what was declared before the result (code, scope, named cases, source path or commit, never quoted), pass line with its source, rerun assessment, remarks |
| `curation.json` | which histories, versions and groups enter Experiment 3, what each version is compared with, six declaration recodes; reasons as codes |
| `histories.json` | the inventory with the curation applied (written by `build_table.py`) |
| `PREREG.md` | the pre-registration of Experiment 3, committed before the first library run |
| `REPORT.md` | the report of Experiment 3 |
| `e3_replays_strict.txt`, `e3_ledger_strict.jsonl` | Experiment 3, primary reading of "on record" (strict; REPORT section 6) |
| `e3_replays.txt`, `e3_ledger.jsonl` | Experiment 3 as pre-registered |
| `superseded/` | the two ledgers and outputs from before the g01-open23 curation fix, kept unchanged (REPORT section 6) |
| `SHA256SUMS` | hashes of every file in this folder |

Scripts: `experiments/wp4/extract/extract_<family>.py` (one per family, stdlib only, read-only; they read the
repository, other branches through `git show`, and /srv/hive-evidence), `experiments/wp4/rerun_identity.py`,
`experiments/wp4/build_table.py`, `experiments/wp4/e3_replays.py`.

## Inventory

- 47 histories, 226 versions, from 44 hive tasks (11 E-07/M-04, 4 recall, 7 R-02/P-05/R-10/P-01/R-08, 14 memory
  M-02 to M-12, 3 G-01, 8 S1/S2/prequery/guards). 218 versions have outcome lines; 8 (rebased versions of R-02, P-05,
  R-10, P-01) have none.
- 28 187 lines: 26 562 per case from the record, 1 600 per case from reruns, 21 totals, 4 totals superseded by reruns.
- Sources: 18 645 lines from files in this repository, 5 688 from /srv/hive-evidence, 2 254 from other branches,
  1 600 from reruns.
- Declarations: 83 versions carry a declaration made before their result (35 improves, 29 no_change, 10
  touches_named, 5 touches_some, 4 restores), 56 distinct (one declaration often covers versions in several
  histories); 143 versions have none.
- 15 further tasks were looked at and left out because they switched the live path, or have no 0/1 outcome per case
  on shared cases (`inventory/histories_switch.json`, `excluded`).

## Reruns (order item 3)

Only totals had been kept for four histories. Two were rerun from their inputs in the repository; neither needs a
parse or LLM call (synthetic, seeded, no note text), and both reproduce the recorded whole-output sha256:

| history | rerun | recorded | rerun |
|---|---|---|---|
| m05-flagoff-synthetic-200 | `reports/t-2026-11-26-wmtm-m05-eviction/tools/flagoff_replay.py` on 915bc8c and c88abb2 | 36301445096dbff4... both | 36301445096dbff4d6ff3db6969b1bbfdc30e9519aa3d520ae2121f8ea07e380 both |
| m09-flagoff-recall-identity | the M-09 branch's `tools/flagoff_recall_replay.py` on 915bc8c and 8c8d656 | 5319be33ec56e1a0... both | 5319be33ec56e1a03552ced8b46cd5c79141553094ca5343d5e27400a11c36d0 both (36 clusters, 600 recalls, 1 870 candidates) |

    S=<scratch>; for c in 915bc8c c88abb2 8c8d656; do mkdir $S/src-$c; git -C <wmtm> archive $c | tar -x -C $S/src-$c; done
    git -C <wmtm> show origin/hive/t-2026-11-27-wmtm-m09-semantic-recall:reports/t-2026-11-27-wmtm-m09-semantic-recall/tools/flagoff_recall_replay.py > $S/flagoff_recall_replay.py
    for c in 915bc8c c88abb2; do python3 <wmtm>/reports/t-2026-11-26-wmtm-m05-eviction/tools/flagoff_replay.py $S/src-$c > $S/m05_$c.json; done
    for c in 915bc8c 8c8d656; do (cd $S/src-$c && PYTHONPATH=. DUMP=$S/m09_$c.json python3 $S/flagoff_recall_replay.py); done
    python3 experiments/wp4/rerun_identity.py $S > rows.csv     # build_table.py does this

(Every WMTM_* variable unset; Python 3.13.7.) Output sha256: m05_*.json 36301445..., m09_915bc8c.json and
m09_8c8d656.json in `SHA256SUMS` of this folder's run record (REPORT.md).

Not rerun, totals only:

| history | why |
|---|---|
| m07-forgotten-derivs | the frozen input holds note text, and per-derivation outcomes would need the replay tool changed to print key hashes: a code change, not a rerun of the commit |
| p01-classlinks | per-case rows would need the Clerk A/B reader method rebuilt over frozen goal files, not a rerun of the commit; the effect of class_links per case is in r02-reader (s1 to s1cl) |
| floor-replay-1110, goal verdicts | goal ids were not stored per goal; the full arms also need a seed-journal snapshot that is not in the repository (the per-arm count-rule outcome of this history is per case and is used) |

The rebased versions without any outcome (R-02 rebase-s1/-s1cl, P-05 rebase-q, R-10 rebase-floor, P-01
cl+id-rebased) kept no totals either; rerunning them means running the shadow reasoner on every frozen spec. They are
listed with `no per-case outcome kept` and not used.

## Credit

The library, harness and `e2_time.by_conversation` are Ben Goertzel's (selfpln/). The replays, reports and
evidence the table is read from are the hive's WMTM tasks named in `inventory/`. The six extractors were written
for this task by helper agents working to a written specification and checked here.

## How to rebuild

    python3 experiments/wp4/build_table.py <wmtm checkout> <rerun dir> results/wp4
