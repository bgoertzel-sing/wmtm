# WMTM status, 2026-12-17

A dated snapshot for readers outside the team: what WMTM is, what is built, what runs live, what has been tried and
what was learned. The design is Ben Goertzel's design doc of 5 September 2026 (`docs/wmtm_design_doc.txt`). The
longer guides, `docs/overview/WMTM_OVERVIEW.md` and `docs/overview/WMTM_COMPONENTS.md`, describe the build as of
2026-11-13 and are still accurate on the architecture; this file covers what changed since.

## In one paragraph

WMTM (Working Medium-Term Memory) is a bounded, mutable working layer between an agent's short-term context and its
long-term journal of notes. Each turn it recalls notes into a store of at most 60 items, gives them ECAN-style
attention (STI/LTI), lets a background reasoner derive new items from them, decays and forgets, and builds the
context block the agent sees. It runs inside one live agent (ProtoCosmo2, an OmegaClaw/Iter bot) and is also used
as per-agent memory in the omega-collapse experiments. The bookkeeping half of the design (bounded store, decay,
forgetting log, one eviction rule, derived items that carry their sources) is built and tested. The reasoning half
is narrower than the design: the only reasoner is PeTTaChainer over atoms from Man Hin's semantic parser, and its
conclusions rarely reach the agent's context.

## Which code is which

| | Commit | What it is |
|---|---|---|
| `main` | `3df79f4` (2026-12-14) | Everything built so far. New work since November is behind runtime flags that are off by default. |
| Live | `aad4b88`, branch `hive/t-2026-12-14-wmtm-e07v3-live-switch` | `main` as of 2026-11-24 (`fd48815`) plus backports of the semantic-parser pin, the per-note snapshot guard and E-07 v3. Version string `0.7.0rc2+e07v3`. |
| Last tag | `v0.7.0-rc2` (2026-10-23) | Goal engine on GoalChainer v2. Older than both of the above. |

