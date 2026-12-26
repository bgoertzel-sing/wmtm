"""Runtime flags for the background reasoner shadow (Track G) and the semantic-parse feed (Track H).

Source order (later wins):
  1. defaults below (everything OFF);
  2. ``<state_dir>/_wmtm_flags.json`` - a JSON object, re-read on every cycle, so a bot can be switched on/off
     without restarting its host (Iter runs each turn in a fresh process anyway);
  3. environment variables (set and non-empty) - kept for development and tests.
A missing, unreadable or non-object flags file counts as absent: the features stay OFF.

Relative paths:
  * vendor paths (``petta_dir``, ``pettachainer_dir``, ``semparse_prompt``, ``swipl_bin``, ``llm_env_file``)
    resolve against the *vendor root*, the directory that holds this package's distribution directory
    (``<bot>/vendor/`` when the package is vendored as ``<bot>/vendor/wmtm-<tag>/wmtm``);
  * data dirs (``runtime_dir``, ``shadow_dir``, ``semparse_dir``) resolve against ``state_dir``.
Default runtime data dir: ``<state_dir>/_wmtm_shadow`` (inside the bot's memory dir; the ``_`` prefix keeps it
out of memory listings), or ``<dist>/.local-data`` when no state_dir is known (development).
Machine-specific paths (swipl, the LLM env file) belong in the deploy-time flags file, never in this repo.
The LLM env file is only referenced by path; its contents are read by the parse worker at call time.
"""
from __future__ import annotations

import json
import os
import sys
import time
# resource / subprocess are imported where used: this module is on the automated fast path (rc2), where every
# import is paid once per Iter invocation.

FLAGS_FILENAME = "_wmtm_flags.json"
RUNTIME_SUBDIR = "_wmtm_shadow"
PKG_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_ROOT = os.path.dirname(PKG_DIR)            # <...>/wmtm-<tag>  (or the repo checkout)
VENDOR_ROOT = os.path.dirname(DIST_ROOT)        # <bot>/vendor      (when vendored)

SEMPARSE_PIN = "f44d7b740aed240c834165672b6a862998ee4a12"     # semantic-parsing-hitl (MIT), P4 re-pin
SEMPARSE_PROMPT_SHA256 = "645bff3f5c3a0670d98a463d60d18e178d899c08c58f17ea4b3ff5a53b1d25b6"  # PROMPT_CATALOG.txt @f44d7b74 (P4 re-pin)
SEMPARSE_LEGACY_PROMPT_SHA256 = "2ed18b934e28afac75b1d6c7c47b7b7413ed778c4c2916441274fb42933d9d1e"  # prompt.txt @3ec15bd1 (mode legacy)

