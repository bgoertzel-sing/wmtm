# WMTM — Working Medium-Term Memory

Mutable active memory layer between short-term context and the long-term
PeTTa/MeTTa journal: recall, ECAN-style attention, inference (PLN-style
deduction/induction/abduction), forgetting and writeback.

Extracted from the ProtoCosmo2 Iter tree (snapshot `83ea611`, branch
`agent/protocosmo2-live-snapshot-20261015`) with the `wmtm/` git history
(subtree split). `v0.1.0` is byte-identical package code to that snapshot.

- Package: `wmtm/` (engine layout unchanged from the Iter tree for now).
- Public interface: `wmtm/api.py` (`WMTM`, `WMTMConfig`), see below.
- Tests: `python3 -m pytest` (no LLM, no network).
- PeTTa requirement: see `PETTA_PIN.md` (v1.0.5).
- **Current status (start here): `docs/STATUS.md`** (dated; what is built, what runs live, results, gaps).
- Design: `docs/wmtm_design_doc.txt` (Ben Goertzel, 2026-09-05). Design notes: `docs/`; release/tag mapping: `docs/RELEASES.md`.
- `scripts/benchmark_wmtm.py`: micro-benchmark (run with `PYTHONPATH=.`).

GoalChainer v1 feed removed (F2, review section 10): `decide()` and
`goalchainer_bridge.run_goalchainer_over_wmtm` no longer send notes to GoalChainer v1, which read none
of them (it reads only `(Acceptable <action>)` STV/EC atoms). WMTM goals run on GoalChainer v2 (`wmtm/goals`).

## Interface (v0.2)

```python
from wmtm.api import WMTM, WMTMConfig
mem = WMTM(WMTMConfig(state_dir="memory"))          # journal defaults to PettaJournal(<state_dir>/_journal or $JOURNAL_DIR)
mem.observe({"user": user_text, "assistant": reply})  # reply only if it answered a real user message
ctx = mem.context_for(user_text)                      # "" -> automated fast path; returns block or None
mem.derive(note, source_ids)                          # explicit tool (flock-protected pending file)
mem.decide(request)                                   # removed (F2): returns why; goals use GoalChainer v2
mem.save(); mem.close()
```

`WMTMConfig` injects `state_dir`, `journal` (any object with `read_lines()` /
`append(note, supersedes, about)`), `llm` (unused yet), `petta` (unused yet),
`use_goalchainer`, `reasoner` (`"pettachainer"` default, or `"off"`; v0.5 removed `"python"`), `capacity` (60),
time budgets.

- `wmtm/context.py`: generic per-turn logic moved verbatim from Iter's
  `transformations/wmtm_context.py` (noise/duplicate filtering, stale cleanup,
  response feedback, relevance stimulus, formatting, automated fast path).
- `wmtm/journal.py`: default journal, moved from Iter's `_petta_journal.py`.
- `adapters/`: reference Iter files (NOT installed anywhere):
  `iter_transformation.py` (replacement for transformations/wmtm_context.py;
  Iter message parsing stays there), `iter_tool_wmtm_derive.py`,
  `iter_tool_goalchainer_decide.py`.
- CLI stub: `python -m wmtm context --state-dir DIR [--journal-dir DIR] < turn.json`,
  `python -m wmtm derive --state-dir DIR NOTE [IDS...]`.

## Background reasoner shadow and parse feed (v0.3)

Optional, off by default, enabled per bot through `<state_dir>/_wmtm_flags.json` (re-read every cycle; no
restart): a PeTTaChainer shadow that runs PeTTaChainer on the top-K items (since Track L the only reasoner; the
Python PLN engine was removed), and a
semantic-parse feed that parses items through the bot's LLM gateway (default cap 20 parses/hour). Both run in
detached, niced, memory-capped workers (`python -m wmtm.workers.*`) and never affect the cycle. See
`docs/RUNTIME.md`; `scripts/vendor_runtime.sh` builds the PeTTa 3681b9b / PeTTaChainer bdae8d7e (no patch)
runtime, `scripts/fetch_semparse_hitl.sh [DEST] [PIN]` fetches semantic-parsing-hitl @f44d7b74 by default, or @24e37182 for the sentence mode (MIT; templates + LICENSE, pin and checksums checked per pin).

v0.5.0-rc2 adds ranked shadow goals (chains up to 3 steps, anchored on the current request; `shadow_goal_rank`,
default on), treats derived strength as a probability (`reasoner_min_strength` 0.5, `reasoner_negation`
skip|unlikely, default skip) and an optional CONTEXT coreference parse path (`semparse_context`, default off).
v0.5.0-rc3 fixes the recall/context plumbing: freshly recalled notes survive stale cleanup, the context block is
ranked by relevance to the current request (longer, request-focused item text under a character budget), and the
request is stored as a `source_type=user` item so request-anchored goal ranking works. v0.5.0-rc4 adds optional
speaker linking for the semantic parser (`speaker_link`, default off; the request item carries its request
metadata). v0.6.0-rc1 adds the GoalChainer phase-1 goal engine (`goalchainer`, default off): needs, candidate
actions and a legitimacy veto computed in the shadow worker; proposals are only logged to
`<runtime_dir>/goalchainer/proposals.jsonl`, never shown or acted on; reply detection reads the channel's completed
request files (`goal_requests_dir`). See `docs/RELEASES.md`. v0.7.0-rc1 moves the goal engine's core (need
regulation, deontic legitimacy, ranking) to MesTTo's GoalChainer v2, run as a separate process from its own,
separately installed environment (GPL-3.0 code is never vendored or imported); `goal_engine: native` rolls back to
the v0.6 core. See `docs/GOALS_V2.md`. v0.7.0-rc2 (Track V) fixes the WMTM goal layers: closure from older and
sender-less replies and from later journal notes, a 7-day item age cap, (person, topic cluster) dedupe, alias /
bundle / fragment text fixes and a live-flag contradiction check (`docs/RUNTIME.md`).

## Runtime flags reference

Every flag the code reads is defined in `wmtm/runtime_config.SPEC` (107 keys, listed below in SPEC order).
`runtime_config.resolve()` is the only reader of the flags file (via `read_flags_file()`), and it is
re-run every cycle, so changes take effect without a restart.

Precedence (later wins): SPEC default < `<state_dir>/_wmtm_flags.json` < environment variable (set and
non-empty). A missing, unreadable or non-object flags file counts as absent. Keys starting with `_`
(e.g. `_changed`) are ignored; any other key not in SPEC is reported in `cfg["_source"]["unknown_keys"]`
and otherwise ignored. A value that cannot be converted to the flag's type is skipped and reported in
`cfg["_source"]["invalid"]` (by key for a bad file value, by env var name for a bad env value). The value from the
previous layer stays: a bad file value keeps the default, and a bad env value keeps the file value if there is a valid one, otherwise the default. `reasoner` values other than `pettachainer`/`off`
are invalid and become `off`. Data-dir defaults: `runtime_dir` = `<state_dir>/_wmtm_shadow`,
`shadow_dir` = `<runtime_dir>/pc_shadow`, `semparse_dir` = `<runtime_dir>/semparse_cache`;
`python` defaults to the running interpreter.

Not flags: `goal_requests` and `goal_notes` are filled in internally by the goal engine
(`wmtm/goals/engine.py`); `state_dir` and `_source` are added by `resolve()`.
"Read at" shows up to two read sites.

