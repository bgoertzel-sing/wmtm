## Summary

The order was to build M-03 (ii) with M-11: write back and promote items when they leave working memory, behind one switch that is off by default, with the design s10 thresholds (promotion at 20 cycles and utility 5.0, writeback at 10 cycles and 3.0), PeTTaChainer conclusions included. Then run it in shadow over the S1 notes and say what it would promote, and whether those are real conclusions or trivial echoes. It is built on branch hive/t-2026-11-30-wmtm-m03-promotion (base wmtm main 9ae53b4, which includes M-02). The switch is `eviction_writeback`. With it on, the GAP-4 test and a new s7.2 replay pass: an above-threshold PeTTaChainer item pushed out by capacity overflow is written exactly once, also across snapshot and restore; a below-threshold item is not written. With it off, behaviour is identical to main: the full suite passes (base 1703 passed, branch 1717 passed, both 72 skipped and 4 xfailed), and four frozen replays on pop-os give byte-identical writes, evictions, final items and final state sha256.

The shadow answer is that **M-11 would promote nothing: 0 promotions in all 7 runs**. Every S1 PeTTaChainer conclusion that was admitted (34 distinct) was evicted within the same user turn, at age 0 and utility 0, and none was ever displayed. They enter at STI about 1.0 to 1.2, while recalled notes enter at up to 10, so any capacity overflow removes them first. I judged all 34 candidates myself, and none is a real conclusion. All are trivial echoes of one source note: role restatements (10), within-note part-of or cause chains (5), status restatements of what the note itself marks as superseded or contradicted (T3, 4; e.g. e8456a282ace), noise categories (T4, 11; e.g. 8bb9a8e1ca3e, afdd0336b5f6), and empty types (T5, 4; e.g. 52a2011ab4a2). The 7 derived items already in the frozen live states are also trivial. M-03 (ii) would write back 0 to 118 recalled items per run, each exactly once, and **every one is an exact copy of a note that is already in the journal**. So turning the switch on today would add copies to long-term memory, not conclusions. It stays off. One finding on main needs a decision soon. The writeback that is live now does not remember what it has written, so it writes the same notes again on every turn. The journal copy of 30 Nov holds 15,841 such copies (Episode clusters) of only 312 notes, up to 434 copies of one note. That is 33 MB of the 44 MB journal. Fixing it changes flag-off behaviour, so it is a separate task (proposals below).

Supersedes: t-2026-11-30-wmtm-m03-promotion

This revision (t-2026-12-01-wmtm-m03-scrub) replaces the quoted conclusion wording of the first version with T-codes and content-sha256 prefixes (full keys in judgments.tsv), and in shadow_report.md the one S1 rule id that spelled out a conclusion with `kind__3ed83b9c88` (sha256 prefix of that rule id); nothing else changed.

## Question

With the switch on, are evicted items that meet the s10 thresholds written back or promoted exactly once, PeTTaChainer conclusions included? Is behaviour with the switch off exactly as today? In shadow, what would it promote, and are those real conclusions or trivial echoes?

## What changed (code)

Branch `hive/t-2026-11-30-wmtm-m03-promotion`, base `9ae53b4` (wmtm main with PR 66, M-02). Commits 4eb1e2a (code and tests), 4a3cee6 and 3c6b715 (replay driver), plus this report.

- **`wmtm/runtime_config.py` and `README.md`:** five new SPEC keys, each with a README row: `eviction_writeback` (bool, default false), `writeback_min_age` 10, `writeback_min_utility` 3.0, `promotion_min_age` 20 and `promotion_min_utility` 5.0 (design s10).
- **`wmtm/writeback.py`:**
  - `eviction_writeback_cfg(cfg)` returns None when the switch is off. An invalid or negative threshold falls back to its s10 value.
  - `WritebackManager.select_evicted` judges an item as it leaves: derived and asserted items (decision 1) are promoted as a DerivedBelief cluster; recalled items are written back as an EnrichmentNote. PeTTaChainer items get the same thresholds as any derived item.
  - `queue_evicted` records the decision at eviction time, and `flush_pending` writes the queue, each id once; a failed append stays queued.
  - `to_dict` and `load_dict` persist the written ids and the queue.
- **`wmtm/orchestrator.py`, switch on:**
  - Every eviction goes through the selector: in `forget_phase` (the STI floor and ForgettingPolicy), in the capacity drain (`drain_pending_evicted`, which `forget_phase` now also runs, so overflow left by direct admits is judged and logged), and in `stale_cleanup`.
  - `_do_writeback` writes the queue in place of the active-set scan, and does not read the `reasoner_writeback` filter.
  - `snapshot_state` adds a key `writeback` (the written ids and the queue). It is present only when the switch is on, or when the restored snapshot already had it.