_V, _D = "vendor", "data"
# key: (env var, type, default, path base or None)
SPEC = {
    "pc_shadow":           ("WMTM_PC_SHADOW", bool, False, None),
    "semparse_feed":       ("WMTM_SEMPARSE_FEED", bool, False, None),
    "reasoner":            ("WMTM_REASONER", str, "", None),       # pettachainer|off; "" = API default (pettachainer); anything else = off
    "reasoner_max_age_s":  ("WMTM_REASONER_MAX_AGE", float, 900.0, None),
    "reasoner_max_admit":  ("WMTM_REASONER_MAX_ADMIT", int, 5, None),
    # Track O: derived strength is a probability; below reasoner_min_strength it means "probably not"
    "reasoner_min_strength": ("WMTM_REASONER_MIN_STRENGTH", float, 0.5, None),
    "reasoner_negation":   ("WMTM_REASONER_NEGATION", str, "skip", None),        # skip | unlikely ("unlikely: <text>")
    "reasoner_initial_sti": ("WMTM_REASONER_INITIAL_STI", float, 1.0, None),   # F1 §4: a conclusion's base STI
    # GAP-5 (t-2026-11-10-wmtm-trivial-filter): refuse proof-shape-trivial conclusions (pc_admit.TRIVIAL_RULE)
    "admit_trivial_filter": ("WMTM_ADMIT_TRIVIAL_FILTER", bool, True, None),
    # t-2026-12-10-wmtm-derived-crossnote: premise labels + source note ids on admitted / trivial-refused rows (off = identical)
    "admit_provenance_detail": ("WMTM_ADMIT_PROVENANCE_DETAIL", bool, False, None),
    "reasoner_initial_sti_rel": ("WMTM_REASONER_INITIAL_STI_REL", float, 4.0, None),  # F1 §4: + this * request relevance
    # Track O: CONTEXT coreference (off by default; results go to <semparse_dir>/ctx1, the old cache is kept)
    "semparse_context":    ("WMTM_SEMPARSE_CONTEXT", bool, False, None),
    "context_max_notes":   ("WMTM_CONTEXT_MAX_NOTES", int, 3, None),
    "context_max_atoms":   ("WMTM_CONTEXT_MAX_ATOMS", int, 40, None),
    "context_max_chars":   ("WMTM_CONTEXT_MAX_CHARS", int, 4000, None),
    "context_passage_chars": ("WMTM_CONTEXT_PASSAGE_CHARS", int, 600, None),
    # Track Q: speaker linking (off by default; new parses go to <semparse_dir>/spk1, old caches are kept).
    # speaker_map: Telegram user id / username -> canonical name; speaker_self: the bot's own name.  Flags file only.
    "speaker_link":        ("WMTM_SPEAKER_LINK", bool, False, None),
    "name_resolve":        ("WMTM_NAME_RESOLVE", bool, True, None),           # P3 Deviation 6 / P4: on for the parse path; (Name sk_x "label") -> deterministic symbol before the gate (wmtm/name_resolve.py)
    "speaker_map":         ("WMTM_SPEAKER_MAP", dict, {}, None),
    "speaker_self":        ("WMTM_SPEAKER_SELF", str, "", None),
    # Track R: GoalChainer phase 1 (log only; wmtm/goals).  Runs inside the PeTTaChainer shadow worker, after its
    # canary; writes <runtime_dir>/goalchainer/proposals.jsonl only.  Nothing reaches the prompt, no action is taken.
    "goalchainer":         ("WMTM_GOALCHAINER", bool, False, None),
    "goalchainer_src":     ("WMTM_GOALCHAINER_SRC", str, "", _V),          # OmegaClaw-GoalChainer/src (optional; local fallback)
    "goal_weights":        ("WMTM_GOAL_WEIGHTS", str, "1,1", None),        # w_unc, w_comp
    "goal_targets":        ("WMTM_GOAL_TARGETS", str, "0.8,0.8", None),    # target level per need (1 = nothing open)
    "goal_scale":          ("WMTM_GOAL_SCALE", float, 1.0, None),          # load at which level = 0.5
    "goal_age_cap_d":      ("WMTM_GOAL_AGE_CAP_D", float, 7.0, None),
    "goal_max_proposals":  ("WMTM_GOAL_MAX_PROPOSALS", int, 5, None),      # per run
    "goal_min_score":      ("WMTM_GOAL_MIN_SCORE", float, 0.05, None),
    "goal_repeat_s":       ("WMTM_GOAL_REPEAT_S", float, 21600.0, None),   # same proposal not re-logged within 6 h
    "goal_remind_after_s": ("WMTM_GOAL_REMIND_AFTER_S", float, 86400.0, None),  # RemindPending only after 1 d w/o reply
    "goal_reask_s":        ("WMTM_GOAL_REASK_S", float, 259200.0, None),   # same person+topic not re-proposed within 3 d
    "goal_budget_s":       ("WMTM_GOAL_BUDGET_S", float, 90.0, None),      # wall-clock cap per goal run (SIGALRM; v0.7: 10 -> 90 for v2)
    # v0.7: GoalChainer v2 core (wmtm/goals/v2.py), run as a separate process in its own environment (deploy-time
    # path in the flags file; GPL-3.0 code is never imported into WMTM's process).  goal_engine "native" = the v0.6
    # scoring core (rollback switch, kept for one release).  Without goal_v2_python a v2 run logs v2_unconfigured.
    "goal_engine":         ("WMTM_GOAL_ENGINE", str, "v2", None),          # v2 | native
    "goal_v2_python":      ("WMTM_GOAL_V2_PYTHON", str, "", None),         # <v2 env>/bin/python (absolute; flags file)
    "goal_v2_runner":      ("WMTM_GOAL_V2_RUNNER", str, "", None),         # dev/test override of wmtm/goals/v2_runner.py
    "goal_v2_release":     ("WMTM_GOAL_V2_RELEASE", str, "", None),        # release tag of the runtime (recorded per run)
    "goal_v2_timeout_s":   ("WMTM_GOAL_V2_TIMEOUT_S", float, 60.0, None),  # hard kill of the runner process group
    "goal_v2_mem_mb":      ("WMTM_GOAL_V2_MEM_MB", int, 1536, None),       # runner address-space cap
    "goal_v2_inferences":  ("WMTM_GOAL_V2_INFERENCES", int, 50_000_000, None),  # v2 inference budget per request
    # Track S (phase b): "Goal suggestions (not instructions)" block on the user path, from goalchainer/latest.json.
    "goal_prompt":         ("WMTM_GOAL_PROMPT", bool, False, None),
    "goal_prompt_max_age_s": ("WMTM_GOAL_PROMPT_MAX_AGE_S", float, 900.0, None),  # only runs <= 15 min old
    "goal_prompt_max_lines": ("WMTM_GOAL_PROMPT_MAX_LINES", int, 3, None),        # hard cap 3 in wmtm/goal_prompt.py
    # v0.6: request history for the "addressee replied" check: the channel's completed request files (read-only;
    # deploy-time path in the flags file, relative = against state_dir; "" = no history).  Indexed in
    # <runtime_dir>/goalchainer/requests_index.json (digests only, no raw text); see wmtm/goals/requests.py.
    "goal_requests_dir":   ("WMTM_GOAL_REQUESTS_DIR", str, "", _D),
    "goal_requests_days":  ("WMTM_GOAL_REQUESTS_DAYS", float, 14.0, None),
    "goal_requests_max":   ("WMTM_GOAL_REQUESTS_MAX", int, 500, None),
    # v0.7.0rc2 (Track V): closure, age cap and paraphrase dedupe (see docs/RUNTIME.md "Goal engine").
    # The request window grows with the age of the oldest active item (goal_requests_days is the minimum), up to
    # goal_history_max_days; the journal closure index (digests only) covers the same span.
    "goal_history_max_days": ("WMTM_GOAL_HISTORY_MAX_DAYS", float, 45.0, None),
    "goal_close_unattributed": ("WMTM_GOAL_CLOSE_UNATTRIBUTED", bool, True, None),  # sender-less group replies may close
    "goal_journal_closure": ("WMTM_GOAL_JOURNAL_CLOSURE", bool, True, None),  # later journal notes may close items
    "goal_journal_path":   ("WMTM_GOAL_JOURNAL_PATH", str, "", _D),        # "" = <state_dir>/_journal/journal.metta
    "goal_max_item_age_days": ("WMTM_GOAL_MAX_ITEM_AGE_DAYS", float, 7.0, None),  # no message about older items
    "goal_topic_overlap":  ("WMTM_GOAL_TOPIC_OVERLAP", float, 0.4, None),  # topic-cluster term overlap threshold
    # g01b: also feed the engine open store items (explicit marker sentence) besides the recalled top-K.
    "goal_feed_store":     ("WMTM_GOAL_FEED_STORE", bool, False, None),
    "goal_feed_n":         ("WMTM_GOAL_FEED_N", int, 12, None),   # cap on fed items (most recent first)
    "goal_feed_source":    ("WMTM_GOAL_FEED_SOURCE", str, "journal", None),   # g01b rev1: journal | store | both
    # g01c: the bot's own plan / wait / decision wording counts as an open self item (needs.PLAN_MARKERS)
    "goal_plan_markers":   ("WMTM_GOAL_PLAN_MARKERS", bool, False, None),
    # g01c: a later note on the same hive task id reporting a result closes the item; a later plan supersedes it
    "goal_closure_taskid": ("WMTM_GOAL_CLOSURE_TASKID", bool, False, None),
    # v0.4: write PeTTaChainer-admitted conclusions back to the long-term journal (derived_promotion)?  Off = they
    # live in working memory only.  Python-PLN / tool-derived items are not affected.
    "reasoner_writeback":  ("WMTM_REASONER_WRITEBACK", bool, False, None),
    "active_writeback":    ("WMTM_ACTIVE_WRITEBACK", bool, True, None),   # t-2026-12-01-wmtm-writeback-once: cycle's active-set write-back to the journal (false = none)
    # v0.4 rc2: also admit PeTTaChainer conclusions on automated (fast-path) turns
    "reasoner_admit_on_automated": ("WMTM_REASONER_ADMIT_ON_AUTOMATED", bool, True, None),
    "admit_log_max_bytes": ("WMTM_ADMIT_LOG_MAX_BYTES", int, 1_000_000, None),   # <shadow_dir>/admit_log.jsonl (+ .1)
    # Track J parse-quality gate (wmtm/parse_gate.py); applies to PeTTaChainer conclusions only
    "gate_on":             ("WMTM_GATE", bool, True, None),
    "gate_scoped_witness": ("WMTM_GATE_SCOPED_WITNESS", bool, True, None),   # P4 rev3: sk_<x>__i_<note> passes the placeholder rule
    "gate_min_conf":       ("WMTM_GATE_MIN_CONF", float, 0.3, None),
    "gate_broad_terms":    ("WMTM_GATE_BROAD_TERMS", str, "thing,things,entity,entities,object,objects,something,anything,everything,stuff,item,items,concept,trivial,important,relevant,useful,ok,fine,good,bad", None),
    "gate_placeholder_terms": ("WMTM_GATE_PLACEHOLDERS", str, "it,this,that,they,them,thing,something,someone,somebody,x,y,z", None),
    "gate_hedged_quantifiers": ("WMTM_GATE_HEDGED", str, "mostly,most,some,often,usually,sometimes,many,few,several,rarely,partly,generally,typically,maybe,probably", None),
    "gate_negative_quantifiers": ("WMTM_GATE_NEGATIVE", str, "no,none,nothing,never,not,nobody,neither", None),
    "gate_broad_action":   ("WMTM_GATE_BROAD_ACTION", str, "reject", None),      # reject | discount | keep
    "gate_hedged_action":  ("WMTM_GATE_HEDGED_ACTION", str, "reject", None),     # reject | discount | keep
    "gate_discount":       ("WMTM_GATE_DISCOUNT", float, 0.5, None),             # strength factor for discount
    "gate_identifier_action": ("WMTM_GATE_IDENTIFIER_ACTION", str, "reject", None),  # reject | discount | keep (Track M)
    "gate_identifier_bad_categories": ("WMTM_GATE_IDENTIFIER_BAD", str, "branch,dir,directory,folder,path,file,repo,repository,worktree,tree,remote,fork", None),  # an id subject may not be typed as these (also *_<term>)
    "gate_max_per_fact":   ("WMTM_GATE_MAX_PER_FACT", int, 3, None),             # admitted conclusions per KB fact per cycle; 0 = no cap
    "gate_review_min":     ("WMTM_GATE_REVIEW_MIN", int, 3, None),               # log facts behind >= N proved conclusions
    "parse_cap_per_hour":  ("WMTM_SEMPARSE_PER_HOUR", int, 20, None),
    # Fixed parse-call shares (andy 2026-11-10; wmtm/parse_budget.py): live 10 and all hive tasks together 10 gateway
    # parse calls per rolling hour, each counted across every log of that share.  Raise only after the gateway
    # cache check passes.  parse_role says which share this caller uses: "task" (default) or "live" (the live feed's
    # deploy-time flags must say live).  parse_live_dir: the live feed's semparse_dir (read-only for tasks; a task
    # cache inside it is refused).  parse_budget_dir: host-wide task ledger + registry of task logs.
    "parse_role":          ("WMTM_PARSE_ROLE", str, "task", None),
    "parse_share_live_per_hour": ("WMTM_PARSE_SHARE_LIVE", int, 10, None),
    "parse_share_tasks_per_hour": ("WMTM_PARSE_SHARE_TASKS", int, 10, None),
    "parse_share_max_wait_s": ("WMTM_PARSE_SHARE_MAX_WAIT", float, 3600.0, None),
    "parse_live_dir":      ("WMTM_PARSE_LIVE_DIR", str, "", _D),
    "parse_budget_dir":    ("WMTM_PARSE_BUDGET_DIR", str, "~/.wmtm/parse_budget", None),
    "semparse_preamble":   ("WMTM_SEMPARSE_PREAMBLE", bool, True, None),          # Track M: prepend semparse_preamble.PREAMBLE to the (pinned, unedited) prompt
    "parse_max_chars":     ("WMTM_SEMPARSE_MAX_CHARS", int, 1500, None),
    "parse_max_attempts":  ("WMTM_SEMPARSE_MAX_ATTEMPTS", int, 2, None),
    "semparse_sentence_cap": ("WMTM_SEMPARSE_SENTENCE_CAP", int, 0, None),   # t-2026-11-15-wmtm-sentence-feed: semparse_mode sentence parses at most this many sentences per note (the first ones); 0 = no cap
    "shadow_k":            ("WMTM_PC_SHADOW_K", int, 200, None),
    "shadow_max_goals":    ("WMTM_PC_SHADOW_MAX_GOALS", int, 60, None),
    "shadow_full_kb":      ("WMTM_PC_SHADOW_FULL_KB", bool, False, None),
    "shadow_load_order":   ("WMTM_PC_SHADOW_LOAD_ORDER", str, "legacy", None),   # master-adopt-v2: "master" = declare positive-only predicates, then seeded master rules, then atoms (arm B); "legacy" = old path (arm A)
    "shadow_sph_templates": ("WMTM_PC_SHADOW_SPH_TEMPLATES", str, "", None),     # master-adopt-v2: semantic-parsing-hitl templates dir (tmpl/lower.py + generated/seeded_rules.pettachainer-master.metta)
    "shadow_master_parsed": ("WMTM_PC_SHADOW_MASTER_PARSED", str, "", None),     # t-2026-11-15-wmtm-master-shadow-wiring: cached sentence-mode parsed.jsonl read when shadow_load_order=master_ops (no parse calls)
    "shadow_extra_rules":  ("WMTM_PC_SHADOW_EXTRA_RULES", bool, False, None),    # t-2026-11-17-wmtm-extra-rules-v2: master_ops also loads wmtm/rules/extra_rules.pettachainer-master.metta after the seeded rules
    "shadow_note_impl_goals": ("WMTM_PC_SHADOW_NOTE_IMPL_GOALS", bool, False, None),  # t-2026-11-17-wmtm-steps-3-5 (carried over from t-2026-11-17-wmtm-note-implication-goals-v2): master_ops also asks the conclusions of note-stated Implication atoms, premises matched within the same note
    "shadow_note_impl_premise": ("WMTM_PC_SHADOW_NOTE_IMPL_PREMISE", bool, False, None),  # t-2026-11-17-wmtm-impl-premise-proving step 1: master_ops also asks note-implication conclusions instantiated for same-note candidate entities when the premise is not stated literally (PeTTaChainer proves the premise)
    "shadow_note_impl_cands": ("WMTM_PC_SHADOW_NOTE_IMPL_CANDS", int, 8, None),  # t-2026-11-17-wmtm-impl-premise-proving: candidate cap per implication direction
    "shadow_label_replace": ("WMTM_PC_SHADOW_LABEL_REPLACE", bool, False, None),  # t-2026-11-17-wmtm-steps-3-5 step 4: master_ops plan() lets a later re-issued statement under a repeated label (blocks revision-needed) replace the earlier one; default off
    "improvise_shadow":    ("WMTM_IMPROVISE_SHADOW", bool, False, None),        # t-2026-12-09-wmtm-improvise-shadow: separate shadow worker re-parses live sent1 notes with --mode improvise into its own store (task share); live path untouched
    "improvise_shadow_dir": ("WMTM_IMPROVISE_SHADOW_DIR", str, "", None),       # t-2026-12-09-wmtm-improvise-shadow: shadow store (default <memory>/_wmtm_shadow/improvise_shadow); refused inside parse_live_dir
    "shadow_reference_time": ("WMTM_PC_SHADOW_REFERENCE_TIME", bool, False, None),  # t-2026-11-17-wmtm-steps-3-5 step 5: master_ops passes each note's date (origin_timestamp, else created_at; UTC ISO) to block_records as reference_time; default off
    "shadow_rules":        ("WMTM_PC_SHADOW_RULES", bool, True, None),           # P4: add parser Implication rules (flat Member classes) to the shadow KB
    "shadow_nwdef":        ("WMTM_PC_SHADOW_NWDEF", bool, True, None),           # P4 rev5: add nwdef_* defining rules for narrowed classes (False: leave out, upstream R2 lowers c)
    "shadow_normalise":    ("WMTM_PC_SHADOW_NORMALISE", bool, True, None),       # t-2026-11-10: parse_normalise layer before the KB build (Narrow anywhere, Premises/Conclusions, unrecognised shapes counted)
    "shadow_skolem_goals": ("WMTM_PC_SHADOW_SKOLEM_GOALS", bool, False, None),
    "shadow_scoped_witness_goals": ("WMTM_PC_SHADOW_SCOPED_WITNESS_GOALS", bool, True, None),   # P4 rev3: sk_<x>__i_<note> goals allowed
    "shadow_goal_rank":    ("WMTM_PC_SHADOW_GOAL_RANK", bool, True, None),       # Track N: Design A ranked goal pool (off = Track M 2-step goals)
    "shadow_max_hops":     ("WMTM_PC_SHADOW_MAX_HOPS", int, 3, None),            # Track N: longest chain in the pool (derivation steps)
    "shadow_induction":    ("WMTM_PC_SHADOW_INDUCTION", bool, False, None),      # t-2026-11-11: propose (Inheritance A B) goals from shared Member instances
    "shadow_induction_min": ("WMTM_PC_SHADOW_INDUCTION_MIN", int, 3, None),      # t-2026-11-11: min shared instances for an induction goal
    "class_links":         ("WMTM_CLASS_LINKS", bool, False, None),               # t-2026-11-24-wmtm-p01-class-links: shadow pass wmtm/class_links.py adds parse-supported Inheritance + Member links (off = untouched)
    "shadow_question_goals": ("WMTM_PC_SHADOW_QUESTION_GOALS", bool, False, None),   # t-2026-11-24-wmtm-p05-questions-goals: master_ops turns each parsed question (sph question family) into PeTTaChainer goals; answers admitted only when proved
    "reasoner_conf_floor": ("WMTM_REASONER_CONF_FLOOR", float, 0.0, None),   # t-2026-11-24-wmtm-p05-questions-goals R-10: admission drops conclusions with engine confidence below this (0 = off)
    "class_links_identity": ("WMTM_CLASS_LINKS_IDENTITY", bool, False, None),     # t-2026-11-26-wmtm-p01a: R4 identity_member in class_links (needs class_links on; off = p01 output unchanged)
    "shadow_min_hops":     ("WMTM_PC_SHADOW_MIN_HOPS", int, 1, None),            # Track N: only ask goals needing >= N steps
    "shadow_goal_weights": ("WMTM_PC_SHADOW_GOAL_WEIGHTS", str, "2,1,1,0.5", None),  # Track N: w_req,w_depth,w_info,w_sti
    "shadow_timeout_s":    ("WMTM_PC_SHADOW_TIMEOUT", float, 2.0, None),
    "shadow_chain_k":      ("WMTM_PC_SHADOW_CHAIN_K", int, 0, None),             # t-2026-11-24-wmtm-r02-chaining: master_ops goal generation chains up to k steps (rule conclusions as premises, Member/Inheritance class links); 0/1 = off
    "shadow_chain_max_per_note": ("WMTM_PC_SHADOW_CHAIN_MAX_PER_NOTE", int, 30, None),  # t-2026-11-24-wmtm-r02-chaining: cap on new chained goals per note
    "shadow_chain_no_coref": ("WMTM_PC_SHADOW_CHAIN_NO_COREF", bool, False, None),  # t-2026-11-24-wmtm-r02-chaining: chained steps (>=2) never apply rules that read Coref
    "shadow_chain_budget_s": ("WMTM_PC_SHADOW_CHAIN_BUDGET", float, 10.0, None),  # t-2026-11-24-wmtm-r02-chaining: wall budget for chaining steps 2..k
    "shadow_budget_s":     ("WMTM_PC_SHADOW_BUDGET", float, 20.0, None),
    "shadow_kb_cache":     ("WMTM_PC_SHADOW_KB_CACHE", bool, False, None),       # t-2026-12-01-wmtm-prequery-cache: reuse the warmed KB (fork-server, workers/pc_kbcache.py); off = fresh child per cycle
    "shadow_kb_cache_idle_s": ("WMTM_PC_SHADOW_KB_CACHE_IDLE", float, 3600.0, None),  # t-2026-12-01-wmtm-prequery-cache: cache server exits after this long without a request
    "shadow_kb_note_image": ("WMTM_PC_SHADOW_KB_NOTE_IMAGE", bool, False, None),  # t-2026-12-02-wmtm-prequery-note-diff-v2: fork from a warmed image holding stable expensive note groups (needs shadow_kb_cache); off = base image only
    "shadow_kb_note_image_min_s": ("WMTM_PC_SHADOW_KB_NOTE_IMAGE_MIN_S", float, 0.2, None),  # t-2026-12-02-wmtm-prequery-note-diff-v2: a note group goes into the image if its measured load time is at least this
    "shadow_kb_note_image_pool": ("WMTM_PC_SHADOW_KB_NOTE_IMAGE_POOL", int, 2, None),  # t-2026-12-02-wmtm-prequery-note-diff-v2: at most this many note images alive (oldest evicted)
    "shadow_kb_note_image_fracs": ("WMTM_PC_SHADOW_KB_NOTE_IMAGE_FRACS", str, "", None),  # t-2026-12-02-wmtm-prequery-stable-order: note images at these prefix lengths (shares of the cycle's note groups, e.g. "0.25,0.5,0.75,1"); "" = one image up to the last expensive group
    "shadow_note_stable_order": ("WMTM_PC_SHADOW_NOTE_STABLE_ORDER", bool, False, None),  # t-2026-12-02-wmtm-prequery-stable-order: master_ops notes keep last cycle's order, new notes appended (state file note_order.json in the shadow out dir); off = parse-cache order
    "shadow_steps":        ("WMTM_PC_SHADOW_STEPS", int, 30, None),
    # F1 §11: warm-up limit of the inner PeTTaChainer child.  Measured on pop-os (8 cores) at worker priority
    # (nice 19 + SCHED_IDLE): idle p50 3.0 s / max 3.4 s; 8 CPU spinners (load1 3.9-12.3) n=10 max 54.4 s, review 6
    # saw 62 s at the old 60 s limit.  120 s = ~2x the loaded worst case.
    "shadow_warm_timeout_s": ("WMTM_PC_SHADOW_WARM_TIMEOUT", float, 120.0, None),
    "shadow_min_interval_s": ("WMTM_PC_SHADOW_MIN_INTERVAL", float, 300.0, None),
    "same_turn_reasoning": ("WMTM_SAME_TURN_REASONING", bool, False, None),   # t-2026-12-14-wmtm-r08-same-turn-conclusions: cycle() waits up to same_turn_wait_s for the worker it just launched, then admits its conclusions in the same turn (off = 1-turn lag)
    "same_turn_wait_s":    ("WMTM_SAME_TURN_WAIT", float, 3.0, None),        # t-2026-12-14-wmtm-r08-same-turn-conclusions: wall cap on that wait (s)
    # Track P: recall/context plumbing (wmtm/context.py).  Each switch off = the rc2 behaviour.
    "forget_one_rule":     ("WMTM_FORGET_ONE_RULE", bool, True, None),   # F1 §9: every path records evictions in the forgetting log
    # M-12 (S2; design s7.1a/s10 sti_boost_on_use): relevance stimulus is a fixed amount, not (top STI + 1); off by default
    "bounded_stimulus":    ("WMTM_BOUNDED_STIMULUS", bool, False, None),
    "stimulus_max":        ("WMTM_STIMULUS_MAX", float, 10.0, None),          # boost of the best-matching resident
    "attention_rescale_limit": ("WMTM_ATTENTION_RESCALE_LIMIT", float, 1000.0, None),  # tier max above this -> rescaled to stimulus_max (legacy state)
    # M-05 (S2 design part a; design s7.1c/s7.1b/s10/s12.1): composite capacity eviction (wmtm/eviction.py), off by default
    "composite_eviction":  ("WMTM_COMPOSITE_EVICTION", bool, False, None),
    "eviction_weights":    ("WMTM_EVICTION_WEIGHTS", str, "0.4,0.4,0.2", None),     # w_sti, w_util, w_lti (s7.1c)
    "derived_eviction_penalty": ("WMTM_DERIVED_EVICTION_PENALTY", float, 1.5, None),  # s10: derived composite / this
    "eviction_min_utility": ("WMTM_EVICTION_MIN_UTILITY", float, 2.0, None),      # s10/s7.1b: keep + reset age above this
    "eviction_grace_cycles": ("WMTM_EVICTION_GRACE_CYCLES", int, 2, None),      # S2X-3: fresh items ranked last this long
    # t-2026-12-09-wmtm-derived-grace: derived (reasoner) items only; both off by default (0 = pre-change behaviour)
    "derived_grace_cycles": ("WMTM_DERIVED_GRACE_CYCLES", int, 0, None),     # derived: grace = max(this, eviction_grace_cycles)
    "derived_start_utility": ("WMTM_DERIVED_START_UTILITY", float, 0.0, None),  # derived: utility credit at admission
    # M-02 (S2 design part a; design s3.5/s12.1): utility measures use (echo, reasoned from), not display; off by default
    # t-2026-12-21-omega-collapse-wmtm-turnover (F4): off by default (off = eb34fb6 behaviour).  On: a displayed item
    # is not counted as used (no record_use, so no _reinforce +2), and re-admitting a resident only lifts its STI to
    # the admit value (max), with no boost/consolidation, so residents cannot outbid new turns without bound.
    "wm_turnover":         ("WMTM_WM_TURNOVER", bool, False, None),
    "wm_turnover_share":   ("WMTM_WM_TURNOVER_SHARE", float, 0.5, None),   # R2: part of capacity kept for the newest messages
    "wm_turnover_show_share": ("WMTM_WM_TURNOVER_SHOW_SHARE", float, 0.5, None),   # R6: part of the shown lines for recalled items
    "usefulness_signal":   ("WMTM_USEFULNESS_SIGNAL", bool, False, None),
    "utility_display_weight": ("WMTM_UTILITY_DISPLAY_WEIGHT", float, 0.0, None),   # per display (shown_count)
    "utility_half_life":   ("WMTM_UTILITY_HALF_LIFE", float, 20.0, None),         # ticks; recency decay of uses
    "utility_age_penalty": ("WMTM_UTILITY_AGE_PENALTY", float, 0.02, None),       # per tick alive (s3.5 age term)
    # M-03 (ii) + M-11 (S2 design part a; design s7.2/s10): write back / promote at eviction, off by default.  On: every
    # evicted item is judged by the writeback selector when it leaves WMTM (s10 thresholds below), PeTTaChainer
    # conclusions included (in place of the reasoner_writeback filter); the active-set scan is not run.
    "eviction_writeback":  ("WMTM_EVICTION_WRITEBACK", bool, False, None),
    "writeback_min_age":   ("WMTM_WRITEBACK_MIN_AGE", int, 10, None),             # s10 writeback_survival_cycles
    "writeback_min_utility": ("WMTM_WRITEBACK_MIN_UTILITY", float, 3.0, None),    # s10 writeback_utility_threshold
    "promotion_min_age":   ("WMTM_PROMOTION_MIN_AGE", int, 20, None),             # s10 promotion_survival_cycles
    "promotion_min_utility": ("WMTM_PROMOTION_MIN_UTILITY", float, 5.0, None),    # s10 promotion_utility_threshold
    "recall_relevance_floor": ("WMTM_RECALL_RELEVANCE_FLOOR", float, 0.1, None),  # design s8.2: recall drops score <= floor
    "recall_budget":       ("WMTM_RECALL_BUDGET", int, 10, None),         # design s8.3/s10: max new recalled items per cycle; <= 0 = no budget
    # t-2026-11-11-wmtm-spread-seeds-probe: where recall's spreading activation starts (design s3.3 / s8.1b).
    # all = every resident (the behaviour before the flag); focus = top 50% of residents by STI (s9.2 "attention
    # focus"); turn = this turn's keyword-matched clusters + the request item.  Invalid = the default.
    # Default turn since t-2026-11-13-wmtm-spread-seed-default (was all); all and focus stay selectable.
    "recall_spread_seeds": ("WMTM_RECALL_SPREAD_SEEDS", str, "turn", None),
    # t-2026-11-13-wmtm-spread-seed-sweep: extra seeds for recall_spread_seeds=turn only (ignored by all/focus), the top
    # x% of residents by STI (ceil(n*x/100), as focus does for 50).  fallback = only on turns where no cluster matches
    # the query by keyword (E's empty-seed turns); add = on every turn.  0 = off; clamped to 0..100; invalid = the
    # default.  Both set: a no-match turn uses the larger of the two.
    # t-2026-11-13-wmtm-spread-seed-default: the default is the sweep's arm P10 = turn + add 10 (this turn's matches +
    # the top 10% most active on every turn; was 0 = plain turn).  ADD_PCT=0 gives plain turn (E); FALLBACK_PCT=x with
    # ADD_PCT=0 gives the fallback rule.
    "recall_spread_fallback_pct": ("WMTM_RECALL_SPREAD_FALLBACK_PCT", float, 0.0, None),
    "recall_spread_add_pct": ("WMTM_RECALL_SPREAD_ADD_PCT", float, 10.0, None),
    # M-09 (t-2026-11-27-wmtm-m09-semantic-recall; design s3.3 step 1, s8.1a): fuse keyword recall with a sentence-
    # embedding ranking (embed_index.rank + rrf).  Off by default until a shadow run shows it helps; with it off
    # sentence-transformers/torch are never imported.  On without the optional extra or the cached pinned model =
    # keyword-only (logged once), never a download.  min_sim: cosine a cluster found only by embedding must exceed.
    "recall_semantic":     ("WMTM_RECALL_SEMANTIC", bool, False, None),
    "recall_semantic_min_sim": ("WMTM_RECALL_SEMANTIC_MIN_SIM", float, 0.6, None),
    # M-06 (t-2026-12-02-wmtm-m06-lti-recall; design s3.3 step 2, s7.1c, s8.1c): long-term importance in recall.
    # writeback_lti: write the item's attention.lti as (WMTMLTI <cluster> <x>) on writeback / eviction writeback.
    # recall_lti_weight: score term w * min(log10(1 + lti), cap), added only to a cluster that already matches the
    # query or the graph (score > 0); 0 = no term (ranking unchanged).  cap bounds it (8 = live values up to 1e8).
    "writeback_lti":       ("WMTM_WRITEBACK_LTI", bool, False, None),
    "recall_lti_weight":   ("WMTM_RECALL_LTI_WEIGHT", float, 0.0, None),
    "recall_lti_cap":      ("WMTM_RECALL_LTI_CAP", float, 8.0, None),
    "recall_skip_noise":   ("WMTM_RECALL_SKIP_NOISE", bool, False, None),  # S2X-4: recall skips what cleanup Tier 0 evicts (on in s2_all)
    "cleanup_protect_recent": ("WMTM_CLEANUP_PROTECT_RECENT", bool, True, None),  # stale cleanup spares fresh recalls
    "cleanup_grace_turns": ("WMTM_CLEANUP_GRACE_TURNS", int, 10, None),   # ... recalled/relevant within N cycles
    "cleanup_grace_s":     ("WMTM_CLEANUP_GRACE_S", float, 1800.0, None), # ... or within N seconds
    "context_rank":        ("WMTM_CONTEXT_RANK", bool, True, None),       # block ranked by request relevance + STI
    "context_rank_weights": ("WMTM_CONTEXT_RANK_WEIGHTS", str, "0.7,0.3", None),  # w_rel, w_sti (both normalised 0-1)
    "context_item_chars":  ("WMTM_CONTEXT_ITEM_CHARS", int, 600, None),   # per item cap (rc2: 200); share = total/items
    "context_total_chars": ("WMTM_CONTEXT_TOTAL_CHARS", int, 6000, None), # all item texts together (rc2: <= 3000)
    "context_max_items":   ("WMTM_CONTEXT_MAX_ITEMS", int, 15, None),
    "context_min_request_items": ("WMTM_CONTEXT_MIN_REQUEST_ITEMS", int, 5, None),  # best-matching items always shown
    "context_min_score":   ("WMTM_CONTEXT_MIN_SCORE", float, 0.2, None),  # with a known request: hide weaker filler
    "context_recent_focus": ("WMTM_CONTEXT_RECENT_FOCUS", int, 2, None),  # notes below the floor shown as recent focus
    "request_item":        ("WMTM_REQUEST_ITEM", bool, True, None),       # admit the request as a source_type=user item
    "request_item_chars":  ("WMTM_REQUEST_ITEM_CHARS", int, 600, None),
    "hooks_on_automated":  ("WMTM_HOOKS_ON_AUTOMATED", bool, True, None),
    "runtime_dir":         ("WMTM_RUNTIME_DIR", str, "", _D),
    "shadow_dir":          ("WMTM_PC_SHADOW_DIR", str, "", _D),
    "semparse_dir":        ("WMTM_SEMPARSE_DIR", str, "", _D),
    "petta_dir":           ("WMTM_PC_PETTA", str, "petta-3681b9b", _V),
    "pettachainer_dir":    ("WMTM_PC_VENDOR", str, "pettachainer-bdae8d7e", _V),
    "semparse_hitl":       ("WMTM_SEMPARSE_HITL", str, "semparse-hitl-f44d7b74", _V),
    "semparse_mode":       ("WMTM_SEMPARSE_MODE", str, "catalog", None),
    "semparse_prompt":     ("SEMPARSE_PROMPT", str, "semparse-hitl-f44d7b74/templates/generated/PROMPT_CATALOG.txt", _V),
    "semparse_prompt_sha256": ("WMTM_SEMPARSE_PROMPT_SHA256", str, SEMPARSE_PROMPT_SHA256, None),
    "swipl_bin":           ("WMTM_SWIPL_BIN", str, "", _V),
    "llm_env_file":        ("WMTM_LLM_ENV_FILE", str, "", _V),
    "python":              ("WMTM_WORKER_PYTHON", str, "", None),
    "worker_nice":         ("WMTM_WORKER_NICE", int, 19, None),
    "worker_sched_idle":   ("WMTM_WORKER_SCHED_IDLE", bool, True, None),
    "worker_prio_refresh_s": ("WMTM_WORKER_PRIO_REFRESH", float, 1.0, None),   # Track P: 1 s (was 5 s; the host scheduler resets it)
    "worker_mem_mb":       ("WMTM_WORKER_MEM_MB", int, 3072, None),
    "jsonl_max_bytes":     ("WMTM_JSONL_MAX_BYTES", int, 10_000_000, None),
    "cache_max_bytes":     ("WMTM_SEMPARSE_CACHE_MAX_BYTES", int, 20_000_000, None),
    # M-07: forgetting-log window (records); keys pruned from it stay forgotten (forgetting_log._PrunedKeys)
    "forgetting_log_max":  ("WMTM_FORGETTING_LOG_MAX", int, 500, None),
    # M-04 (S2 design part a; design s7.1d/s10/s12.4): contradiction resolution at derived admission, off by default.
    # Idea from Khellar Crawford's Parser Clerk (built from scratch in wmtm).  Same conflict key, opposite polarity:
    # the higher-confidence belief stays (confidence x contradiction_penalty), the other is refused / evicted.
    "contradiction_resolution": ("WMTM_CONTRADICTION_RESOLUTION", bool, False, None),
    "contradiction_penalty": ("WMTM_CONTRADICTION_PENALTY", float, 0.5, None),            # s10 contradiction_penalty
    # ASSUMPTION (not in the design): recalled / user items carry no confidence; they count as this value.
    "contradiction_recalled_confidence": ("WMTM_CONTRADICTION_RECALLED_CONFIDENCE", float, 0.8, None),
    # E-07 (with M-04): statement-level corrections in the journal, newer supersedes older (wmtm/corrections.py), off.
    "statement_corrections": ("WMTM_STATEMENT_CORRECTIONS", bool, False, None),
    # t-2026-12-12-wmtm-m04-e07-v2 (idea from Khellar Crawford's Parser Clerk, E-07/M-04), both off by default:
    # E-07 v2: real cue forms ("Correction: <new>, not <old>"), window over journal notes only, subject+slot match.
    "statement_corrections_v2": ("WMTM_STATEMENT_CORRECTIONS_V2", bool, False, None),
    # t-2026-12-12-wmtm-e07-v3 (idea from Khellar Crawford's Parser Clerk, E-07), off by default:
    # E-07 v3: v2 plus window fix (notes with no statements are not counted in WINDOW), cue and X03 fixes.
    "statement_corrections_v3": ("WMTM_STATEMENT_CORRECTIONS_V3", bool, False, None),
    # M-04 value supersession: a newer statement with the same subject and functional slot and a different value
    # retires the older one (wmtm/supersession.py).
    "value_supersession": ("WMTM_VALUE_SUPERSESSION", bool, False, None),
    # t-2026-12-22-omega-collapse-t3: agenda atoms as typed WMTM items + WMTM.credit() wages (docs/drive-items.md), off.
    "agenda_items": ("WMTM_AGENDA_ITEMS", bool, False, None),
    "agenda_credit_cap": ("WMTM_AGENDA_CREDIT_CAP", float, 5.0, None),       # max STI credit per item per round
    "agenda_sti_ceiling": ("WMTM_AGENDA_STI_CEILING", float, 100.0, None),   # credit never lifts STI above this
}