Every change on the live branch is also on `main` (the backported commits' originals are ancestors of `main`).
`main` adds the experiments and flags listed in `docs/RELEASES.md` under "Untagged", all off by default. To compare designs, read `main`; to see exactly what the live
agent runs, check out `aad4b88`.

## Architecture (short)

- `wmtm/api.py`: the host interface (`WMTM`, `WMTMConfig`): `observe`, `context_for`, `derive`, `save`.
- `wmtm/context.py`, `orchestrator.py`, `store.py`, `attention.py`, `eviction.py`, `forgetting.py`: the per-turn
  cycle: recall, stimulus, decay, stale cleanup, eviction, context block. Store capacity 60 (the design says 200; 60
  came from the original Iter glue).
- Recall: keyword matching plus graph spreading (seeds: this turn's matches plus the top 10% most active).
- Reasoner: `wmtm/workers/pc_shadow.py` runs PeTTaChainer in a detached, niced, memory-capped worker over atoms
  parsed from notes (`master_loader.py`, `semparse_*`). Results are admitted under gates (`pc_admit.py`: trivial
  restatements, already-known items and unrenderable heads are dropped). The worker never blocks the turn, so
  conclusions arrive a turn or more later.
- Parser: Man Hin's semantic-parsing-hitl, pinned at `ea005032`, sentence mode, one LLM call per sentence (capped
  per hour).
- Goals: `wmtm/goals`, a log-only goal engine whose core is MesTTo's GoalChainer v2, run as a separate process from
  its own install (`docs/GOALS_V2.md`). It finds open items (questions, promises) and proposes follow-ups; it never
  acts.
- Corrections: E-07 (`corrections*.py`): a later statement that corrects an earlier one ("make that the 14th")
  retires the older value. Idea from Khellar Crawford's Parser Clerk, built from scratch.
- Configuration: every behaviour change is a key in `wmtm/runtime_config.py` (SPEC), read from
  `<state_dir>/_wmtm_flags.json` each cycle. The README's flags table lists them.

## What runs live (2026-12-17)

Flags on in the live agent's flags file (names only; paths and ids omitted):
`pc_shadow`, `reasoner: pettachainer`, `semparse_feed` (`semparse_mode: sentence`, pin `ea005032`),
`shadow_load_order: master_ops`, `shadow_extra_rules`, `shadow_note_impl_goals`, `shadow_label_replace`,
`shadow_max_goals: 0` (no cap), `shadow_budget_s: 45`, `speaker_link`, `goalchainer` with `goal_engine: v2`,
`statement_corrections_v3`. Everything else runs on the SPEC default.

## Results since 2026-11-13

Each line names the hive task whose report has the evidence. Reports carry ids, counts and hashes only, never note
text.

| Item | Result |
|---|---|
| Man Hin's master parser on the live path (L-06) | Live since 2026-11-16; healthy over 24 h. |
| Extra rules and note-implication goals (R-01, E-01) | Reader pass rose from 8 to 20 of 75 expected conclusions, in shadow. |
| Attention growth (M-12) | Live STI reached 1e7-1e8 and LTI 1e26-1e29 (the design expects STI around 0-10). Cause found (relevance stimulus scaled with the top STI); fixed behind `bounded_stimulus` (off). With it on, STI peaks at 13-59. Required for the omega-collapse goal arm. |
| LTI in recall (M-06) | Built behind `writeback_lti` / `recall_lti_weight` (off); waits on M-12 being live. |
| Contradictions in the store (M-04) | Built behind `contradiction_resolution` and `value_supersession` (off). |
| Statement corrections E-07 v1-v3 | v3 passed its canary (current value right 15/15 natural, 18/18 shaped, 0 old values proved) and is live since 2026-12-15. No real correction has arrived since, so live evidence so far is "no harm", not "works" (t-2026-12-14-wmtm-e07v3-live-switch). |
| Derived items reaching context (M-02, t-2026-12-09-wmtm-derived-grace, t-2026-12-10-wmtm-derived-crossnote) | Derived items almost never reach the context block, so they are never "used", so nothing qualifies for writeback (M-03). Parked behind parser quality (P-08). |
| Improvise-mode parsing in shadow (t-2026-12-09-wmtm-improvise-shadow) | Built behind `improvise_shadow` (off). |
| Goal engine A/B (G-01, G-01b, G-01c) | Dropped. A closure rule cut repeat proposals from 0.98 to 0, but recall of open items at the turn they matter was 0/23, under the stop line of 1/3. The engine stays log-only; its flags are on `main`, off. |
| Same-turn conclusions (R-08) | Dropped. With a 3 s cap every same-turn pass timed out and admitted nothing; at 60 s conclusions were admitted but still not shown. The bottleneck is ranking and recall, not timing. Flag `same_turn_reasoning`, off. |
| Three-parser comparison (Man Hin, Parser Clerk, PLN-RAG) | Pilot only; closed 2026-12-01. Man Hin's parser stays. Three Clerk ideas were rebuilt in WMTM: E-04, M-04, E-07. |

## Known gaps against the design

- **Conclusions rarely reach the agent.** The live load order (`master_ops`) builds proof goals without the
  request-anchored ranking (`shadow_goal_rank` is applied only on the older `build_snapshot` path), and about half of
  the proved results are dropped as trivial at admission. This is the main reason reasoning has little visible
  effect.
- **No usefulness signal.** Utility counts an item as used when it is shown, not when the reply used it (M-02), so
  writeback of durable conclusions (design §9, M-03) and promotion (M-11) stay off.
- **No ECAN-driven recall when idle.** The design's periodic re-sampling of high-LTI items (§8.1c) is not built.
  With no user traffic the store drains.
- **Attention is unbounded live** until `bounded_stimulus` is switched on (M-12).
- **Reasoning scope.** Deduction-style chaining (Inheritance/Implication transitivity, Member x Inheritance) and an
  induction fold only; chains of at most 3 steps. No abduction, analogy or evidence merging; Omega-PLN is not used
  (deferred by Ben, 2026-11-13).
- **Parser limits** dominate downstream quality: few class-level links (P-01), missing premises (P-02), about 10%
  run-to-run variance (P-04).
- **Goals.** The design doc has no goal section. Goals came later (goal-driven inference, omega-collapse goal
  atoms). The goal engine proposes but nothing closes the loop from need to action to outcome to learning.

## Where it is going

- **omega-collapse** (multi-agent dialogue that resists collapse into repetition) uses WMTM as each agent's memory.
  The current plan uses GoalChainer v2 as the decision core of the goal-driven arm, with WMTM as recall memory. A
  later, shared engine would let WMTM's goal layer and that arm use one need/act/outcome/learn loop.
- After that: `bounded_stimulus` and LTI recall live, request-anchored ranking on the `master_ops` path, and a
  usefulness signal that credits items the reply actually used.

## How to run it

```sh
pip install -e .[test]          # numpy + pytest; no LLM or network needed for the tests
python3 -m pytest -q
```

The reasoner and parser need the vendored PeTTa/PeTTaChainer runtime (`scripts/vendor_runtime.sh`,
`PETTA_PIN.md`) and the pinned parser (`scripts/fetch_semparse_hitl.sh`); the goal engine needs GoalChainer v2
installed separately (`docs/GOALS_V2.md`). The test suite skips what is not installed.

On `main` at `3df79f4`, without the PeTTa runtime, parser or GoalChainer installed (2026-12-17): 1887 passed,
99 skipped, 7 xfailed. `tests/test_feed_watch.py::test_running_young_worker_is_ok` is timing-sensitive: it can fail
when the machine is busy and passes when run alone.

## Not in this repository

No real memories, journals or conversation text (see the README). Live behaviour also depends on the agent's flags
file, which is outside the repo; this page lists its switches.