- **`wmtm/context.py` and `wmtm/pc_admit.py`:** the automated fast path and automated admission copy the `writeback` key back into the state file. `api.py` passes its config to `stale_cleanup`.
- **Tests:**
  - `tests/test_m03_eviction_writeback.py` has 13 tests.
  - In `tests/test_design_s12_gapcheck.py`, the GAP-4 test is parametrised by the switch. `[default_flags]` stays a strict xfail; `[eviction_writeback_on]` passes. Both evict the item by capacity overflow and require exactly one DerivedBelief.
  - GAP-7 and GAP-8 are untouched.
- **`tools/m03_replay.py`:** the frozen replay and shadow driver (the M-02 driver plus S1 injection). It reads a copy of the journal only. Its journal object never writes: it records each would-be write as an id plus sha256.

Choices the order left to me:

1. **Decide at eviction, write at the next full cycle's writeback step (a persisted queue).** The automated fast path, which runs most ticks live, has no journal append. Writing from there would mean opening the journal in the fast path. A decision made on that path is therefore written at the next user turn, with the utility and age it had at eviction.
2. **Stale cleanup (wall clock) is included.** It is an eviction too (design s7.2 "on eviction"). The legacy fast-path branch for `forget_one_rule=false`, a replay-only setting, is not included.
3. **`writeback` stays in the snapshot once present**, even if a later turn reads the switch as off. This way, a turn that never resolves the config cannot drop the written set. A snapshot from main never has the key, so the switch-off state files are unchanged.
4. **Asserted items count as derived** (decision 1 in writeback.py, as before).

## Acceptance

1. **Switch on.** GAP-4 `[eviction_writeback_on]` passes; `[default_flags]` is still a strict xfail. The s7.2 replay `test_s7_2_replay_capacity_overflow_promotes_pc_item_exactly_once` passes:
   - A PeTTaChainer item at age 22 or more and utility 5 or more is evicted by capacity overflow, written once as a DerivedBelief with DerivedFrom lines, and recorded in the forgetting log.
   - A PeTTaChainer item of the same age with utility between 0.5 and 5 is not written.
   - After snapshot and restore (through JSON, a fresh orchestrator), re-admitting and evicting the same id again writes nothing.
   - `test_decided_at_eviction_without_append_written_once_after_restart` covers the case with no append_fn: the decision is queued in the snapshot, the next process writes it once, and a third process writes nothing.
   - `test_fast_path_automated_queues_in_state_file` runs the real fast path with the switch in the flags file: the queue lands in the state file; with the switch off there is no key.
   - Listing: m03_tests_verbose.out.
2. **Full suite.** `python3 -m pytest -q tests` gives, on the base 9ae53b4 worktree, 1703 passed, 72 skipped and 4 xfailed. The branch (3c6b715) gives 1717 passed, 72 skipped and 4 xfailed. The difference is the 13 new tests plus the GAP-4 parameter.
3. **Switch off is identical to main on pop-os.** The same driver ran against the base checkout and the branch checkout (flagoff_diff.out: ALL IDENTICAL). The comparison covers every output field: would-be writes (id and sha256, in order), eviction order with ticks, utility and age, final per-item values, the PeTTaChainer admission records, final state sha256 and utility-record sha256.

| run | evictions | would-be writes (distinct ids) | final state sha256 |
|---|---|---|---|
| R1, 40 x 3 turns | 132 / 132 | 1059 (58) / same | abdcd9b78f4b both |
| R2, 40 x 3 | 69 / 69 | 590 (65) / same | 8056deddef16 both |
| R3, 40 x 3 | 107 / 107 | 376 (58) / same | c865d31a188c both |
| R3 + S1 runs injected, 60 x 3 | 206 / 206 | 537 (55) / same | 55800f8155ec both |

4. **Shadow:** see below. Every would-be write and every M-11 candidate is classified, with counts.

## Shadow (M-11, switch on)

**Inputs.** These are frozen read-only copies (mode 400, private) on pop-os, the same files as M-02, with matching sha256 (private.sha256):
- R1: the live state of 27 Nov;
- R2: the 14 Nov switch backup;
- R3: the live state of 30 Nov, 20:22Z;
- the journal copy of 30 Nov, 20:22Z (59e179eb236e...).

The live journal and the live state were never opened. "S1 notes" means the frozen PeTTaChainer runs of t-2026-11-24-wmtm-s1-shadow-bundle: 5 runs (r1, r2, r3, A0, A1), each an admit.json over the 20 S1 notes, with arm all (the S1 rule set) and arm off (the live rules).

