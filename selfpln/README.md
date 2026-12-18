# Self-epistemic PLN, and how to try it on an agent with WMTM

Materials of 17 December 2026. A library of PLN rules with which a self-modifying system can reason about itself,
the paper behind it, and a document with a programme of experiments on an Omega agent with Working Medium-Term
Memory (WMTM), together with the code and data of the first results.

## What is here

| Folder | What it holds |
|---|---|
| `paper/` | *Self-Epistemic PLN via Probabilistic Distinction Calculus*, revised 17 December (PDF and LaTeX source) |
| `document/` | *Self-Epistemic PLN for an Agent with Working Medium-Term Memory: Application, Experiments, and Guidance for Coding Agents* (PDF and LaTeX source) |
| `library/` | `lib_selfpln.metta` (version 1.1), its 112 tests, and the scripts whose output the paper quotes |
| `harness/` | Python code that runs WMTM agents, copies and changes them, asks the library about them and keeps a ledger of forecasts; experiments 0 to 5; the synthetic runs; the output of every experiment |
| `CHANGES.md` | what changed since the version of 16 December, and why |

## For a coding agent

Read, in this order:

1. `document/self_epistemic_wmtm.pdf`, Sections 3 and 4 (how the library is applied, how forecasts are settled).
2. The same document, Appendix A, all of it. It has the rules of conduct, the set-up, the work packages WP0 to WP10
   with their criteria for being done, and the mistakes that are easy to make.
3. The description of the experiment you have been given, in Section 6 of the document.
4. Where you need the reasons behind a rule: `paper/self_epistemic_pln.pdf`, Sections 6 and 7 (rules) and 10
   (implementation).

Start with WP0: reproduce everything in `harness/results` before changing anything.

Three rules matter more than the rest. Never touch the live agent, its state, flags, journal or schedulers: work on
copies, outside every repository. Never put the text of notes or messages into reports, logs or prompts: ids,
counts and hashes only. Write every forecast into the ledger before its outcome is computed.

## Quick start

Needs SWI-Prolog 9.3 or later, Python 3.11 or later with numpy and scipy, a checkout of the WMTM repository
(branch `main`), and PeTTa at a fixed revision. The library fetches PLN by itself, at a fixed revision.

```
git clone https://github.com/trueagi-io/PeTTa.git
git -C PeTTa checkout 76ae601fadde375ee1198451c7502047e2634ef8

python3 library/run_tests.py PeTTa                      # 112 passed, 0 failed
python3 harness/tests/test_harness.py WMTM PeTTa library/lib_selfpln.metta

cd harness
python3 experiments/e0_pilot.py runs                    # compare with results/e0_pilot.txt
```

`WMTM` is the path of the WMTM checkout and `PeTTa` that of the PeTTa checkout. The commands for the other
experiments are in Appendix A.4 of the document. Each script prints its usage when called without arguments.

## The library in one paragraph

What is believed of a version `v` of the system is an ordinary PLN statement, `(Implication (Being v) S)`, with a
truth value and a list of evidence identifiers. A link `(Implication (Being w) (As v S))` says on what share of cases
version `w` does what `v` would do. Ten rules carry beliefs from one version, copy or mode to another (Crossing),
correct them with a few judged cases on which the versions differ (Retest), pool evidence without counting anything
twice, weigh the system's own reports, keep track of requirements, and so on. `SelfPLN.Ask` answers a question by
chaining these rules and PLN's own, and returns the truth value, the evidence and the proof:

```
!(SelfPLN.Tell &kb ((Sentence ((Implication (Being v7) careful) (Counted 19 20)) (tests7))
                    (Sentence ((Implication (Being v8) (As v7 careful)) (Counted 190 200)) (probes78))))
!(SelfPLN.Print (SelfPLN.Ask &kb (Implication (Being v8) careful)))
```

## What has and has not been shown

The rules have been tested on simulated self-modifying systems, and on the memory component of an Omega agent
running synthetic conversations without its language model. No complete agent has been tested, and nothing in the
harness acts on a live agent. Section 5.7 of the document says what the first results do not show.