def _coerce(typ, v):
    if typ is bool:
        if isinstance(v, bool):
            return v
        if isinstance(v, (int, float)):
            return bool(v)
        s = str(v).strip().lower()
        if s in ("1", "true", "yes", "on"):
            return True
        if s in ("0", "false", "no", "off", ""):
            return False
        raise ValueError(v)
    if typ is int:
        if isinstance(v, bool):
            raise ValueError(v)
        return int(v)
    if typ is float:
        if isinstance(v, bool):
            raise ValueError(v)
        return float(v)
    if typ is dict:
        if isinstance(v, str):
            v = json.loads(v)
        if not isinstance(v, dict):
            raise ValueError(v)
        return dict(v)
    if not isinstance(v, str):
        raise ValueError(v)
    return v


def read_flags_file(state_dir):
    """-> (dict, info).  Never raises; a bad file is reported in info and treated as absent."""
    info = {"flags_file": None, "loaded": False}
    if not state_dir:
        return {}, info
    path = os.path.join(str(state_dir), FLAGS_FILENAME)
    info["flags_file"] = path
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}, info
    except (OSError, ValueError) as e:
        info["error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
        return {}, info
    if not isinstance(data, dict):
        info["error"] = "flags file is not a JSON object"
        return {}, info
    info["loaded"] = True
    return data, info


def resolve(state_dir=None, environ=None):
    """Effective runtime config for one cycle: defaults < flags file < env.  Never raises."""
    env = os.environ if environ is None else environ
    raw, info = read_flags_file(state_dir)
    cfg, bad = {}, []
    for key, (ename, typ, default, _) in SPEC.items():
        val = dict(default) if isinstance(default, dict) else default
        if key in raw:
            try:
                val = _coerce(typ, raw[key])
            except (TypeError, ValueError):
                bad.append(key)
        ev = env.get(ename)
        if ev is not None and ev != "":
            try:
                val = _coerce(typ, ev)
            except (TypeError, ValueError):
                bad.append(ename)
        cfg[key] = val
    if bad:
        info["invalid"] = bad
    unknown = sorted(k for k in raw if k not in SPEC and not k.startswith("_"))
    if unknown:
        info["unknown_keys"] = unknown
    sd = os.path.abspath(str(state_dir)) if state_dir else None

    def path(key):
        v = cfg[key]
        if not v:
            return ""
        v = os.path.expanduser(v)
        if os.path.isabs(v):
            return v
        base = VENDOR_ROOT if SPEC[key][3] == _V else (sd or DIST_ROOT)
        return os.path.normpath(os.path.join(base, v))

    for key, (_, _, _, base) in SPEC.items():
        if base:
            cfg[key] = path(key)
    if not cfg["runtime_dir"]:
        cfg["runtime_dir"] = os.path.join(sd, RUNTIME_SUBDIR) if sd else os.path.join(DIST_ROOT, ".local-data")
    cfg["shadow_dir"] = cfg["shadow_dir"] or os.path.join(cfg["runtime_dir"], "pc_shadow")
    cfg["semparse_dir"] = cfg["semparse_dir"] or os.path.join(cfg["runtime_dir"], "semparse_cache")
    cfg["python"] = cfg["python"] or sys.executable
    cfg["parse_cap_per_hour"] = max(0, cfg["parse_cap_per_hour"])
    for k in ("parse_share_live_per_hour", "parse_share_tasks_per_hour"):
        cfg[k] = max(0, cfg[k])
    cfg["parse_role"] = str(cfg["parse_role"] or "task").strip().lower()
    if cfg["parse_role"] not in ("live", "task"):
        info.setdefault("invalid", []).append("parse_role"); cfg["parse_role"] = "task"
    cfg["parse_budget_dir"] = os.path.abspath(os.path.expanduser(cfg["parse_budget_dir"])) if cfg["parse_budget_dir"] else ""
    cfg["reasoner"] = str(cfg["reasoner"] or "").strip().lower()
    if cfg["reasoner"] and cfg["reasoner"] not in ("pettachainer", "off"):
        info.setdefault("invalid", []).append("reasoner"); cfg["reasoner"] = "off"
    cfg["state_dir"] = sd
    cfg["_source"] = info
    return cfg


def write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)
    os.replace(tmp, path)