**Driver.** The driver is tools/m03_replay.py with `eviction_writeback=true`, 60 user turns with 3 automated turns after each, seed 7, reasoner off and no parse calls (0 parse-budget files). Before user turns 0, 12, 24, 36 and 48 it does two things:
- it recalls the run's source notes into WMTM from the journal copy;
- it admits the run's conclusions through the production path `pc_admit.admit_on_snapshot` (gate, trivial filter, caps, known and forgotten checks).

The arms are:
- live-like: usefulness_signal and composite_eviction off, as live (R1, R2, R3, R3 with S1 arm off);
- M-05 composite eviction on (R3);
- M-02 usefulness on (R3);
- a rerun of R3 for determinism: identical final state, daaffc0607c6.

**Counts** (shadow_report.md has every row):

| run | PeTTaChainer items (S1 / already in state) | ever displayed | reached age 20 | reached utility 5 | promotions | recalled writebacks (all exact copies of the note) |
|---|---|---|---|---|---|---|
| R1 all | 12 (7 / 5) | 0 | 0 | 0 | 0 | 0 |
| R2 all | 24 (23 / 1) | 0 | 0 | 0 | 0 | 118 |
| R3 all | 16 (15 / 1) | 0 | 0 | 0 | 0 | 38 |
| R3 off (live rules) | 16 (15 / 1) | 0 | 0 | 0 | 0 | 38 |
| R3 all, M-05 on | 21 (20 / 1) | 0 | 0 | 0 | 0 | 34 |
| R3 all, M-02 on | 17 (16 / 1) | 0 | 0 | 0 | 0 | 16 |
| R3 all, rerun | 16 (15 / 1) | 0 | 0 | 0 | 0 | 38 |

