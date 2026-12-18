# Reproducing Ben's self-epistemic PLN library and WMTM harness (WP0)

Task t-2026-12-18-selfpln-wp0-reproduce-v2. Run on 17 December 2026 (America/Vancouver). The library, harness,
synthetic data and reference results are by Ben Goertzel (zip of 17 December 2026); this file records only the rerun.

**Result: every file in `harness/results` was reproduced.** After excluding the lines that give the time taken
(which the scripts do not print), all seven output files match the provided ones line for line. The library tests
pass (112 of 112), the harness tests pass (four lines "passed"), two self-collected conversations have the same
content as the provided `runs/`, and a full regeneration of `season/` (24 of 24 files) has the same content as the
provided one. No code was changed.

## What is in this folder

The first commit on this branch (`d629c81`) adds `library/`, `harness/`, `README.md`, `CHANGES.md` and
`SHA256SUMS` from `selfpln-wmtm-2026-12-17.zip` (sha256 `372aa00df84439081df2d98afae7aff3a4020a05bbfc1608bcadeb9789901211`),
byte for byte, with `__MACOSX/`, `.DS_Store`, `paper/` and `document/` left out. This file is the only addition.

Checksums, run inside `selfpln/` on the export of commit `d629c81` (`git archive d629c81 selfpln`):

    sha256sum -c SHA256SUMS
    78 files OK, 0 mismatches
    4 lines excluded on purpose (files not copied): ./document/self_epistemic_wmtm.pdf, ./document/self_epistemic_wmtm.tex,
      ./paper/self_epistemic_pln.pdf, ./paper/self_epistemic_pln.tex

## Machine and versions

