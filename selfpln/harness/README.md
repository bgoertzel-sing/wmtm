# Harness for self-epistemic experiments on WMTM

Code for the experiments in `../document/self_epistemic_wmtm.pdf`. Read Appendix A of that document before using it.

## Package `selfpln_wmtm`

| Module | What it does |
|---|---|
| `agent.py` | `setup(repo)` imports WMTM from a checkout, sets its clock and switches off its background workers (once per process). `conversation(repo, seed)` makes a synthetic journal and 120 user turns with the WMTM team's own generator. `Agent(conv)` is one agent in one folder: `turn(i)`, `copy(flags)`, `ask_copy(i, message)`, `set_flags`, `store()`, `close()`. `CHANGES` lists the 14 flag changes of the pilot. |
| `library.py` | `being`, `holds`, `link`, `on_changed`, `sentence` write beliefs; `Library(petta, lib).ask([(beliefs, question), ...])` returns `Answer(truth, evidence, steps)` or `None`. Evidence identifiers must end in a number. |
| `ledger.py` | `Ledger(path)`: `commit` a forecast, later `settle` it; hash-chained JSON lines, never rewritten. `holds`, `log_score`, `table`, `show`. |
| `truth.py` | The library's truth functions in Python, for scoring and checks; `effective` counts cases by conversation. |

## Scripts

Run from this folder. Each prints its usage when called without arguments.

| Script | Experiment | Output in `results/` |
|---|---|---|
| `experiments/collect.py WMTM` | 0: let agents run, change and copy them, write down what they show | `runs/` (about a minute per conversation and core) |
| `experiments/e0_pilot.py runs` | 0: what a change does | `e0_pilot.txt` |
| `experiments/e1_one_change.py runs PETTA LIB 100 LEDGER` | 1: one change, one skill | `e1_one_change.txt` |
| `experiments/e2_time.py runs PETTA LIB` | 2: will I remember? | `e2_time.txt` |
| `experiments/e3_history.py WMTM PETTA LIB` | 3: the history of E-07 | `e3_history.txt` |
| `experiments/e4_season.py run WMTM` | 4: thirty versions through all conversations | `season/` (about 45 minutes on two cores) |
| `experiments/e4_season.py ask season PETTA LIB` | 4: what is known of the newest version | `e4_season.txt` |
| `experiments/e4_season.py choice season` | 4: which of two proofs to believe | `e4_choice.txt` |
| `experiments/e5_which_version.py runs PETTA LIB` | 5: which version am I? | `e5_which_version.txt` |
| `tests/test_harness.py WMTM PETTA LIB` | checks of the harness itself; run before and after every change | four lines "passed" |

`WMTM` is a checkout of the WMTM repository (branch `main`), `PETTA` a checkout of PeTTa at revision
`76ae601fadde375ee1198451c7502047e2634ef8`, `LIB` the file `../library/lib_selfpln.metta`.

All seeds are fixed, so the numbers should come out as in `results/` to the last digit (apart from the lines that
give the time taken). The conversations in `runs/` and `season/` are synthetic and hold identifiers only.

Scripts that write a ledger refuse to overwrite one. Give a new file name for every run.