**Why nothing is promoted.**
- Every injected conclusion was evicted at age 0 with utility 0.0, in the user turn right after its admission. Many already went during admission, when the next conclusion overflowed the full store.
- Their entry STI is 1.0 to 1.23 (`pc_admit.initial_sti`: 1 + 4 x relevance to the last request). The turn's recall admits notes at max(10 x score, 1), so the conclusions are always the lowest-STI items when capacity overflows.
- The items already in the frozen states (from the live reasoner) were evicted at age 0 to 12 with utility 0.
- None was ever displayed, so not even display-as-use (today's flag-off utility) credits them.
- Design s10 has `novelty_bonus_sti: 5.0` for derived items. It is not implemented.

**Are the candidates real conclusions?** I read all 34 distinct S1 conclusions with their proof and source note, plus the 7 frozen-state items, and judged each one. The text stays in private/shadow/review_candidates.tsv on pop-os; judgments.tsv holds only the sha256 and the code. None is real. Every one has a single source note (one frozen item uses two notes, via coreference), and each restates or mistypes something that note already says:

| code | meaning | S1 (34) | frozen state (7) |
|---|---|---|---|
| T1 role restatement | patient, theme or belongs-to read off the note's own sentence (coref_patient, coref_possession) | 10 | 4 |
| T2 within-note chain | part-of transitivity or a cause link inside one note (partof_trans, becauseof_cause; e.g. 8a60206e6fb5, 650f8d35d5bb) | 5 | 0 |
| T3 status restatement | a status for X where the note itself says SUPERSEDES or CONTRADICTS X (xr_*; 2fbef6e604b1, 11d632680ab5, e8456a282ace, 26388e6385ad). Correct, and perhaps useful for recall down-ranking, but not new | 4 | 0 |
| T4 noise category | an adjective, date or stray word typed as a class (e.g. 8bb9a8e1ca3e, 07c2510fe40a, afdd0336b5f6, 2c6768f7243e, derived-pc_deduction-20712-67b1cd23) | 11 | 1 |
| T5 empty type | true but empty: X typed only as a generic kind (e.g. 52a2011ab4a2, 4c83eea4c734, 16d11bc50665, aefe18c26f5a) | 4 | 2 |

**Writeback (M-03 (ii)).** 282 would-be writes across the runs. Every one was written (none lost), each id exactly once per run. Every one is mechanically an exact copy of the journal note with the same id (`copy-of-note`): the EnrichmentNote carries the note text again, plus utility and age, and no new links (GAP-7). The utilities run from 3.0 to 963, with medians of 6.5 to 91. They are inflated by display counting as use, which is today's flag-off utility; M-02 on (R3) cuts the writes from 38 to 16. The ages are 10 and up.

**Reading.** On the S1 notes, the switch would add 16 to 118 note copies per 60 user turns to long-term memory and promote no conclusion. The candidates it could promote are all trivial today. So the switch should stay off, and turning it on should wait for the points below.

## Finding on main (switch off): repeated writeback

`_written_back` is not persisted on main, and Iter builds a fresh orchestrator every turn. The active-set scan in `_do_writeback` therefore writes every resident recalled item of age 30 or more and utility 2.0 or more again on every user turn. `journal.append` wraps each write as an Episode note whose text is the EnrichmentNote's MeTTa. Evidence:
- **Journal copy of 30 Nov** (journal_enrich_count.out, journal_enrich_wrapper.out): 15,841 of 24,151 clusters are such copies, all `ClusterType Episode` and `ClusterSource iter-experience`. They cover 312 distinct items; the top 5 items have 434, 364, 276, 263 and 249 copies. They take 33.3 of 44.1 MB. The first is dated 2026-09-27 and the last 2026-11-28; 1,835 were written on 19 Nov and 1,882 on 26 Nov.
- **Reproduced by the replay on main:** 1059 writes of 58 ids in 40 turns (R1), 590 of 65 (R2) and 376 of 58 (R3).

With the switch on, the same states give each id once. This is main's behaviour, and the order requires flag off to stay identical, so I did not change it. It affects recall, since the copies are parsed as notes, and it affects journal size, so it needs a decision (below).

## Open decisions (andy / Ben)

1. **The repeated writeback on main (urgent, separate task).** Options:
   - (a) disable the active-set scan writeback live now, by not passing append_fn, or with a flag; recalled enrichment adds no information until GAP-7;
   - (b) persist `_written_back` with the switch off as well;
   - (c) clean the 15,841 copies out of the live journal, which is a live change needing its own approval.

   I recommend (a) now, then (c) after a backup.
2. **Before `eviction_writeback` goes live:**
   - writeback of recalled items should wait for GAP-7 (links, not copies), or be limited to promotions;
   - promotion needs conclusions that are worth keeping: extend the trivial filter to T4 and T5 (category is an adjective or date; empty type), and decide whether T3 status conclusions should be kept (they are correct, but they restate the note);
   - conclusions need a chance to survive: s10 novelty_bonus_sti 5.0, or M-05 tuning;
   - promotions should be written as a real MemoryCluster, not as an Episode note wrapping MeTTa text (`api.py` passes the cluster text to `journal.append`).
3. **M-02 interaction.** With display no longer counting as use, utility already falls. This cut the writes from 38 to 16 on R3.

## Evidence

/srv/hive-evidence/t-2026-11-30-wmtm-m03-promotion/ contains:
- base_pytest.out, branch_pytest.out and m03_tests_verbose.out;
- flagoff_diff.out and out/ (switch-off runs, base and branch);
- shadow/ (switch-on runs, ids and numbers), shadow_report.md, shadow_rows.json and judgments.tsv;
- pass1_summary.out and out/pass1_on/ (a first shadow pass with a driver that did not yet record admissions; same conclusion);
- journal_enrich_count.out and journal_enrich_wrapper.out;
- tools/: run_all.sh, run_shadow.sh, m03_replay.py, flagoff_diff.py, shadow_report.py, write_judgments.py, notext_check.py and journal_enrich_*.py;
- notext_check.out (no note text in any evidence file or changed repository file) and SHA256SUMS.

The private inputs and the review files with note text are in projects/omegaclaw/m03/private (mode 700) on pop-os.

**Reproduce:** from projects/omegaclaw/m03, run `sh run_all.sh` (stages 1 and 2), then `sh run_shadow.sh`, `python3 flagoff_diff.py <E>/out`, and `PYTHONPATH=wmtm-wt python3 <E>/tools/shadow_report.py <E>/shadow private/shadow private/journal-20261130T2022Z.metta <S1>/runs <E>/judgments.tsv`.

## Limits

- The shadow uses a seeded synthetic conversation on real frozen states, as M-02 did, not a recorded one.
- The S1 runs are frozen (24 Nov) and replayed against the states of 14, 27 and 30 Nov. Before each run, all of its source notes are recalled at once at STI 10, which adds capacity pressure. But conclusions enter at an STI of about 1, so they lose to any recall either way.
- The reasoner itself is not run.
- The judgments are mine (one reader). Prior S1 verdicts marked similar items as correct near-restatements, which matches T1 to T3.
- The switch-off comparison used the driver at 4a3cee6. 3c6b715 only adds recording, and the switch-on runs used it.
- The written-id set grows without a bound. It holds ids only, at most a few hundred per day at the rates seen.
- Nothing live was changed: the switch is off by default, no flags file was touched, and the branch is pushed for review only.