def load_worker_config(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------ JSONL size cap
def rotate_jsonl(path, max_bytes):
    """If path is larger than max_bytes, move it to path.1 (replacing the previous .1).  Total <= ~2x cap."""
    try:
        if max_bytes and max_bytes > 0 and os.path.getsize(path) > max_bytes:
            os.replace(path, path + ".1")
            return True
    except OSError:
        pass
    return False


def append_jsonl(path, rec, max_bytes=None):
    rotate_jsonl(path, max_bytes)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


# ------------------------------------------------------------------ workers
def apply_mem_cap(mb):
    """Worker side: cap this process (and children) to mb MB of address space.  0/None = no cap."""
    if not mb or mb <= 0:
        return None
    import resource
    lim = int(mb) * 1024 * 1024
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        if hard != resource.RLIM_INFINITY:
            lim = min(lim, hard)
        resource.setrlimit(resource.RLIMIT_AS, (lim, hard))
        return lim
    except (ValueError, OSError):
        return None


def _tids(pid="self"):
    try:
        return [int(t) for t in os.listdir("/proc/%s/task" % pid)]
    except (OSError, ValueError):
        return [0]


def _descendants(pid):
    """pid's descendant processes (via /proc/<pid>/task/*/children); [] if unknown."""
    out, todo = [], [pid]
    while todo:
        p = todo.pop()
        for t in _tids(p):
            try:
                with open("/proc/%d/task/%d/children" % (p, t)) as fh:
                    kids = [int(x) for x in fh.read().split()]
            except (OSError, ValueError):
                continue
            for k in kids:
                if k not in out:
                    out.append(k); todo.append(k)
    return out


def priority_of(tid=0):
    """-> {"nice": n, "policy": "idle"|"batch"|"other"|...} for one thread/process (0 = calling thread)."""
    out = {}
    try:
        out["nice"] = os.getpriority(os.PRIO_PROCESS, tid)
    except OSError:
        pass
    try:
        pol = os.sched_getscheduler(tid)
        out["policy"] = {getattr(os, "SCHED_IDLE", -1): "idle", getattr(os, "SCHED_BATCH", -2): "batch",
                         os.SCHED_OTHER: "other"}.get(pol, str(pol))
    except OSError:
        pass
    return out


def _apply_priority(cfg, tid):
    """Set nice + SCHED_IDLE on one thread/process (Linux: both are per-thread).  -> True if it had drifted."""
    drift = False
    try:
        want = int(cfg.get("worker_nice", 19))
        if os.getpriority(os.PRIO_PROCESS, tid) < want:
            drift = True
            os.setpriority(os.PRIO_PROCESS, tid, want)
    except (OSError, ValueError, TypeError):
        pass
    if cfg.get("worker_sched_idle", True) and hasattr(os, "SCHED_IDLE"):
        try:
            if os.sched_getscheduler(tid) != os.SCHED_IDLE:
                drift = True
                os.sched_setscheduler(tid, os.SCHED_IDLE, os.sched_param(0))
        except OSError:
            pass
    return drift


def lower_priority(cfg, children=False):
    """Worker side, called in the child itself at startup: make this process (every thread; with children=True
    also its descendants) background-only.  `nice` alone is not enough on hosts whose scheduler daemon rewrites
    nice values and policy (system76-scheduler re-assigns e.g. nice 12 / SCHED_OTHER to system.slice processes
    every refresh); SCHED_IDLE only gets CPU no other task wants.  -> the *actual* {"nice", "policy"} afterwards;
    never raises."""
    try:
        pids = _tids("self") + (_descendants(os.getpid()) if children else [])
        for t in pids:
            _apply_priority(cfg, t)
    except Exception:
        pass
    return priority_of(0)


class PriorityGuard:
    """Re-asserts lower_priority() every cfg["worker_prio_refresh_s"] seconds from a daemon thread (covering the
    worker's threads and child processes), because a scheduler daemon can reset it mid-run.  Records what it saw:
    start()/stats() -> {"nice", "policy", "resets", "checks"}; stats() also re-reads the actual values (pass it to
    the worker's output record).  never raises."""

    def __init__(self, cfg):
        self.cfg = dict(cfg or {})
        self.interval = float(self.cfg.get("worker_prio_refresh_s", 1.0) or 0)
        self.resets = 0
        self.checks = 0
        self.start_prio = {}
        self._stop = None

    def check(self):
        try:
            self.checks += 1
            hit = False
            for t in _tids("self") + _descendants(os.getpid()):
                hit = _apply_priority(self.cfg, t) or hit
            if hit:
                self.resets += 1
        except Exception:
            pass

    def start(self):
        self.start_prio = lower_priority(self.cfg)
        if self.interval > 0:
            import threading
            self._stop = threading.Event()

            def loop():
                while not self._stop.wait(self.interval):
                    self.check()
            th = threading.Thread(target=loop, name="wmtm-prio-guard", daemon=True)
            th.start()
            _apply_priority(self.cfg, getattr(th, "native_id", 0) or 0)
        return dict(self.start_prio)

    def stats(self):
        end = priority_of(0)                             # what the scheduler left us with at the end of the run
        self.check()                                     # (counted as a reset if it had drifted)
        out = dict(self.start_prio)
        out["end"] = end
        out["resets"] = self.resets
        out["checks"] = self.checks
        return out

    def stop(self):
        if self._stop is not None:
            self._stop.set()


def worker_env(cfg, base=None):
    env = dict(os.environ if base is None else base)
    env["PYTHONPATH"] = DIST_ROOT + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    if cfg.get("swipl_bin"):
        env["PATH"] = cfg["swipl_bin"] + os.pathsep + env.get("PATH", "")
    if cfg.get("petta_dir"):
        env["PETTA_PATH"] = cfg["petta_dir"]
    return env


def spawn_worker(cfg, module, args, pidfile):
    """Start `python -m <module> args` detached (new session), niced, from DIST_ROOT.  Returns pid.  Never waits."""
    import subprocess
    cmd = [cfg.get("python") or sys.executable, "-u", "-m", module] + list(args)
    pre = ["nice", "-n", str(int(cfg.get("worker_nice", 19)))]
    if cfg.get("worker_sched_idle", True) and os.path.exists("/usr/bin/chrt"):
        pre = ["/usr/bin/chrt", "-i", "0"] + pre      # idle from exec on; the worker re-asserts it itself
    if os.path.exists("/usr/bin/ionice"):
        pre += ["ionice", "-c", "3"]
    p = subprocess.Popen(pre + cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=DIST_ROOT, env=worker_env(cfg), start_new_session=True, close_fds=True)
    with open(pidfile, "w") as fh:
        fh.write(str(p.pid))
    return p.pid


def _proc_state(pid):
    """-> (state letter, cmdline) from /proc, or (None, "") if unknown."""
    try:
        with open("/proc/%d/stat" % pid) as fh:
            st = fh.read().rsplit(")", 1)[1].split()[0]
        with open("/proc/%d/cmdline" % pid, "rb") as fh:
            cmd = fh.read().replace(b"\0", b" ").decode("utf-8", "replace")
        return st, cmd
    except (OSError, IndexError):
        return None, ""


def busy(pidfile, max_age=None):
    """True if the worker named in pidfile is still running.  A zombie counts as finished.  A worker older than
    max_age seconds (pidfile mtime) is presumed hung: its process group is SIGKILLed and False is returned."""
    try:
        with open(pidfile) as fh:
            pid = int(fh.read().strip())
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    st, cmd = _proc_state(pid)
    if st == "Z":
        return False
    if max_age:
        try:
            age = time.time() - os.path.getmtime(pidfile)
        except OSError:
            age = 0
        if age > max_age and "wmtm.workers." in cmd:
            try:
                os.killpg(pid, 9)
            except OSError:
                pass
            return False
    return True