| Item | Value |
|---|---|
| Machine | Intel Core i7-1165G7 (4 cores, 8 threads), 15 GB RAM, Pop!_OS 22.04, Linux 7.1.1. Shared with other work (load 6 to 11 during the runs) |
| SWI-Prolog | 9.3.36 (Ben's results: 11.1.1) |
| Python | 3.13.7, numpy 2.5.5, scipy 1.18.1 (venv) |
| PeTTa | trueagi-io/PeTTa `76ae601fadde375ee1198451c7502047e2634ef8`, fresh clone, no `mork_ffi` build (run.sh takes the plain swipl path) |
| PLN | fetched by the library into `PeTTa/repos/PLN`: origin `https://github.com/trueagi-io/PLN.git`, `ab458c96c8c5500175545cca4960216bf4bbe43c` |
| WMTM | bgoertzel-sing/wmtm `main` at `8a6c45a09d307a6b055d0314d92ae4bb6329272b` (the task's base), as a separate clean detached worktree; flags: harness defaults, `WMTM_*` variables unset. `git status` of that checkout is clean after all runs (nothing written to it) |
| Library | `lib_selfpln.metta` v1.1, sha256 `a67060ef...` (as in SHA256SUMS) |

The WMTM vendored PeTTa/PeTTaChainer were not used (document A.4). No language model was called. The live agent, its
state, flags, journal and schedulers were not read or written: agents ran in temporary folders under `/dev/shm`
made by `agent.py`.

## Commands

Everything ran from an export of commit `d629c81` in a scratch folder outside every repository:

    S=~/scratch/selfpln-wp0; RUN=$S/v2/run/selfpln; OUT=$S/v2/out; PETTA=$S/PeTTa; WMTM=<clean checkout of wmtm main 8a6c45a>
    git -C <wmtm> archive d629c81 selfpln | tar -x -C $S/v2/run
    export PATH=<swipl-9.3.36>/bin:$S/venv/bin:$PATH LANG=C.UTF-8      # and unset every WMTM_* variable

    cd $RUN
    python3 library/run_tests.py $PETTA
    python3 harness/tests/test_harness.py $WMTM $PETTA library/lib_selfpln.metta

    cd $RUN/harness
    python3 experiments/e0_pilot.py runs                                                   > $OUT/e0_pilot.txt
    python3 experiments/e1_one_change.py runs $PETTA ../library/lib_selfpln.metta 100 $OUT/e1_ledger.jsonl > $OUT/e1_one_change.txt
    python3 experiments/e2_time.py runs $PETTA ../library/lib_selfpln.metta                > $OUT/e2_time.txt
    python3 experiments/e3_history.py $WMTM $PETTA ../library/lib_selfpln.metta            > $OUT/e3_history.txt
    python3 experiments/e4_season.py ask season $PETTA ../library/lib_selfpln.metta        > $OUT/e4_season.txt
    python3 experiments/e4_season.py choice season                                         > $OUT/e4_choice.txt
    python3 experiments/e5_which_version.py runs $PETTA ../library/lib_selfpln.metta       > $OUT/e5_which_version.txt
    python3 experiments/collect.py $WMTM --conversations 2 --jobs 2 --out $OUT/collected
    python3 experiments/e4_season.py run $WMTM --versions 30 --conversations 24 --jobs 4 --out $OUT/season

    cd $RUN/library
    python3 verify_self_epistemic.py; python3 selfpln_sim.py
    python3 selfpln_effort.py $PETTA lib_selfpln.metta; python3 selfpln_chains.py $PETTA

All stderr files were empty and every command exited 0.

Comparison, for each file `f` in `harness/results`:

    cmp <(grep -v '^took [0-9]* seconds$' results/f) $OUT/f

and for the conversations and seasons, the decompressed JSON: `cmp <(zcat provided) <(zcat new)`. (The `.gz` files
themselves differ from byte 5 on, in the gzip header's time stamp.)

## Tests

| Test | Result | Expected |
|---|---|---|
| `library/run_tests.py` | **112 passed, 0 failed** (19.9 s) | 112 passed, 0 failed |
| `harness/tests/test_harness.py` | passed: ledger, functions, questions, copies (2.4 s) | four lines "passed" |

## Every file in harness/results

| File | Result | How compared, and what differs |
|---|---|---|
| `e0_pilot.txt` | **same** | 22 of 22 lines identical; provided file has one more line, `took 0 seconds` |
| `e1_one_change.txt` | **same** | 10 of 10 lines identical; provided has `took 60 seconds` |
| `e2_time.txt` | **same** | 19 of 19 lines identical; provided has `took 9 seconds` |
| `e3_history.txt` | **same** | 20 of 20 lines identical; provided has `took 1 seconds` |
| `e4_season.txt` | **same** | 45 of 45 lines identical; provided has `took 194 seconds` |
| `e4_choice.txt` | **same** | 14 of 14 lines identical; provided has 4 more lines, a blank line and the `real/user/sys` output of the shell's `time` |
| `e5_which_version.txt` | **same** | 22 of 22 lines identical; provided has `took 1 seconds` |

Why the timing lines are missing: none of the scripts prints them (`grep -n took harness/experiments/*.py` finds no
such print); they were added around Ben's runs, and the harness README says they are the lines expected to differ.

## Data regenerated

| Data | Result |
|---|---|
| `runs/conversation_001.json.gz` (collect.py, seed 1) | **same content** (decompressed sha256 `42cedbe8669626da...`, identical to the provided file) |
| `runs/conversation_002.json.gz` (collect.py, seed 2) | **same content** (decompressed sha256 `f1766844a6f0930c...`) |
| `season/season_001...024.json.gz` (e4_season.py run, not required by A.4) | **24 of 24 same content** |

The collector took 2 min 7 s for two conversations on two processes, the season run 13 min 25 s on four.

## Library checks behind the paper (no reference files; compared with the paper's tables by hand)

| Script | Result | Compared with |
|---|---|---|
| `verify_self_epistemic.py` | "all checks passed" (29 checks, 65 s) | the script's own pass/fail |
| `selfpln_sim.py` | ran, 57 s | spot checks agree: the Retest table (section 4 of the output) equals the paper's Table "tab:retest" in all 18 numbers; row "spreads, worst case" 0.94-0.96-0.98, width 0.41, error 0.086, and row "variances averaged" 0.96-0.98-0.99, 0.48, 0.089 equal the paper's; the trace of one agent (section 12, 24 rows of 8 numbers) equals the data of the paper's figure "fig:trace". Not every number was compared |
| `selfpln_chains.py` (2000 systems) | ran, 14 min | table "tab:chains": rules of the paper 0.935 / 0.26 / 0.056 (paper 0.94, 0.26, 0.056); inferred premises as certain 0.774 / 0.20 / 0.055 (paper 0.77, 0.20, 0.055); PLN modus ponens 0.971 / 0.74 / 0.101 (paper 0.97, 0.74, 0.101); 13 of 2000 unanswered (paper: thirteen); by steps 1-4: 0.934, 0.924, 5-9: 0.949, 0.941, 10+: 0.971 (paper: 93, 95, 97 percent); SelfPLN.Ask and PLN.Query agree on 0.945 (paper: 95 percent) |
| `selfpln_effort.py` | 30 versions: 302 questions, 1.70 s | paper and CHANGES.md: "about 300 questions and under a second"; the count agrees, the time is longer on this loaded machine |

## Code changes

None. No file of the library or the harness was changed; the only setup was putting SWI-Prolog 9.3.36 and the venv
on `PATH`, setting `LANG=C.UTF-8`, and passing absolute paths for PeTTa, WMTM and the ledger.

## Notes

- SWI-Prolog 9.3.36 instead of Ben's 11.1.1 made no difference to any output.
- WMTM `main` was taken at the task's base `8a6c45a`. `origin/main` has since moved to `d865204` (the r08
  same-turn-conclusions merge, which touches 3 files under `wmtm/`, and a STATUS document). The outputs match at
  `8a6c45a`; they were not rerun at `d865204`.
- The ledger written by e1 (`$OUT/e1_ledger.jsonl`, 16800 lines) stays in scratch; it holds time stamps and is not
  among the results to compare.