| key | env var | type | default | notes (from `runtime_config.SPEC`) | read at |
|---|---|---|---|---|---|
| `pc_shadow` | `WMTM_PC_SHADOW` | bool | `false` | When true, every cycle launches the detached PeTTaChainer shadow worker (`pc_shadow.maybe_launch`), and so does every automated turn if `hooks_on_automated` is set. `reasoner = pettachainer` forces the launch even when this is false. | `wmtm/orchestrator.py:390` `wmtm/context.py:473` |
| `semparse_feed` | `WMTM_SEMPARSE_FEED` | bool | `false` | When true, every cycle queues the top `shadow_k` active items for semantic parsing and may start the parse worker (`parse_cache.maybe_feed`). | `wmtm/orchestrator.py:396` `wmtm/parse_cache.py:332` |
| `reasoner` | `WMTM_REASONER` | str | `''` | pettachainer\|off; "" = API default (pettachainer); anything else = off | `wmtm/runtime_config.py:269` `wmtm/runtime_config.py:270` |
| `reasoner_max_age_s` | `WMTM_REASONER_MAX_AGE` | float | `900.0` | A shadow-worker result older than this many seconds is skipped as `stale` and none of its conclusions are admitted. 0 or empty falls back to 900. | `wmtm/pc_admit.py:137` |
| `reasoner_max_admit` | `WMTM_REASONER_MAX_ADMIT` | int | `5` | The most PeTTaChainer conclusions admitted from one worker result, after the per-fact cap. 0 falls back to 5. | `wmtm/pc_admit.py:182` |
| `reasoner_min_strength` | `WMTM_REASONER_MIN_STRENGTH` | float | `0.5` | Track O: derived strength is a probability; below reasoner_min_strength it means "probably not" | `wmtm/pc_admit.py:43` |
| `reasoner_negation` | `WMTM_REASONER_NEGATION` | str | `'skip'` | skip \| unlikely ("unlikely: &lt;text&gt;") | `wmtm/pc_admit.py:51` |
| `reasoner_initial_sti` | `WMTM_REASONER_INITIAL_STI` | float | `1.0` | Base starting STI of an admitted PeTTaChainer conclusion (F1 §4). 0 or empty falls back to 1.0. | `wmtm/pc_admit.py:118` |
| `reasoner_initial_sti_rel` | `WMTM_REASONER_INITIAL_STI_REL` | float | `4.0` | Added to the base STI times the conclusion's request relevance (0-1). 0 or empty falls back to 4.0. | `wmtm/pc_admit.py:119` |
| `same_turn_reasoning` | `WMTM_SAME_TURN_REASONING` | bool | `false` | t-2026-12-14-wmtm-r08-same-turn-conclusions: with reasoner=pettachainer, cycle() waits up to `same_turn_wait_s` for the shadow worker it just launched and admits that run's conclusions in the same turn; on timeout the run is admitted next turn as before. Off = 1-turn lag. | `wmtm/orchestrator.py` |
| `same_turn_wait_s` | `WMTM_SAME_TURN_WAIT` | float | `3.0` | Wall-clock cap in seconds on the `same_turn_reasoning` wait. | `wmtm/orchestrator.py` |
| `admit_trivial_filter` | `WMTM_ADMIT_TRIVIAL_FILTER` | bool | `true` | GAP-5 rule `trivial_restatement`: refuse a PeTTaChainer conclusion whose proof is only an nwdef head-noun step or a Narrow-restriction echo over asserted facts (proof shape, not names), or only master-rule restatements matched by rule id (symmetry: `coref_sym`, `so_sym`; plain coreference: `same_coref`, `coref_bearer`; the role rules `coref_agent/patient/theme/member/possession` are not trivial). Refusals are logged in admit_log.jsonl. | `wmtm/pc_admit.py:449` |
| `admit_provenance_detail` | `WMTM_ADMIT_PROVENANCE_DETAIL` | bool | `false` | When on, admitted PeTTaChainer candidates' provenance and `trivial_refused` log entries gain `premises` (statement labels cited by the proof; skolem symbol suffixes are not premises), `sources_all` (source item ids) and `n_notes`; admit_log.jsonl gets an `admit_detail` row. Off = rows unchanged. | `wmtm/pc_admit.py:618` |
| `semparse_context` | `WMTM_SEMPARSE_CONTEXT` | bool | `false` | Track O: CONTEXT coreference (off by default; results go to &lt;semparse_dir&gt;/ctx1, the old cache is kept) | `wmtm/parse_cache.py:339` `wmtm/parse_cache.py:492` |
| `context_max_notes` | `WMTM_CONTEXT_MAX_NOTES` | int | `3` | Context parse (`semparse_context`): the most earlier notes passed as context for one item (`select_context`). | `wmtm/parse_cache.py:414` `wmtm/parse_cache.py:508` |
| `context_max_atoms` | `WMTM_CONTEXT_MAX_ATOMS` | int | `40` | Context parse: the most atoms from earlier notes passed as context. | `wmtm/parse_cache.py:415` `wmtm/parse_cache.py:509` |
| `context_max_chars` | `WMTM_CONTEXT_MAX_CHARS` | int | `4000` | Context parse: the most characters of context atoms passed. | `wmtm/parse_cache.py:416` `wmtm/parse_cache.py:510` |
| `context_passage_chars` | `WMTM_CONTEXT_PASSAGE_CHARS` | int | `600` | Context parse: the item text is split into passages of at most this many characters, and each passage is parsed separately. | `wmtm/parse_cache.py:422` `wmtm/parse_cache.py:512` |
| `speaker_link` | `WMTM_SPEAKER_LINK` | bool | `false` | Track Q: speaker linking. When true, new parses resolve who is speaking (via `speaker_map` / `speaker_self`) and go to &lt;semparse_dir&gt;/spk1; old caches are kept, no backfill. Can be set in the flags file or with `WMTM_SPEAKER_LINK` (normal precedence). | `wmtm/parse_cache.py:335` `wmtm/workers/semparse_feed.py:100` |
| `speaker_map` | `WMTM_SPEAKER_MAP` | dict | `{}` | Object mapping a Telegram user id or username to a canonical lower-case name. Used by speaker linking (`speaker_link`) and by the goal engine (who is a person, who a request came from). If it changes, the request index is rebuilt. | `wmtm/goals/requests.py:66` `wmtm/goals/requests.py:78` |
| `name_resolve` | `WMTM_NAME_RESOLVE` | bool | `true` | P3 Deviation 6 (on by default since P4): before the parse gate, rewrite parser-1f1a7a6f named witnesses `(Name sk_x "label")` to deterministic symbols (`slug(label)`, as in semparse-hitl emit.py; two bearers of one label in a note get note-scoped `slug_k__i_<note>`). Unnamed witnesses are unchanged. Per-item report in the snapshot key `name_resolve`. | `wmtm/name_resolve.py:1` `wmtm/pc_shadow.py:258` |
| `speaker_self` | `WMTM_SPEAKER_SELF` | str | `''` | The bot's own canonical name. With speaker linking, I/me/my in notes become this name, and the goal engine uses it as its own name. | `wmtm/goals/requests.py:66` `wmtm/goals/requests.py:78` |
| `goalchainer` | `WMTM_GOALCHAINER` | bool | `false` | Track R: GoalChainer phase 1 (log only; wmtm/goals).  Runs inside the PeTTaChainer shadow worker, after its canary; writes &lt;runtime_dir&gt;/goalchainer/proposals.jsonl only.  Nothing reaches the prompt, no action is taken. | `wmtm/workers/pc_shadow.py:185` `wmtm/goals/engine.py:437` |
| `goalchainer_src` | `WMTM_GOALCHAINER_SRC` | str | `''` | Directory appended to `sys.path` before importing `goal_chainer.deontic` for norm resolution. Empty: nothing is added, but the import is still attempted from the existing `sys.path`. Only if the import fails is the built-in local resolver used (result cached per value). Relative path resolves against the vendor root. | `wmtm/goals/legitimacy.py:41` |
| `goal_weights` | `WMTM_GOAL_WEIGHTS` | str | `'1,1'` | w_unc, w_comp | `wmtm/goals/engine.py:49` |
| `goal_targets` | `WMTM_GOAL_TARGETS` | str | `'0.8,0.8'` | target level per need (1 = nothing open) | `wmtm/goals/engine.py:50` |
| `goal_scale` | `WMTM_GOAL_SCALE` | float | `1.0` | load at which level = 0.5 | `wmtm/goals/engine.py:51` |
| `goal_age_cap_d` | `WMTM_GOAL_AGE_CAP_D` | float | `7.0` | Goal engine: the age in days at which the age weight of a need signal or candidate action stops growing. | `wmtm/goals/engine.py:52` |
| `goal_max_proposals` | `WMTM_GOAL_MAX_PROPOSALS` | int | `5` | per run | `wmtm/goals/engine.py:52` |
| `goal_min_score` | `WMTM_GOAL_MIN_SCORE` | float | `0.05` | Goal engine: a candidate scoring below this gets status `weak` instead of `proposed`. | `wmtm/goals/engine.py:53` |
| `goal_repeat_s` | `WMTM_GOAL_REPEAT_S` | float | `21600.0` | same proposal not re-logged within 6 h | `wmtm/goals/engine.py:53` |
| `goal_remind_after_s` | `WMTM_GOAL_REMIND_AFTER_S` | float | `86400.0` | RemindPending only after 1 d w/o reply | `wmtm/goals/engine.py:56` |
| `goal_reask_s` | `WMTM_GOAL_REASK_S` | float | `259200.0` | same person+topic not re-proposed within 3 d | `wmtm/goals/engine.py:57` `wmtm/goal_prompt.py:218` |
| `goal_budget_s` | `WMTM_GOAL_BUDGET_S` | float | `90.0` | wall-clock cap per goal run (SIGALRM; v0.7: 10 -&gt; 90 for v2) | `wmtm/goals/engine.py:447` |
| `goal_engine` | `WMTM_GOAL_ENGINE` | str | `'v2'` | v0.7: GoalChainer v2 core (wmtm/goals/v2.py), run as a separate process in its own environment (deploy-time path in the flags file; GPL-3.0 code is never imported into WMTM's process).  goal_engine "native" = the v0.6 scoring core (rollback switch, kept for one release).  Without goal_v2_python a v2 run logs v2_unconfigured. v2 \| native | `wmtm/goals/engine.py:30` |
| `goal_v2_python` | `WMTM_GOAL_V2_PYTHON` | str | `''` | Absolute path of the interpreter (`<v2 env>/bin/python`) that runs the GoalChainer v2 runner as a separate process. Empty or missing file: v2 runs fail with `v2_unconfigured`. Usually set in the deploy-time flags file; the env var works too. | `wmtm/goals/v2.py:227` |
| `goal_v2_runner` | `WMTM_GOAL_V2_RUNNER` | str | `''` | dev/test override of wmtm/goals/v2_runner.py | `wmtm/goals/v2.py:228` |
| `goal_v2_release` | `WMTM_GOAL_V2_RELEASE` | str | `''` | release tag of the runtime (recorded per run) | `wmtm/goals/engine.py:36` |
| `goal_v2_timeout_s` | `WMTM_GOAL_V2_TIMEOUT_S` | float | `60.0` | hard kill of the runner process group | `wmtm/goals/v2.py:231` |
| `goal_v2_mem_mb` | `WMTM_GOAL_V2_MEM_MB` | int | `1536` | runner address-space cap | `wmtm/goals/v2.py:239` |
| `goal_v2_inferences` | `WMTM_GOAL_V2_INFERENCES` | int | `50000000` | v2 inference budget per request | `wmtm/goals/v2.py:237` |
| `goal_prompt` | `WMTM_GOAL_PROMPT` | bool | `false` | Track S (phase b): "Goal suggestions (not instructions)" block on the user path, from goalchainer/latest.json. | `wmtm/goal_prompt.py:159` `wmtm/goal_prompt.py:232` |
| `goal_prompt_max_age_s` | `WMTM_GOAL_PROMPT_MAX_AGE_S` | float | `900.0` | only runs &lt;= 15 min old | `wmtm/goal_prompt.py:176` |
| `goal_prompt_max_lines` | `WMTM_GOAL_PROMPT_MAX_LINES` | int | `3` | hard cap 3 in wmtm/goal_prompt.py | `wmtm/goal_prompt.py:238` |
| `goal_requests_dir` | `WMTM_GOAL_REQUESTS_DIR` | str | `''` | v0.6: request history for the "addressee replied" check: the channel's completed request files (read-only; deploy-time path in the flags file, relative = against state_dir; "" = no history).  Indexed in &lt;runtime_dir&gt;/goalchainer/requests_index.json (digests only, no raw text); see wmtm/goals/requests.py. Relative path resolves against the state_dir. | `wmtm/goals/requests.py:105` `wmtm/goals/engine.py:586` |
| `goal_requests_days` | `WMTM_GOAL_REQUESTS_DAYS` | float | `14.0` | Goal engine: the minimum look-back in days for request/reply files. It widens to the age of the oldest open item + 1 day, capped at `goal_history_max_days`. | `wmtm/goals/requests.py:92` `wmtm/goals/requests.py:113` |
| `goal_requests_max` | `WMTM_GOAL_REQUESTS_MAX` | int | `500` | Goal engine: the most request files read (newest first). | `wmtm/goals/requests.py:115` |
| `goal_history_max_days` | `WMTM_GOAL_HISTORY_MAX_DAYS` | float | `45.0` | v0.7.0rc2 (Track V): closure, age cap and paraphrase dedupe (see docs/RUNTIME.md "Goal engine"). The request window grows with the age of the oldest active item (goal_requests_days is the minimum), up to goal_history_max_days; the journal closure index (digests only) covers the same span. | `wmtm/goals/requests.py:93` `wmtm/goals/requests.py:114` |
| `goal_close_unattributed` | `WMTM_GOAL_CLOSE_UNATTRIBUTED` | bool | `true` | sender-less group replies may close | `wmtm/goals/requests.py:159` `wmtm/goals/engine.py:63` |
| `goal_journal_closure` | `WMTM_GOAL_JOURNAL_CLOSURE` | bool | `true` | later journal notes may close items | `wmtm/goals/engine.py:590` `wmtm/goals/notes.py:81` |
| `goal_journal_path` | `WMTM_GOAL_JOURNAL_PATH` | str | `''` | Journal file the goal engine reads notes from (for journal closure). "" = &lt;state_dir&gt;/_journal/journal.metta. Relative path resolves against the state_dir. | `wmtm/goals/notes.py:36` |
| `goal_max_item_age_days` | `WMTM_GOAL_MAX_ITEM_AGE_DAYS` | float | `7.0` | no message about older items | `wmtm/goals/engine.py:60` |
| `goal_topic_overlap` | `WMTM_GOAL_TOPIC_OVERLAP` | float | `0.4` | topic-cluster term overlap threshold | `wmtm/goals/engine.py:59` `wmtm/goals/engine.py:470` |
| `goal_feed_store` | `WMTM_GOAL_FEED_STORE` | bool | `false` | g01b: feed the goal engine bounded open items (explicit need-marker sentence, not already in the recalled top-K) from the source set by `goal_feed_source` (default `journal`: need-marker journal notes; `store`: store items the worker reads and passes in; the engine never opens the store). | `wmtm/workers/pc_shadow.py:233` `wmtm/goals/engine.py:592` |
| `goal_feed_n` | `WMTM_GOAL_FEED_N` | int | `12` | g01b: cap on items fed to the goal engine (newest first, age-bounded by goal_max_item_age_days). | `wmtm/goals/engine.py:600` |
| `goal_feed_source` | `WMTM_GOAL_FEED_SOURCE` | str | `journal` | g01b rev1: where the fed items come from: `journal` (need-marker notes, read-only), `store` (items the worker passes in), or `both`. | `wmtm/goals/engine.py:627` `wmtm/goals/notes.py:166` |
| `goal_plan_markers` | `WMTM_GOAL_PLAN_MARKERS` | bool | `false` | g01c: the bot's own plan / wait / decision wording ("Next:", "On resume:", "After X:", "Waiting for", "Fix options:") counts as an open self item (needs.PLAN_MARKERS; MARKERS unchanged). | `wmtm/goals/needs.py` |
| `goal_closure_taskid` | `WMTM_GOAL_CLOSURE_TASKID` | bool | `false` | g01c: an open item naming a hive task id closes when a later note on that task id reports a result/closure; a later self plan on it supersedes it. | `wmtm/goals/needs.py` |
| `reasoner_writeback` | `WMTM_REASONER_WRITEBACK` | bool | `false` | v0.4: write PeTTaChainer-admitted conclusions back to the long-term journal (derived_promotion)?  Off = they live in working memory only.  Python-PLN / tool-derived items are not affected. | `wmtm/orchestrator.py:340` |
| `active_writeback` | `WMTM_ACTIVE_WRITEBACK` | bool | `true` | t-2026-12-01-wmtm-writeback-once: when false, the cycle's active-set write-back (`WritebackManager.select_candidates`: recalled age >= 30 and utility >= 2.0, derived/asserted 15 / 1.5) writes nothing to the journal. True = as before, except that each id is now written at most once per item lifetime: the written ids are kept in the state file (snapshot key `writeback`), pruned to resident ids. | `wmtm/orchestrator.py` (`_do_writeback`) `wmtm/writeback.py` (`prune`, `to_dict`) |
| `reasoner_admit_on_automated` | `WMTM_REASONER_ADMIT_ON_AUTOMATED` | bool | `true` | v0.4 rc2: also admit PeTTaChainer conclusions on automated (fast-path) turns | `wmtm/context.py:514` |
| `admit_log_max_bytes` | `WMTM_ADMIT_LOG_MAX_BYTES` | int | `1000000` | &lt;shadow_dir&gt;/admit_log.jsonl (+ .1) | `wmtm/pc_admit.py:243` |
| `gate_on` | `WMTM_GATE` | bool | `true` | Track J parse-quality gate (wmtm/parse_gate.py); applies to PeTTaChainer conclusions only | `wmtm/parse_gate.py:62` |
| `gate_scoped_witness` | `WMTM_GATE_SCOPED_WITNESS` | bool | `true` | Parse gate (P4 rev3): a note-scoped parser witness `sk_<x>__i_<note>` is a real per-note entity and passes the placeholder rule; unscoped `sk_*` and pronoun-like words are still rejected. | `wmtm/parse_gate.py:94` |
| `gate_min_conf` | `WMTM_GATE_MIN_CONF` | float | `0.3` | Parse gate (when `gate_on`): a fact whose parse confidence is below this is rejected. | `wmtm/parse_gate.py:62` |
| `gate_broad_terms` | `WMTM_GATE_BROAD_TERMS` | str | `'thing,things,entity,entities,object,objects,something,anything,everything,stuff,item,items,concept,trivial,important,relevant,useful,ok,fine,good,bad'` | Parse gate: comma-separated broad or evaluative categories. An Inheritance/Member fact into one of these gets `gate_broad_action`. | `wmtm/parse_gate.py:63` |
| `gate_placeholder_terms` | `WMTM_GATE_PLACEHOLDERS` | str | `'it,this,that,they,them,thing,something,someone,somebody,x,y,z'` | Parse gate: comma-separated pronoun-like words. A fact whose subject is one of these, or an `sk_*` placeholder, is rejected. | `wmtm/parse_gate.py:63` |
| `gate_hedged_quantifiers` | `WMTM_GATE_HEDGED` | str | `'mostly,most,some,often,usually,sometimes,many,few,several,rarely,partly,generally,typically,maybe,probably'` | Parse gate: comma-separated quantifiers that are not universal (e.g. mostly, some). A fact carrying one gets `gate_hedged_action`. | `wmtm/parse_gate.py:64` |
| `gate_negative_quantifiers` | `WMTM_GATE_NEGATIVE` | str | `'no,none,nothing,never,not,nobody,neither'` | Parse gate: comma-separated negative quantifiers (e.g. no, none). A fact carrying one is rejected. | `wmtm/parse_gate.py:64` |
| `gate_broad_action` | `WMTM_GATE_BROAD_ACTION` | str | `'reject'` | reject \| discount \| keep | `wmtm/parse_gate.py:65` |
| `gate_hedged_action` | `WMTM_GATE_HEDGED_ACTION` | str | `'reject'` | reject \| discount \| keep | `wmtm/parse_gate.py:65` |
| `gate_discount` | `WMTM_GATE_DISCOUNT` | float | `0.5` | strength factor for discount | `wmtm/parse_gate.py:67` |
| `gate_identifier_action` | `WMTM_GATE_IDENTIFIER_ACTION` | str | `'reject'` | reject \| discount \| keep (Track M) | `wmtm/parse_gate.py:66` |
| `gate_identifier_bad_categories` | `WMTM_GATE_IDENTIFIER_BAD` | str | `'branch,dir,directory,folder,path,file,repo,repository,worktree,tree,remote,fork'` | an id subject may not be typed as these (also *_&lt;term&gt;) | `wmtm/parse_gate.py:66` |
| `gate_max_per_fact` | `WMTM_GATE_MAX_PER_FACT` | int | `3` | admitted conclusions per KB fact per cycle; 0 = no cap | `wmtm/parse_gate.py:68` |
| `gate_review_min` | `WMTM_GATE_REVIEW_MIN` | int | `3` | log facts behind &gt;= N proved conclusions | `wmtm/parse_gate.py:68` |
| `parse_cap_per_hour` | `WMTM_SEMPARSE_PER_HOUR` | int | `20` | The most parse attempts in any rolling hour (cost cap). Negative values are clamped to 0, which stops parsing. | `wmtm/runtime_config.py:268` `wmtm/parse_cache.py:49` |
| `parse_role` | `WMTM_PARSE_ROLE` | str | `'task'` | Which fixed parse share this caller's gateway calls count against: `task` (default; every hive task and tool) or `live` (the live feed; its deploy-time flags must say `live`). Anything else falls back to `task`. | `wmtm/parse_budget.py` |
| `parse_share_live_per_hour` | `WMTM_PARSE_SHARE_LIVE` | int | `10` | Live share: gateway parse calls per rolling hour for the live feed, counted across its base, ctx1 and spk1 parse logs and its share ledger together. | `wmtm/parse_budget.py` |
| `parse_share_tasks_per_hour` | `WMTM_PARSE_SHARE_TASKS` | int | `10` | Task share: gateway parse calls per rolling hour for all hive tasks together, counted across the host-wide task ledger and every registered task log (task caches, measure_parse runs). | `wmtm/parse_budget.py` |
| `parse_share_max_wait_s` | `WMTM_PARSE_SHARE_MAX_WAIT` | float | `3600.0` | Longest wait for room in a full share when the caller waits (measure_parse default); then it stops with a parse share full status. | `wmtm/parse_budget.py` |
| `parse_live_dir` | `WMTM_PARSE_LIVE_DIR` | str | `''` | The live feed's semparse_dir. Read-only for tasks (host_status reads it); a task cache or log inside it is refused. Relative paths resolve against state_dir. | `wmtm/parse_budget.py` |
| `parse_budget_dir` | `WMTM_PARSE_BUDGET_DIR` | str | `'~/.wmtm/parse_budget'` | Host-wide task share: tasks/ledger.jsonl (one row per gateway call) and tasks/logs.d/ (registry of counted task logs). | `wmtm/parse_budget.py` |
| `semparse_preamble` | `WMTM_SEMPARSE_PREAMBLE` | bool | `true` | Track M: prepend semparse_preamble.PREAMBLE to the (pinned, unedited) prompt | `wmtm/workers/semparse_feed.py:84` `wmtm/workers/semparse_feed.py:95` |
| `parse_max_chars` | `WMTM_SEMPARSE_MAX_CHARS` | int | `1500` | Items longer than this are skipped, not truncated, by the parse queue. | `wmtm/parse_cache.py:50` |
| `parse_max_attempts` | `WMTM_SEMPARSE_MAX_ATTEMPTS` | int | `2` | Attempts per item before it is cached as failed. Only `llm_error` is retried. In `semparse_mode=sentence` it is the attempts per sentence, capped at 2. | `wmtm/parse_cache.py:51` |
| `semparse_sentence_cap` | `WMTM_SEMPARSE_SENTENCE_CAP` | int | `0` | t-2026-11-15-wmtm-sentence-feed: in `semparse_mode=sentence`, parse at most this many sentences per note (the first ones; the note then counts as complete with those sentences). `0` = no cap. A cost limit; recorded per note in `sent1/cache.jsonl` (`capped`, `sentences_total`). | `wmtm/semparse_sentence.py` |
| `shadow_k` | `WMTM_PC_SHADOW_K` | int | `200` | How many top active-set items go to the shadow worker and to the parse feed. | `wmtm/parse_cache.py:341` `wmtm/parse_cache.py:371` |
| `shadow_max_goals` | `WMTM_PC_SHADOW_MAX_GOALS` | int | `60` | The most goals the shadow worker queries in one run. | `wmtm/pc_shadow.py:249` |
| `shadow_full_kb` | `WMTM_PC_SHADOW_FULL_KB` | bool | `false` | True: each item's whole parsed KB goes into PeTTa. False: only the binary facts the goals are built from, which is much faster. | `wmtm/pc_shadow.py:273` |
| `shadow_load_order` | `WMTM_PC_SHADOW_LOAD_ORDER` | str | `legacy` | master-adopt-v2: `legacy` keeps the old shadow KB load (arm A). `master` declares the positive-only predicates first, then loads the seeded parser master rules from `shadow_sph_templates`, then the atoms (arm B). The worker also accepts a spec with `load_order=master_ops` (ops from `wmtm/master_loader.plan`), but `build_snapshot` does not build that spec yet. | `wmtm/pc_shadow.py:462` `wmtm/workers/pc_shadow.py:59` |
| `shadow_sph_templates` | `WMTM_PC_SHADOW_SPH_TEMPLATES` | str | `""` | master-adopt-v2: path to a semantic-parsing-hitl templates dir (needs `tmpl/lower.py` and `generated/seeded_rules.pettachainer-master.metta`). Required when `shadow_load_order=master`; empty with `master` raises an error. | `wmtm/pc_shadow.py:464` |
| `shadow_master_parsed` | `WMTM_PC_SHADOW_MASTER_PARSED` | str | `""` | t-2026-11-15-wmtm-master-shadow-wiring: cached sentence-mode `parsed.jsonl` read when `shadow_load_order=master_ops`. build_snapshot then builds the master_ops spec itself (blocks.walk per note -> master_loader.plan -> rule_goals). It reads the cache only and makes no parse calls; a note without a complete cached parse is counted in `master_notes` and skipped. |
| `shadow_extra_rules` | `WMTM_PC_SHADOW_EXTRA_RULES` | bool | `false` | t-2026-11-17-wmtm-extra-rules-v2: with `shadow_load_order=master_ops`, also load `wmtm/rules/extra_rules.pettachainer-master.metta` (4 rules: supersedes -> not current, contradicts -> not valid, each for the Patient and Theme frames) right after the seeded master rules, and build goals from them. An extra rule's goal is kept only when all its bindings come from one note (named individuals carry no note suffix); seeded rules' goals are the same with the flag on or off. Off: spec (including `master_meta`) and goals byte-identical to the build without the key. | `wmtm/master_loader.py` `wmtm/pc_shadow.py` |
| `shadow_note_impl_goals` | `WMTM_PC_SHADOW_NOTE_IMPL_GOALS` | bool | `false` | t-2026-11-17-wmtm-steps-3-5 (carried over from t-2026-11-17-wmtm-note-implication-goals-v2): with `shadow_load_order=master_ops`, also ask the conclusions of note-stated Implication/BiImplication atoms whose premises hold within the same note (cross-note bindings dropped). |
| `shadow_note_impl_premise` | `WMTM_PC_SHADOW_NOTE_IMPL_PREMISE` | bool | `false` | t-2026-11-17-wmtm-impl-premise-proving step 1: with `shadow_load_order=master_ops`, when a note implication's premise is not stated literally, also ask its conclusion instantiated for candidate entities of the same note (entity args of that note's own statements, scored by shared premise constants, score 0 excluded); PeTTaChainer proves the premise. Never binds across notes. |
| `shadow_note_impl_cands` | `WMTM_PC_SHADOW_NOTE_IMPL_CANDS` | int | `8` | t-2026-11-17-wmtm-impl-premise-proving: candidate cap per implication direction for `shadow_note_impl_premise` (highest score first, ties by first appearance; the rest counted as `capped`). |
| `shadow_label_replace` | `WMTM_PC_SHADOW_LABEL_REPLACE` | bool | `false` | t-2026-11-17-wmtm-steps-3-5 step 4 (sph Man Hin 2026-11-17): with `shadow_load_order=master_ops`, a statement re-issued under a repeated label within one note (blocks `revision-needed`) replaces the earlier one in `plan()`; `master_meta.label_replaced` counts replacements. Off: `plan()` output is unchanged. |
| `improvise_shadow` | `WMTM_IMPROVISE_SHADOW` | bool | `false` | t-2026-12-09-wmtm-improvise-shadow: enables the separate worker `python -m wmtm.workers.improvise_shadow`. It re-parses notes the live sentence feed has finished (`<semparse_dir>/sent1/parsed.jsonl`, read-only) with the parser's `--mode improvise`, one doc at a time in sentence order, into its own store. Every call is reserved in the task share. The live parsed.jsonl, cache and share are never written. |
| `improvise_shadow_dir` | `WMTM_IMPROVISE_SHADOW_DIR` | str | `""` | t-2026-12-09-wmtm-improvise-shadow: the improvise shadow's store (empty = `<runtime_dir>/improvise_shadow`). A store inside `semparse_dir` or `parse_live_dir` is refused. |
| `shadow_reference_time` | `WMTM_PC_SHADOW_REFERENCE_TIME` | bool | `false` | t-2026-11-17-wmtm-steps-3-5 step 5: with `shadow_load_order=master_ops`, each note's date (origin_timestamp, else created_at, UTC `YYYY-MM-DDTHH:MM`) is passed to `tmpl.blocks.block_records` as `reference_time`, so a parse that references `@now` gets calendar fields on its anchor. Emit-time only: not in the parser prompt, no re-parse. `master_meta.reference_times` counts dated notes. |
| `shadow_rules` | `WMTM_PC_SHADOW_RULES` | bool | `true` | True: the parser's Implication rules go into the shadow KB as well (P4; Equivalence is dropped, PeTTaChainer bdae8d7e rejects it). A narrowed class `(Narrow c R)` is named by a deterministic symbol plus a defining rule, in facts and rules alike. This is the design (Track P README 8cf5006), not a stopgap. | `wmtm/pc_shadow.py:359` |
| `shadow_nwdef` | `WMTM_PC_SHADOW_NWDEF` | bool | `true` | With `shadow_rules`, also add the `nwdef_*` defining rules for narrowed classes (the F7 design: symbol plus defining rule). False leaves only those defining rules out. On the P4 A/B notes, 11 of the 12 direct parser-rule answers then keep c=0.7 instead of the c≈0.20 the upstream R2 inversion gives them; not all: `acl_d` comes back at c=0.04 through a `specializes` proof (upstream R9 repro, `upstream/pettachainer/`). `pc_admit` counts direct parser-implication proofs (`(by i_<note>__<id>_implication ...)`) as derivations. | `wmtm/runtime_config.py:134` `wmtm/pc_shadow.py:162` `wmtm/pc_shadow.py:444` |
| `shadow_normalise` | `WMTM_PC_SHADOW_NORMALISE` | bool | `true` | t-2026-11-10: run `wmtm/parse_normalise.py` on cached parses before the KB build. It names Narrow classes in any position (symbol plus `nwdef` head-noun rule), rewrites legacy Premises/Conclusions rules to And form, passes flat Inheritance through, and counts every other shape (by shape and note id) in the spec's `normalise` report. It never bridges GroupOf to PartOf, never reads a modifier as a property, and never builds Inheritance from witnesses. False skips the layer. | `wmtm/pc_shadow.py:446` |
| `shadow_scoped_witness_goals` | `WMTM_PC_SHADOW_SCOPED_WITNESS_GOALS` | bool | `true` | P4 rev3: goals about note-scoped parser witnesses `sk_<x>__i_<note>` are kept (they are real per-note entities). Unscoped `sk_*` goals still follow `shadow_skolem_goals`. | `wmtm/pc_shadow.py:166` |
| `shadow_skolem_goals` | `WMTM_PC_SHADOW_SKOLEM_GOALS` | bool | `false` | True keeps goals about parser placeholder entities (`sk_*`). By default they are dropped. | `wmtm/pc_shadow.py:249` |
| `shadow_goal_rank` | `WMTM_PC_SHADOW_GOAL_RANK` | bool | `true` | Track N: Design A ranked goal pool (off = Track M 2-step goals) | `wmtm/pc_shadow.py:282` |
| `shadow_max_hops` | `WMTM_PC_SHADOW_MAX_HOPS` | int | `3` | Track N: longest chain in the pool (derivation steps) | `wmtm/pc_shadow.py:291` |
| `shadow_induction` | `WMTM_PC_SHADOW_INDUCTION` | bool | `False` | t-2026-11-11: propose (Inheritance A B) goals from shared Member instances | `wmtm/pc_shadow.py:540` |
| `shadow_induction_min` | `WMTM_PC_SHADOW_INDUCTION_MIN` | int | `3` | t-2026-11-11: min shared instances for an induction goal | `wmtm/pc_shadow.py:541` |
| `class_links` | `WMTM_CLASS_LINKS` | bool | `False` | t-2026-11-24-wmtm-p01-class-links: shadow pass adding parse-supported class links (generic is-a, narrowed subset, member link), each traced to parse unit ids | `wmtm/class_links.py` |
| `shadow_chain_k` | `WMTM_PC_SHADOW_CHAIN_K` | int | `0` | t-2026-11-24-wmtm-r02-chaining: with `shadow_load_order=master_ops`, goal generation chains up to k steps (rule conclusions used as premises, plus Member/Inheritance class-link rules); a chained combination whose premises belong to more than one note is refused unless a premise is shared; 0/1 = off | `wmtm/master_loader.py` (`chain_goals`) |
| `shadow_chain_max_per_note` | `WMTM_PC_SHADOW_CHAIN_MAX_PER_NOTE` | int | `30` | t-2026-11-24-wmtm-r02-chaining: cap on new chained goals per note (excess counted as `capped`) | `wmtm/master_loader.py` |
| `shadow_chain_budget_s` | `WMTM_PC_SHADOW_CHAIN_BUDGET` | float | `10.0` | t-2026-11-24-wmtm-r02-chaining: wall budget in seconds for chaining steps 2..k (hit counted as `budget_hit`) | `wmtm/master_loader.py` |
| `shadow_chain_no_coref` | `WMTM_PC_SHADOW_CHAIN_NO_COREF` | bool | `false` | t-2026-11-24-wmtm-r02-chaining: chained steps (>=2) never apply rules that read Coref (gate against carrying parser coref errors) | `wmtm/master_loader.py` |
| `shadow_question_goals` | `WMTM_PC_SHADOW_QUESTION_GOALS` | bool | `False` | t-2026-11-24-wmtm-p05-questions-goals (P-05): with `shadow_load_order=master_ops`, each parsed question (sph `question` family, `tmpl.lower.question`) becomes PeTTaChainer goals (rule id `question`); an answer is admitted only when proved. Off: spec byte-identical. | `wmtm/master_loader.py` `wmtm/pc_shadow.py` |
| `reasoner_conf_floor` | `WMTM_REASONER_CONF_FLOOR` | float | `0.0` | t-2026-11-24-wmtm-p05-questions-goals (R-10): admission drops conclusions whose engine confidence is below this (counted as `below_floor`); 0 = off | `wmtm/pc_admit.py` |
| `class_links_identity` | `WMTM_CLASS_LINKS_IDENTITY` | bool | `False` | t-2026-11-26-wmtm-p01a: R4 identity_member in the class_links pass: a stated (Same x y) carries the stated classes of one individual to the other (no coreference guessing, no chaining); needs `class_links` on | `wmtm/class_links.py` |
| `shadow_min_hops` | `WMTM_PC_SHADOW_MIN_HOPS` | int | `1` | Track N: only ask goals needing &gt;= N steps | `wmtm/pc_shadow.py:292` |
| `shadow_goal_weights` | `WMTM_PC_SHADOW_GOAL_WEIGHTS` | str | `'2,1,1,0.5'` | Track N: w_req,w_depth,w_info,w_sti | `wmtm/pc_shadow.py:293` |
| `shadow_timeout_s` | `WMTM_PC_SHADOW_TIMEOUT` | float | `2.0` | Shadow worker: timeout in seconds for each PeTTa query, including the canary and negative-control queries. The worker's `--timeout` option overrides it. | `wmtm/workers/pc_shadow.py:34` |
| `shadow_budget_s` | `WMTM_PC_SHADOW_BUDGET` | float | `20.0` | Shadow worker: total seconds for all goal queries in one run. Goals still waiting when it runs out are skipped. | `wmtm/workers/pc_shadow.py:35` |
| `shadow_kb_cache` | `WMTM_PC_SHADOW_KB_CACHE` | bool | `False` | Shadow worker: reuse a warmed PeTTaChainer base (note-free master_ops prefix) across cycles via a fork-server (`wmtm/workers/pc_kbcache.py`), keyed by a hash of every base input; a key mismatch rebuilds it. Off = fresh child per cycle. | `wmtm/workers/pc_shadow.py` |
| `shadow_kb_cache_idle_s` | `WMTM_PC_SHADOW_KB_CACHE_IDLE` | float | `3600.0` | Shadow worker: the KB-cache server exits after this many seconds without a request. | `wmtm/workers/pc_kbcache.py` |
| `shadow_kb_note_image` | `WMTM_PC_SHADOW_KB_NOTE_IMAGE` | bool | `False` | t-2026-12-02-wmtm-prequery-note-diff-v2: with `shadow_kb_cache` on, fork a cycle from a warmed note image holding stable expensive note groups (an exact ordered prefix of the cycle's note groups), then append the rest; a stale image is refused and the base is used. Off = base image only. | `wmtm/workers/pc_kbcache.py` |
| `shadow_kb_note_image_min_s` | `WMTM_PC_SHADOW_KB_NOTE_IMAGE_MIN_S` | float | `0.2` | A note group goes into a note image if its measured load time is at least this many seconds. | `wmtm/workers/pc_kbcache.py` |
| `shadow_kb_note_image_pool` | `WMTM_PC_SHADOW_KB_NOTE_IMAGE_POOL` | int | `2` | At most this many note images are kept alive; the oldest is evicted. | `wmtm/workers/pc_kbcache.py` |
| `shadow_kb_note_image_fracs` | `WMTM_PC_SHADOW_KB_NOTE_IMAGE_FRACS` | str | `''` | t-2026-12-02-wmtm-prequery-stable-order: with `shadow_kb_note_image` on, warm note images at these prefix lengths, given as shares of the cycle's note groups (e.g. `"0.5,1"`); with `shadow_note_stable_order` on, an image that is no longer a prefix is stopped. Set `shadow_kb_note_image_pool` to at least the number of shares. `""` = one image up to the last expensive group (unchanged). | `wmtm/workers/pc_kbcache.py` |
| `shadow_note_stable_order` | `WMTM_PC_SHADOW_NOTE_STABLE_ORDER` | bool | `False` | t-2026-12-02-wmtm-prequery-stable-order: master_ops notes keep last cycle's order and new notes are appended (state file `note_order.json` in the shadow out dir); note groups never span two notes. Goal answers are unchanged. Off = parse-cache order. | `wmtm/workers/pc_shadow.py` |
| `shadow_steps` | `WMTM_PC_SHADOW_STEPS` | int | `30` | Shadow worker: PeTTa step limit for each query. | `wmtm/workers/pc_shadow.py:33` |
| `shadow_warm_timeout_s` | `WMTM_PC_SHADOW_WARM_TIMEOUT` | float | `120.0` | F1 §11: warm-up limit of the inner PeTTaChainer child (was a fixed 60 s); measured on pop-os at worker priority: idle max 3.4 s, 8-spinner load max 54.4 s | `wmtm/runtime_config.py:147` |
| `shadow_min_interval_s` | `WMTM_PC_SHADOW_MIN_INTERVAL` | float | `300.0` | The fewest seconds between two shadow-worker launches. 0 means no limit. | `wmtm/pc_shadow.py:341` |
| `forget_one_rule` | `WMTM_FORGET_ONE_RULE` | bool | `true` | F1 §9: every path (cycle, user-turn stale cleanup, automated fast path) records its evictions in the forgetting log; off = the 83ea611 behaviour (replay harness only) | `wmtm/runtime_config.py:146` |
| `bounded_stimulus` | `WMTM_BOUNDED_STIMULUS` | bool | `false` | M-12: when true, the user-turn relevance stimulus gives the best-matching resident a fixed `stimulus_max` (others in proportion to their score) instead of (top resident STI + 1), which fed STI back into itself (~x1.48 per turn live), and saved attention above `attention_rescale_limit` is rescaled once into range. Off = the pre-M-12 stimulus. | `wmtm/context.py` `wmtm/api.py` |
| `stimulus_max` | `WMTM_STIMULUS_MAX` | float | `10.0` | M-12: boost of the best-matching resident (design s7.1a/s10 `sti_boost_on_use`). Non-positive = old scale. Read only when `bounded_stimulus` is true. | `wmtm/context.py` |
| `attention_rescale_limit` | `WMTM_ATTENTION_RESCALE_LIMIT` | float | `1000.0` | M-12: a tier (STI, ATI, LTI) whose resident max exceeds this is multiplied by `stimulus_max`/max on every resident (order kept). Read only when `bounded_stimulus` is true. | `wmtm/context.py` |
| `wm_turnover` | `WMTM_WM_TURNOVER` | bool | `false` | F4 (t-2026-12-21-omega-collapse-wmtm-turnover): when true, a displayed item is not counted as used (no `record_use`/`_reinforce`), re-admitting a resident only lifts its STI to the admit value, the messages journalled since the agent's last turn are admitted, newest first, up to `capacity * wm_turnover_share` of them and outside the recall budget, the newest `capacity * wm_turnover_share` messages are never the capacity victim and pay no relevance rent, new and recalled items enter at `stimulus_max` whatever the residents' STI, every new message is a recall cue, matched sentence by sentence (tf-idf cosine) and by embedding, items already held can be recalled again, a recalled item is kept for `(capacity - kept) // recall_budget` turns (`kept` = `capacity * wm_turnover_share`) and is shown by strength of match within `wm_turnover_show_share` of the lines, notes WMTM wrote back itself do not count as messages, multi-line notes keep their text, and capacity evictions are written to the forget log. False = previous behaviour. | `wmtm/api.py`, `wmtm/store.py`, `wmtm/recall_bridge.py`, `wmtm/context.py` |
| `wm_turnover_share` | `WMTM_WM_TURNOVER_SHARE` | float | `0.5` | Part of capacity kept for the newest messages: the newest `capacity * share` messages are never the capacity victim and pay no rent. Read only when `wm_turnover` is true. | `wmtm/api.py` |
| `wm_turnover_show_share` | `WMTM_WM_TURNOVER_SHOW_SHARE` | float | `0.5` | Part of the shown lines kept for recently recalled items; lines one side cannot fill go to the other. Read only when `wm_turnover` is true. | `wmtm/context.py` |
| `composite_eviction` | `WMTM_COMPOSITE_EVICTION` | bool | `false` | M-05: when true, both capacity paths (store admit overflow, forgetting policy over capacity) evict the lowest design s7.1c composite (`eviction.composite_score`), and the forgetting policy applies the s7.1b age review (at max age: keep and reset age if utility > `eviction_min_utility`, else evict). Off = the pre-M-05 rules (admit: lowest STI; policy: lowest utility). | `wmtm/eviction.py:40` `wmtm/store.py:135` `wmtm/forgetting.py:54` |
| `eviction_weights` | `WMTM_EVICTION_WEIGHTS` | str | `'0.4,0.4,0.2'` | M-05: STI, utility and LTI weights of the composite (s7.1c); malformed values fall back to the default. Read only when `composite_eviction` is true. | `wmtm/eviction.py:19` |
| `derived_eviction_penalty` | `WMTM_DERIVED_EVICTION_PENALTY` | float | `1.5` | M-05: a derived item's composite is divided by this (s7.1c, s10). Non-positive falls back to 1.5. Read only when `composite_eviction` is true. | `wmtm/eviction.py:49` |
| `eviction_min_utility` | `WMTM_EVICTION_MIN_UTILITY` | float | `2.0` | M-05: s7.1b age review threshold (s10 min_utility). Read only when `composite_eviction` is true. | `wmtm/eviction.py:53` |
| `eviction_grace_cycles` | `WMTM_EVICTION_GRACE_CYCLES` | int | `2` | S2X-3: in the composite capacity ranking, an item that has survived fewer than this many cycles is ranked after every item past its grace (its utility 0 is not yet evidence); ties go to the longest survivor. 0 = off. Read only when `composite_eviction` is true. | `wmtm/eviction.py:17` |
| `derived_grace_cycles` | `WMTM_DERIVED_GRACE_CYCLES` | int | `0` | t-2026-12-09-wmtm-derived-grace: a derived (reasoner) item is exempt from every eviction path for its first N turns: STI floor (store tick), forgetting policy (below-STI, age review, wall-clock), stale cleanup; in the composite capacity ranking it gets grace max(this, `eviction_grace_cycles`). 0 = off. Read only when `composite_eviction` is on. | `wmtm/eviction.py` (`in_derived_grace`), `wmtm/store.py`, `wmtm/forgetting.py`, `wmtm/context.py` |
| `derived_start_utility` | `WMTM_DERIVED_START_UTILITY` | float | `0.0` | t-2026-12-09-wmtm-derived-grace: utility credit given to a new derived item at admission (added to its utility score; misses and age erode it like any score). 0 = off (derived items start at utility 0). Read only when `composite_eviction` is on. | `wmtm/orchestrator.py:413` |
| `usefulness_signal` | `WMTM_USEFULNESS_SIGNAL` | bool | `false` | M-02: when true, utility measures use, not display. Displayed items get `shown_count` (weight `utility_display_weight`) instead of `record_use`; use is the reply echo (`check_response_feedback`) and being reasoned from (`record_inferred_from`). A miss is counted only for items relevant this tick (shown since the last user turn, or matched by recall) and not used. The score adds recency decay (`utility_half_life`) and an age term (`utility_age_penalty`). Off = the pre-M-02 rules (every displayed item gets a use; every unused active item a miss). | `wmtm/utility.py:41` `wmtm/orchestrator.py:546` `wmtm/api.py:275` `wmtm/api.py:397` `wmtm/context.py` (check_response_feedback) |
| `utility_display_weight` | `WMTM_UTILITY_DISPLAY_WEIGHT` | float | `0.0` | M-02: utility per display (`shown_count`). Default 0: display is not use (open decision). Read only when `usefulness_signal` is true. | `wmtm/utility.py:52` `wmtm/utility.py:88` |
| `utility_half_life` | `WMTM_UTILITY_HALF_LIFE` | float | `20.0` | M-02: half-life in ticks of a use's (and an inference's) weight, on `current_tick - last_use_tick`. Non-positive falls back to 20. Read only when `usefulness_signal` is true. | `wmtm/utility.py:50` |
| `utility_age_penalty` | `WMTM_UTILITY_AGE_PENALTY` | float | `0.02` | M-02: utility subtracted per tick alive (design s3.5 age term); negative = 0. Read only when `usefulness_signal` is true. | `wmtm/utility.py:54` |
| `eviction_writeback` | `WMTM_EVICTION_WRITEBACK` | bool | `false` | M-03 (ii) + M-11 (design s7.2, s10): when true, write back and promote at eviction. Every item leaving WMTM (forget_phase: STI floor and ForgettingPolicy; capacity overflow, `drain_pending_evicted`; stale cleanup) goes through the writeback selector: derived/asserted items are promoted (DerivedBelief) at age >= `promotion_min_age` and utility >= `promotion_min_utility`, recalled items written back (EnrichmentNote) at age >= `writeback_min_age` and utility >= `writeback_min_utility`. PeTTaChainer conclusions are judged by the same thresholds (`reasoner_writeback` is not read). Decisions are queued and written by the next full cycle's writeback step; the written ids and the queue persist in the snapshot (key `writeback`), so each id is written once across restarts. The active-set scan is not run. Off = the pre-M-03 writeback (active-set scan by age, 30/2.0 and derived 15/1.5, PeTTaChainer items only with `reasoner_writeback`). | `wmtm/writeback.py:23` `wmtm/orchestrator.py` (forget_phase, _do_writeback, stale_cleanup, snapshot_state) |
| `writeback_min_age` | `WMTM_WRITEBACK_MIN_AGE` | int | `10` | M-03 (ii): s10 writeback_survival_cycles, ticks in WMTM a recalled item needs at eviction. Invalid or negative = 10. Read only when `eviction_writeback` is true. | `wmtm/writeback.py:23` |
| `writeback_min_utility` | `WMTM_WRITEBACK_MIN_UTILITY` | float | `3.0` | M-03 (ii): s10 writeback_utility_threshold, utility a recalled item needs at eviction. Invalid or negative = 3.0. Read only when `eviction_writeback` is true. | `wmtm/writeback.py:23` |
| `promotion_min_age` | `WMTM_PROMOTION_MIN_AGE` | int | `20` | M-11: s10 promotion_survival_cycles, ticks in WMTM a derived or asserted item (PeTTaChainer conclusions included) needs at eviction. Invalid or negative = 20. Read only when `eviction_writeback` is true. | `wmtm/writeback.py:23` |
| `promotion_min_utility` | `WMTM_PROMOTION_MIN_UTILITY` | float | `5.0` | M-11: s10 promotion_utility_threshold, utility a derived or asserted item needs at eviction. Invalid or negative = 5.0. Read only when `eviction_writeback` is true. | `wmtm/writeback.py:23` |
| `recall_relevance_floor` | `WMTM_RECALL_RELEVANCE_FLOOR` | float | `0.1` | Design s8.2 relevance threshold: recall drops a candidate whose score is not above this floor (0 = old behaviour, score > 0). | `wmtm/recall_bridge.py:232` |
| `recall_budget` | `WMTM_RECALL_BUDGET` | int | `10` | Design s8.3/s10 recall budget: at most N new recalled items are admitted per WMTM cycle, counted over every recall path of that cycle (the user-turn recall in `context_for` and `cycle(recall_fn=...)`); automated ticks have no recall step. 0 or less = no budget (the old top-15 user-turn cut). | `wmtm/context.py:716` |
| `recall_spread_seeds` | `WMTM_RECALL_SPREAD_SEEDS` | str | `turn` | Where recall's spreading activation (design s3.3 / s8.1b, layer 5: direct links + spread) starts. `all` = every resident (the behaviour before the flag, and the default until t-2026-11-13-wmtm-spread-seed-default); `focus` = the top 50% of residents by STI (s9.2 "attention focus"); `turn` = this turn's keyword-matched clusters plus the request item, plus the top `recall_spread_add_pct` % of residents (default 10, so the default is the sweep's arm P10). Residents are never candidates in any mode. Invalid = the default. | `wmtm/recall_bridge.py:256` |
| `recall_spread_fallback_pct` | `WMTM_RECALL_SPREAD_FALLBACK_PCT` | float | `0` | With `recall_spread_seeds=turn` only (ignored otherwise): on a turn where no cluster matches the query by keyword, also seed from the top x% of residents by STI (ceil(n*x/100); 50 = the `focus` set). 0 = off. For the fallback rule alone set `WMTM_RECALL_SPREAD_ADD_PCT=0` too. Clamped to 0..100; invalid = the default (0). t-2026-11-13-wmtm-spread-seed-sweep. | `wmtm/recall_bridge.py` `spread_seed_ids` |
| `recall_spread_add_pct` | `WMTM_RECALL_SPREAD_ADD_PCT` | float | `10` | With `recall_spread_seeds=turn` only: add the top x% of residents by STI to the seeds on every turn. Default 10 (this turn's matches + the top 10% most active on every turn: the sweep's arm P10, default since t-2026-11-13-wmtm-spread-seed-default; was 0). 0 = off (plain `turn`, the sweep's arm E). If both pct flags are set, a no-match turn uses the larger. Clamped to 0..100; invalid = the default (10). t-2026-11-13-wmtm-spread-seed-sweep. | `wmtm/recall_bridge.py` `spread_seed_ids` |
| `recall_semantic` | `WMTM_RECALL_SEMANTIC` | bool | `false` | M-09 (design s3.3 step 1, s8.1a): fuse keyword recall with a sentence-embedding ranking (`embed_index.EmbedIndex.rank`) by reciprocal rank fusion, so a cluster that shares meaning but no token with the query can be recalled. Off by default until a shadow run shows it helps; off = sentence-transformers/torch are never imported. On without the `embed` extra or without the cached pinned model (`scripts/cache_embed_model.py`) = keyword-only, logged once; never downloads at run time. | `wmtm/recall_bridge.py` |
| `recall_semantic_min_sim` | `WMTM_RECALL_SEMANTIC_MIN_SIM` | float | `0.6` | M-09: with `recall_semantic` on, a cluster found only by the embedding ranking (no keyword or graph match) is recalled only if its cosine similarity to the query is above this value (and above `recall_relevance_floor`). | `wmtm/recall_bridge.py` |
| `writeback_lti` | `WMTM_WRITEBACK_LTI` | bool | `false` | M-06 (design s3.3 step 2, s7.1c): add `(WMTMLTI <cluster> <x>)` with the item's `attention.lti` to written-back clusters (active writeback and eviction writeback). Enrichments credit the recalled item's origin cluster, derived promotions the derived cluster. Off = the written text is unchanged. | `wmtm/writeback.py` |
| `recall_lti_weight` | `WMTM_RECALL_LTI_WEIGHT` | float | `0.0` | M-06: recall score term `w * min(log10(1 + lti), cap)` from the persisted LTI, added only to a cluster that already matches the query or the graph (score > 0). 0 = no term, ranking unchanged. | `wmtm/recall_bridge.py` |
| `recall_lti_cap` | `WMTM_RECALL_LTI_CAP` | float | `8.0` | M-06: cap on `log10(1 + lti)` (8 = about 1e8, the top of live values), so the term is at most `recall_lti_weight * cap`. | `wmtm/recall_bridge.py` |
| `cleanup_protect_recent` | `WMTM_CLEANUP_PROTECT_RECENT` | bool | `true` | Track P: recall/context plumbing (wmtm/context.py).  Each switch off = the rc2 behaviour. stale cleanup spares fresh recalls | `wmtm/context.py:676` |
| `recall_skip_noise` | `WMTM_RECALL_SKIP_NOISE` | bool | `false` | S2X-4: recall skips clusters that stale cleanup Tier 0 would evict as operational noise in the same turn (stops the admit/evict loop). Off (default) = the pre-S2X-4 behaviour; on in configs/s2_all.json | `wmtm/api.py:338` |
| `cleanup_grace_turns` | `WMTM_CLEANUP_GRACE_TURNS` | int | `10` | ... recalled/relevant within N cycles | `wmtm/context.py:678` |
| `cleanup_grace_s` | `WMTM_CLEANUP_GRACE_S` | float | `1800.0` | ... or within N seconds | `wmtm/context.py:679` |
| `context_rank` | `WMTM_CONTEXT_RANK` | bool | `true` | block ranked by request relevance + STI | `wmtm/context.py:575` `wmtm/context.py:940` |
| `context_rank_weights` | `WMTM_CONTEXT_RANK_WEIGHTS` | str | `'0.7,0.3'` | w_rel, w_sti (both normalised 0-1) | `wmtm/context.py:699` |
| `context_item_chars` | `WMTM_CONTEXT_ITEM_CHARS` | int | `600` | per item cap (rc2: 200); share = total/items | `wmtm/context.py:904` |
| `context_total_chars` | `WMTM_CONTEXT_TOTAL_CHARS` | int | `6000` | all item texts together (rc2: &lt;= 3000) | `wmtm/context.py:902` |
| `context_max_items` | `WMTM_CONTEXT_MAX_ITEMS` | int | `15` | The most ranked items shown in the context block (at least 1). | `wmtm/context.py:901` |
| `context_min_request_items` | `WMTM_CONTEXT_MIN_REQUEST_ITEMS` | int | `5` | best-matching items always shown | `wmtm/context.py:845` |
| `context_min_score` | `WMTM_CONTEXT_MIN_SCORE` | float | `0.2` | with a known request: hide weaker filler | `wmtm/context.py:850` |
| `context_recent_focus` | `WMTM_CONTEXT_RECENT_FOCUS` | int | `2` | With a known request, up to this many notes below the relevance floor are shown, highest attention first, as "recent focus" lines after the evidence lines (0 = off). | `wmtm/context.py:980` |
| `request_item` | `WMTM_REQUEST_ITEM` | bool | `true` | admit the request as a source_type=user item | `wmtm/context.py:955` |
| `request_item_chars` | `WMTM_REQUEST_ITEM_CHARS` | int | `600` | When the user message is admitted as a request item, whitespace is collapsed and the text is cut to this many characters (at least 20). | `wmtm/context.py:958` |
| `hooks_on_automated` | `WMTM_HOOKS_ON_AUTOMATED` | bool | `true` | When true, automated (fast-path) turns also run the shadow and parse-feed hooks. `pc_shadow` or `semparse_feed` must still be on. | `wmtm/context.py:473` |
| `runtime_dir` | `WMTM_RUNTIME_DIR` | str | `''` | Root directory for WMTM runtime data (goal engine output, shadow and parse-cache dirs by default). Empty: `<state_dir>/_wmtm_shadow` (`.local-data` in the repo if there is no state_dir). Relative path resolves against the state_dir. | `wmtm/runtime_config.py:263` `wmtm/runtime_config.py:264` |
| `shadow_dir` | `WMTM_PC_SHADOW_DIR` | str | `''` | Directory of the PeTTaChainer shadow worker's files and the admission log (`admit_log.jsonl`). Empty: `<runtime_dir>/pc_shadow`. Relative path resolves against the state_dir. | `wmtm/runtime_config.py:265` `wmtm/pc_admit.py:120` |
| `semparse_dir` | `WMTM_SEMPARSE_DIR` | str | `''` | Directory of the semantic-parse cache, queue and parse log (Track O/Q caches live in its `ctx1` / `spk1` subdirs). Empty: `<runtime_dir>/semparse_cache`. Relative path resolves against the state_dir. | `wmtm/runtime_config.py:266` `wmtm/parse_cache.py:48` |
| `petta_dir` | `WMTM_PC_PETTA` | str | `'petta-3681b9b'` | PeTTa installation the workers use: its `python/` dir goes on `sys.path` and `PETTA_PATH` is set to it in the worker environment. Relative path resolves against the vendor root. | `wmtm/runtime_config.py:458` `wmtm/runtime_config.py:459` |
| `pettachainer_dir` | `WMTM_PC_VENDOR` | str | `'pettachainer-bdae8d7e'` | PeTTaChainer checkout the parse and shadow workers put on `sys.path` to load the reasoner. Relative path resolves against the vendor root. | `wmtm/workers/semparse_feed.py:31` `wmtm/workers/pc_shadow.py:32` |
| `semparse_hitl` | `WMTM_SEMPARSE_HITL` | str | `'semparse-hitl-f44d7b74'` | semantic-parsing-hitl checkout used in catalog mode (`scripts/fetch_semparse_hitl.sh`); must be commit f44d7b74 (default since P4; 1f1a7a6f still accepted for rollback) with its MIT LICENSE or the parse worker refuses (status `hitl_pin`). Relative path resolves against the vendor root. | `wmtm/semparse_catalog.py:95` `wmtm/workers/semparse_feed.py:36` |
| `semparse_mode` | `WMTM_SEMPARSE_MODE` | str | `'catalog'` | `catalog`: the model writes JSON template instances and upstream `tmpl.validate` emits MeTTa (hitl f44d7b74; 1f1a7a6f rollback); `legacy`: the model writes MeTTa from `semparse_prompt`; `sentence` (t-2026-11-15-wmtm-sentence-feed): the feed queues, parses and writes in `<semparse_dir>/sent1`. Each note is speaker-linked (if `speaker_link`), cleaned (sp2 rules), split into sentences and parsed one call per sentence with the earlier sentences as context (`semparse_hitl` must be 24e37182 with `PROMPT_CATALOG.txt`; every call goes through the share of `parse_role`). Finished notes only are written to `<semparse_dir>/sent1/parsed.jsonl`, the file to give `shadow_master_parsed`. | `wmtm/workers/semparse_feed.py:35` `wmtm/semparse_adapter.py:281` `wmtm/semparse_sentence.py` |
| `semparse_prompt` | `SEMPARSE_PROMPT` | str | `'semparse-hitl-f44d7b74/templates/generated/PROMPT_CATALOG.txt'` | Prompt file the semantic parser sends to the LLM (its sha256 is checked against `semparse_prompt_sha256`); catalog mode uses the checkout's PROMPT_CATALOG.txt. Relative path resolves against the vendor root. | `wmtm/workers/semparse_feed.py:70` |
| `semparse_prompt_sha256` | `WMTM_SEMPARSE_PROMPT_SHA256` | str | `'e4c4a76c7666d70f6d019fd7fea9391d91b01528f8f89132ae05d842fdd8207e'` | If set, the parse worker refuses to run (status `prompt_mismatch`) when the sha256 of the prompt file differs. Empty means no check. | `wmtm/workers/semparse_feed.py:62` |
| `swipl_bin` | `WMTM_SWIPL_BIN` | str | `''` | Directory prepended to the workers' `PATH` so they find `swipl` (for PeTTa). Empty: `PATH` unchanged. Relative path resolves against the vendor root. | `wmtm/runtime_config.py:456` `wmtm/runtime_config.py:457` |
| `llm_env_file` | `WMTM_LLM_ENV_FILE` | str | `''` | Env file (`BASE_URL`, `LLM_MODEL`, `AI_API_KEY`) the parse worker's LLM gateway reads; variables already in the process environment take precedence. Empty: only the process environment is used. Relative path resolves against the vendor root. | `wmtm/workers/semparse_feed.py:79` |
| `python` | `WMTM_WORKER_PYTHON` | str | `''` | The interpreter that runs the detached workers. Empty means the running interpreter. | `wmtm/runtime_config.py:267` `wmtm/runtime_config.py:466` |
| `worker_nice` | `WMTM_WORKER_NICE` | int | `19` | The nice level workers start at. It is re-asserted while a worker runs if the level drops below it. | `wmtm/runtime_config.py:369` `wmtm/runtime_config.py:467` |
| `worker_sched_idle` | `WMTM_WORKER_SCHED_IDLE` | bool | `true` | True: workers run under SCHED_IDLE (`chrt -i 0`) and re-assert it while they run. | `wmtm/runtime_config.py:375` `wmtm/runtime_config.py:468` |
| `worker_prio_refresh_s` | `WMTM_WORKER_PRIO_REFRESH` | float | `1.0` | Track P: 1 s (was 5 s; the host scheduler resets it) | `wmtm/runtime_config.py:401` `wmtm/runtime_config.py:408` |
| `worker_mem_mb` | `WMTM_WORKER_MEM_MB` | int | `3072` | Address-space cap (RLIMIT_AS) in MB for worker processes and their children, e.g. PeTTa. 0 means no cap. | `wmtm/workers/semparse_feed.py:33` `wmtm/workers/pc_shadow.py:36` |
| `jsonl_max_bytes` | `WMTM_JSONL_MAX_BYTES` | int | `10000000` | JSONL logs (parse log, `worker_runs.jsonl`, ...) are rotated to `.1` when larger than this. 0 means no rotation. | `wmtm/parse_cache.py:52` `wmtm/workers/semparse_feed.py:47` |
| `cache_max_bytes` | `WMTM_SEMPARSE_CACHE_MAX_BYTES` | int | `20000000` | `cache.jsonl` is compacted when larger than this: the newest entry per hash is kept, then the oldest entries are dropped. 0 means no cap. | `wmtm/parse_cache.py:53` |
| `forgetting_log_max` | `WMTM_FORGETTING_LOG_MAX` | int | `500` | Forgetting-log window (records), applied on load too. Derivations pruned from the window stay forgotten (fixed-size pruned-key filter), so they are re-admitted only through `should_re_admit`'s STI test (M-07). | `wmtm/orchestrator.py` (`_forget_log_cap`) `wmtm/forgetting_log.py` |
| `contradiction_resolution` | `WMTM_CONTRADICTION_RESOLUTION` | bool | `false` | M-04 (design s7.1d, s10, s12.4; idea from Khellar Crawford's Parser Clerk): when true, a derived candidate that shares a conflict key (text without a leading `unlikely: `, or the provenance goal without an outer `Not`) with a resident of opposite polarity is resolved at admission: the higher-confidence side stays (ties: the resident), its confidence is multiplied by `contradiction_penalty`; the other is refused or evicted and logged in the forgetting log with reason `contradiction`. Off = no contradiction check. | `wmtm/contradiction.py` `wmtm/orchestrator.py` (`_resolve_contradiction`) |
| `contradiction_penalty` | `WMTM_CONTRADICTION_PENALTY` | float | `0.5` | M-04: s10 contradiction_penalty, factor on the kept derived belief's confidence after a contradiction (clamped to 0..1). Read only when `contradiction_resolution` is true. | `wmtm/contradiction.py` |
| `contradiction_recalled_confidence` | `WMTM_CONTRADICTION_RECALLED_CONFIDENCE` | float | `0.8` | M-04 ASSUMPTION (not in the design): confidence of a resident without an stv confidence (recalled, user items) in a contradiction (clamped to 0..1). Read only when `contradiction_resolution` is true. | `wmtm/contradiction.py` |
| `statement_corrections` | `WMTM_STATEMENT_CORRECTIONS` | bool | `false` | E-07 (with M-04; idea from Khellar Crawford's Parser Clerk): when true, journal notes are split into statements at load; a later statement with the same (subject, preposition) key and a different value of the same kind, or a `make that <value>` correction in the same or the next note, supersedes the earlier statement, which is removed before recall (never recalled or used as evidence) and logged with reason `superseded-by-correction` (ids and hashes only). Deterministic, no model calls. Off = notes unchanged. | `wmtm/corrections.py` `wmtm/api.py` (`_ensure_journal_ready`) |
| `statement_corrections_v2` | `WMTM_STATEMENT_CORRECTIONS_V2` | bool | `false` | E-07 v2 (t-2026-12-12-wmtm-m04-e07-v2; idea from Khellar Crawford's Parser Clerk): when true, statement corrections in the real cue forms (`Correction: <new>, not <old>`, `LTM-NNN correction:`, `make that <v>`) retire the latest earlier alive statement with the same subject and functional slot (date/time/count/status/name) within 2 journal notes (writeback clusters skipped); an ambiguous bare `make that` (another alive same-slot statement with a different subject among the last 3 journal notes or the last 3 notes holding a keyed statement) is skipped and logged as skipped-ambiguous. Log rows: ids and hashes only (wmtm/corrections_v2.py). |
| `statement_corrections_v3` | `WMTM_STATEMENT_CORRECTIONS_V3` | bool | `false` | E-07 v3 (t-2026-12-12-wmtm-e07-v3; idea from Khellar Crawford's Parser Clerk): when true, v2 statement corrections plus a window fix (notes with no statements are not counted in WINDOW); with `value_supersession` on, the series rule counts only same-shape values and ignores values a correction retracted (X03). Off by default; v2 and flags-off behaviour unchanged. |
| `value_supersession` | `WMTM_VALUE_SUPERSESSION` | bool | `false` | M-04 value supersession (t-2026-12-12-wmtm-m04-e07-v2; idea from Khellar Crawford's Parser Clerk): when true, a newer journal statement `<subject> is <value>` with the same subject key, functional slot and value shape and a different value retires the older one; free-text values never; a value retracted by a correction never wins back; a key that has had more than 2 distinct values is a series of readings (e.g. load) and is not superseded unless the newer statement is an explicit `Correction:` label (`wmtm/supersession.py`). |
| `agenda_items` | `WMTM_AGENDA_ITEMS` | bool | `false` | T3 (t-2026-12-22-omega-collapse-t3-agenda-items-credit): when true, `WMTM.agenda` holds typed agenda items (Proposal, OpenQuestion, Objection, Prediction, DeadEnd) with links and open/closed state, and `WMTM.credit(item_ids, amount)` pays bounded wages (boost + record_use, or record_miss). Off: no agenda call does anything. See docs/drive-items.md. |
| `agenda_credit_cap` | `WMTM_AGENDA_CREDIT_CAP` | float | `5.0` | T3: most STI one item can gain from credit() in one round. |
| `agenda_sti_ceiling` | `WMTM_AGENDA_STI_CEILING` | float | `100.0` | T3: credit() never lifts an item's STI above this. |

### Live flags file audit (2026-10-28)

Historical: the live flags file has changed many times since. The switches on live today are listed in `docs/STATUS.md`.

Compared the deployed `_wmtm_flags.json` (16 keys, sha256 `a684dfc8…3027`, mtime 2026-10-23) with SPEC (107 keys). Only key names are listed; values are not reproduced here.

- **In the live file but not read by code (1):** `_changed` (a free-text change note; `resolve()` only reads SPEC keys, and `_changed` occurs nowhere else in `wmtm/`).
- **In the live file and read (15):** `pc_shadow`, `semparse_feed`, `reasoner`, `reasoner_max_age_s`, `speaker_link`, `speaker_map`, `speaker_self`, `goalchainer`, `goal_engine`, `goal_v2_python`, `goal_v2_release`, `goal_requests_dir`, `parse_cap_per_hour`, `swipl_bin`, `llm_env_file`.
- **Read by code but absent from the live file (92), so they run on the SPEC default unless a `WMTM_*` env var is set:** `reasoner_max_admit`, `reasoner_min_strength`, `reasoner_negation`, `semparse_context`, `context_max_notes`, `context_max_atoms`, `context_max_chars`, `context_passage_chars`, `goalchainer_src`, `goal_weights`, `goal_targets`, `goal_scale`, `goal_age_cap_d`, `goal_max_proposals`, `goal_min_score`, `goal_repeat_s`, `goal_remind_after_s`, `goal_reask_s`, `goal_budget_s`, `goal_v2_runner`, `goal_v2_timeout_s`, `goal_v2_mem_mb`, `goal_v2_inferences`, `goal_prompt`, `goal_prompt_max_age_s`, `goal_prompt_max_lines`, `goal_requests_days`, `goal_requests_max`, `goal_history_max_days`, `goal_close_unattributed`, `goal_journal_closure`, `goal_journal_path`, `goal_max_item_age_days`, `goal_topic_overlap`, `reasoner_writeback`, `reasoner_admit_on_automated`, `admit_log_max_bytes`, `gate_on`, `gate_min_conf`, `gate_broad_terms`, `gate_placeholder_terms`, `gate_hedged_quantifiers`, `gate_negative_quantifiers`, `gate_broad_action`, `gate_hedged_action`, `gate_discount`, `gate_identifier_action`, `gate_identifier_bad_categories`, `gate_max_per_fact`, `gate_review_min`, `semparse_preamble`, `parse_max_chars`, `parse_max_attempts`, `shadow_k`, `shadow_max_goals`, `shadow_full_kb`, `shadow_skolem_goals`, `shadow_goal_rank`, `shadow_max_hops`, `shadow_min_hops`, `shadow_goal_weights`, `shadow_timeout_s`, `shadow_budget_s`, `shadow_steps`, `shadow_min_interval_s`, `cleanup_protect_recent`, `cleanup_grace_turns`, `cleanup_grace_s`, `context_rank`, `context_rank_weights`, `context_item_chars`, `context_total_chars`, `context_max_items`, `context_min_request_items`, `context_min_score`, `request_item`, `request_item_chars`, `hooks_on_automated`, `runtime_dir`, `shadow_dir`, `semparse_dir`, `petta_dir`, `pettachainer_dir`, `semparse_prompt`, `semparse_prompt_sha256`, `python`, `worker_nice`, `worker_sched_idle`, `worker_prio_refresh_s`, `worker_mem_mb`, `jsonl_max_bytes`, `cache_max_bytes`.

To redo the audit against another flags file: `python3 -c "import json,sys,wmtm.runtime_config as rc; l=json.load(open(sys.argv[1])); s=set(rc.SPEC); print('unread', sorted(set(l)-s)); print('absent', sorted(s-set(l)))" path/to/_wmtm_flags.json`

## Replay equivalence

`tests/test_replay_equivalence.py` runs the original 83ea611 glue
(`tests/fixtures/iter_83ea611/`, code copies) and the adapter + `wmtm.api` in
scratch Iter-shaped trees (frozen clock, `PYTHONHASHSEED=0`) over consecutive
turns (DMs, group context, attachments, autonomous/check-in prompts,
injections, derives, multi-day gaps, writeback) and requires byte-identical
messages, stderr, state file, pending file and journal appends after every
step. It includes a known-answer canary (journal-only codeword must reach the
prompt, survive one fast-path tick with exactly one 0.9 decay, and a derived
note must be admitted). By default it runs on the synthetic fixtures in
`tests/fixtures/synthetic/` (regenerate with
`python3 tests/fixtures/synthetic/make_fixtures.py`).

## No real memories in this repo

This repository contains no real bot memories: no WMTM state, journal/LTM
notes, conversation excerpts, chat or message ids, or reports about specific
conversations. All test data is synthetic (invented people, topics, notes and
ids). `.gitignore` excludes the usual memory paths (`memory/`, `_journal/`,
`*_wmtm_state*.json`, `journal*.metta`, `.replay-data/`); do not force-add them.

To replay against real data locally, copy a bot's memory directory (read-only)
to a scratch directory OUTSIDE the repo and point `WMTM_REPLAY_DATA` at it:

```sh
mkdir -p /tmp/wmtm-replay/_journal
cp <bot>/memory/_wmtm_state.json /tmp/wmtm-replay/
cp <bot>/memory/_journal/journal.metta /tmp/wmtm-replay/_journal/
WMTM_REPLAY_DATA=/tmp/wmtm-replay python3 -m pytest tests/test_replay_equivalence.py
```

Without `WMTM_REPLAY_DATA` the real-data cases are skipped with a message;
the test refuses a directory inside the repo. Optionally set
`WMTM_REPLAY_ORIG_TREE` to a full snapshot of the original Iter tree.

## Known quirks (kept for behaviour identity; fix after the switch)

- Engine state cached in a process does not see automated fast-path writes
  to the state file; a later real turn in the same process overwrites them
  (cycle can step back). Harmless in Iter (one process per transform call),
  matters for long-lived hosts (CLI service, other bots).
- State file writes are not atomic and not locked across processes.
- `close()` does not save (see the docstring).
- `embed_index.py` default cache path is `<repo>/memory/...`.
