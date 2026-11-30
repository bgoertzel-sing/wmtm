## Summary

The order (M-02, S2 build order) was to make WMTM utility measure use (the reply echoing an item, or a conclusion being reasoned from it) instead of display, behind a flag that is off by default. This is revision 2. Review 1 found a real bug: with the flag on, an orchestrator restored fresh each turn (the way Iter runs WMTM, and the way my replay driver ran it) checked echoes before the flag was loaded, so a match with the user's own question was still credited as a use. That is fixed: `observe()` now resolves the flags before the echo check. Two new api tests run a fresh instance per turn. They fail on the old code (use_count 4, as the reviewer measured) and pass now (use 0, shown 5, misses 4, utility 0). I reran the whole frozen replay matrix. Flag off is still byte-identical to main on all three real states. The full suite gives 1703 passed (base 1687 plus 16 new tests).

The flag-on numbers changed a lot, and several conclusions in revision 1 were artefacts of the bug. They are corrected here. With the old counts carried over, the flag now lowers the M-03 writeback crossings on all three states (29 → 25, 21 → 8 and 35 → 12), where revision 1 had R2 rising. On R1 this holds for all three turn-script seeds I tried, but the counts themselves move a lot with the seed (2 to 25 with the flag on). With the old counts reset, 14% to 45% of residents cross M-03, not 76% to 80%. Display weight 0.5 and age penalty 0 change little, so "a display weight above 0 brings back today's behaviour" no longer holds. Half-life is the setting that matters most. Two findings stand: the echo match is broad (one echoed note credits 11 to 39 items), and one echo can still bring back an old display-earned count (on R2, one item ends at utility 284). I propose, but have not decided, the same kinds of change as before: reset or migrate the old counts, tighten the echo match, and pick the half-life together with the reset. Three decisions are open for Ben or andy: whether display should count at all (default weight 0), +2 or +10 STI for a use, and the points above. The flag stays off live.

## Revision 2: what review 1 found and what changed

**Finding 1 (blocking): confirmed and fixed.** `WMTM.observe()` ran `check_response_feedback` on an orchestrator just restored from the state file. Its `utility.cfg` was None, because the usefulness settings were loaded only in `_sync_eviction_cfg`, which `context_for` calls later. So, with the flag on, a query match took the flag-off branch and credited a use whenever each turn used a new `WMTM` instance. The branch's api test passed only because it kept one instance across turns.

- **Fix** (commit b5b2e3b, `wmtm/api.py`): `observe()` calls `self._orchestrator._sync_eviction_cfg(self._flags())` after `_ensure_store_ready()` and before the echo check. This is the same cheap flags read that `context_for` does. With the flag off, `utility.cfg` stays None, and the composite-eviction setting is the same value `context_for` sets a moment later. Flag-off behaviour is unchanged (replay below).
- **New tests** in `tests/test_m02_usefulness.py` (`_api_turns(..., fresh=True)` builds a new `WMTM` each turn):
  - `test_api_fresh_instance_per_turn_displayed_only_item_gains_no_use_with_flag_on`: use 0, shown 5, misses at least 4, utility 0.0;
  - `test_api_fresh_instance_matches_persistent_instance_flag_on`: use, miss, shown and last-use tick are equal on both paths;
  - `test_api_fresh_instance_flag_off_display_and_query_still_count_as_use`: flag off on the fresh path still counts display and query as before.
- **Red/green.** With `wmtm/api.py` set back to 5d6b484, the first two new tests fail: `assert (4 == 0)` on use_count, and last_use_tick 0 against 4. With the fix, all 16 tests in the file pass.
- **Replay rerun.** The full matrix was rerun into `rev2/` of the evidence directory with the unchanged driver. The revision 1 runs stay in place for comparison (`rev2/rev1_vs_rev2.out`). All 8 flag-off runs are identical to revision 1. Every flag-on run differs: on R1 with the counts reset, the resident use total falls from 663 to 82; on R2 with old counts, it falls from 1588 to 334. That is the size of the query-match credit the reviewer predicted.

**Finding 2 (minor): suite counts.** Here the branch gives 1703 passed, 72 skipped and 4 xfailed (1700 in revision 1, plus 3 new tests). The reviewer's 74 skipped and the order-dependent `test_running_young_worker_is_ok` failure come from the environment, not from this branch.

## What changed (code)

Branch `hive/t-2026-11-30-wmtm-m02-usefulness`. Base `6505b58` (main, including PR #65). Commits: 3f4beae (M-02), 5d6b484 (report rev 1), b5b2e3b (review 1 fix and tests), and this report.

- `wmtm/runtime_config.py` has four new SPEC keys, documented in README rows:
  - `usefulness_signal` (bool, default false);
  - `utility_display_weight` (0.0);
  - `utility_half_life` (20.0 ticks);
  - `utility_age_penalty` (0.02 per tick alive).
- `wmtm/utility.py` has `usefulness_cfg()`, which returns None when the flag is off. It also adds:
  - **New record fields:** `shown_count`, `last_shown_tick`, `last_inferred_tick`, `relevant_tick` and `shown_pending`. They are persisted only when they differ from their defaults, so a flag-off snapshot keeps its old shape.
  - **New methods:** `record_shown`, `settle_shown` and `mark_relevant`.
  - **`score(tick, cfg)`**, which computes `max(0, use·2·½^((now−last_use)/h) + inferred·1.5·½^((now−last_inferred)/h) + shown·w_display − miss·0.3 − alive·age_penalty)`.
  - **A flag-on branch in `tick()`.** A miss is counted only when the item was relevant this tick and was not used or inferred from.
- `wmtm/api.py`, user path, flag on:
  - `observe()` resolves the flags before the echo check (rev 2);
  - displayed items call `record_shown` (flag off: `record_use`, unchanged);
  - last turn's display is settled at the next user turn, after `observe()` has checked the reply for echoes;
  - recall-admitted and stimulus-matched items are marked relevant.
- `wmtm/context.py` (`check_response_feedback`), flag on: only a **response** echo is a use. A **query** match marks the item relevant (the STI boosts are unchanged). Without this rule, the user's question would credit a use on every turn in which it matches an item. Revision 1 justified the rule with the api test, where that happened on 4 of 5 turns; as review 1 showed, that was the path where the rule was not yet applied.
- `wmtm/orchestrator.py`: `_sync_eviction_cfg` also sets `utility.cfg` (one config read, as for M-05). `record_inferred_from` passes the tick.
- `tests/test_m02_usefulness.py` has 16 tests. `tools/m02_replay.py` is the frozen-replay driver (unchanged in rev 2). No note text is in the repository.

Choices the order left to me:
1. **When a display is judged.** It is judged at the next *user* turn, not the next tick. Live, most ticks are automated (about 15 per hour), and the echo of a reply can only arrive with the next user turn. A per-tick rule would count a miss before the echo can land; the test `test_automated_ticks_do_not_judge_a_pending_display` covers this.
2. **Query matches** count as relevance, not use (see above).
3. **The inference tick** (`last_inferred_tick`) is decayed with the same half-life.
4. **Default half-life 20 and age penalty 0.02** are in design units (s10: max_age 50, survival 10/20).
5. **Where the config is synced for `observe()`** (rev 2): in `observe()` on every call, not only in `_ensure_store_ready`. A persistent instance then also picks up a flags-file change before the echo check, not one step later.

## Acceptance

1. **Flag on.** All of these pass under pytest:
   - (a) `test_a_displayed_never_used_scores_below_echoed_once`: shown 5 times with use 0 scores below an item echoed once;
   - (b) `test_b_displayed_unused_accrues_misses_never_relevant_accrues_none` (5 misses against 0; a never-relevant item has 0 misses over 6 ticks) and `test_b_recall_match_unused_is_a_miss_used_is_not`;
   - (c) `test_c_recent_use_scores_higher_than_old_use`: equal use counts, equal misses and equal age, and the more recently used item scores higher;
   - GAP-5: `test_s3_5_trivial_restatement_ranked_below_nontrivial_conclusion` passes unchanged with the flag off (full suite) and with `WMTM_USEFULNESS_SIGNAL=1` (`test_gap5_trivial_restatement_with_flag_on`);
   - "Use does not fire on display", through the real `WMTM` api for 5 turns, on **both** instance patterns: one persistent instance, and a fresh instance per turn as Iter runs it. The item is shown 5 times and ends with use_count 0, at least 4 misses and utility 0.0. The flag-off twins get 5 or more uses.
   - In the frozen replay (R1, flag on, rev 2), 5 of the 33 shown items still resident got no new use. Example: `fact-iter-runtime` was shown 5 times, its use stayed 0 → 0, it had 8 misses and utility 0.0. With the flag off, the same run gives it 6 uses (`rev2/displayed_only.out`). The other shown items gained uses from echoes, which match broadly (see finding 1 below).
2. **Full suite.** `python3 -m pytest -q tests` on b5b2e3b, under a 3.5 GB address-space cap, gives 1703 passed, 72 skipped and 4 xfailed. Base 6505b58 gives 1687 passed, 72 skipped and 4 xfailed.
3. **Flag off is identical to main on the frozen replay** (`rev2/flagoff_diff.out`: ALL IDENTICAL). The comparison covers every output field: eviction order with ticks, final per-item utility/use/miss/STI/LTI, threshold crossings, final state file sha256 and utility-record sha256. The flag-off outputs are also identical to revision 1 (`rev2/rev1_vs_rev2.out`).

| state | evictions base / branch | final state sha256 | utility records sha256 |
|---|---|---|---|
| R1 | 129 / 129 | dd3ac08c0096 both | 5afd17ffbf68 both |
| R2 | 56 / 56 | 617af4878954 both | 0b5339043190 both |
| R3 | 113 / 113 | 01e804d87f03 both | 724f1ebf1bfe both |

Reruns are deterministic: base f0 and branch f1 each give identical results when run twice (R1.m02.f1 state b88f15285875 both times). The parse-budget dir stayed empty in every run (0 files), so there were no parse calls.

## Frozen replay

The inputs are frozen read-only copies, kept privately at projects/omegaclaw/m02/private (mode 400; they contain note text). Their sha256 values are listed in snapshots.sha256.
- **R1:** the protocosmo2 live state of 27 Nov (1143609573ae…), the same snapshot M-05 used. 59 items, cycle 20724.
- **R2:** the 14 Nov switch backup (5e4ad7b25ef3…). 58 items, cycle 16228.
- **R3:** a live state copy taken 2026-11-30T20:22Z (a37e3f59beae…). 38 items, cycle 21662.
- **Journal:** the live journal, copied the same day (59e179eb236e…).

The driver is `tools/m02_replay.py`. Each run is 40 user turns with 3 automated fast-path turns after each, so 160 ticks. It uses a fresh `WMTM` instance per turn, as Iter does, and the real api code of the chosen checkout: `observe()`, then `context_for()`. The clock is frozen at 60 s per turn, PYTHONHASHSEED is 0, reasoner is off and the WMTM_* environment is cleared. The flags file holds only `usefulness_signal` and `reasoner`; everything else is at SPEC defaults, not the live flags. The turn script is seeded (seed 7):
- the user message is a resident's or a journal note's text;
- the reply is, with probability 0.4, the text of one item shown in the previous turn (an echo), or otherwise a fixed neutral sentence.

This makes it a synthetic driver on real states, not a recorded conversation. Since the user message is often a resident's own text, this replay is exactly where the review 1 bug had its largest effect.

## Flag on: distribution, eviction, thresholds (rev 2)

These are final values after 160 ticks; the median is the upper median and p90 is v[int(0.9n)]. "f1" is the flag on as it would be turned on live, with the old counts carried over. "f1 reset" zeroes the old use, miss and inferred counts first, an analysis-only option that shows the steady state without display-earned history.

| run | evicted | Jaccard vs f0 | utility median / p90 / max | items at 0 utility / n | uses gained |
|---|---|---|---|---|---|
| R1 f0 | 129 | – | 3.9 / 98.8 / 204 | 11/56 | 635 |
| R1 f1 | 190 | 0.40 | 1.7 / 10.5 / 13.6 | 16/58 | 137 |
| R1 f1 reset | 197 | 0.45 | 0.0 / 3.8 / 15.6 | 32/58 | 82 |
| R2 f0 | 56 | – | 1.1 / 14.3 / 381 | 24/59 | 430 |
| R2 f1 | 96 | 0.17 | 0.0 / 6.7 / 284 | 33/59 | 144 |
| R2 f1 reset | 141 | 0.06 | 3.1 / 9.5 / 15.4 | 16/60 | 212 |
| R3 f0 | 113 | – | 3.3 / 12.2 / 18.3 | 14/59 | 440 |
| R3 f1 | 123 | 0.52 | 1.0 / 5.2 / 157 | 16/60 | 139 |
| R3 f1 reset | 120 | 0.59 | 0.8 / 5.7 / 24.0 | 23/57 | 145 |

"Uses gained" sums, over final residents, the uses added during the run. With the flag off, that includes every display.

**Eviction order.** With the flag on, eviction order diverges from flag off almost at once: the common prefix is 1 on R1 and R2 and 8 on R3. The evicted sets overlap at a Jaccard of 0.06 to 0.59. Of the final residents, 16 to 30 are the same as with the flag off (f1).

**Threshold crossings.** These are counts of items at the end of the run, f0 → f1, with f1 reset in parentheses. "Ever" in brackets counts items that crossed after any user turn, f0 → f1.

| threshold | R1 | R2 | R3 |
|---|---|---|---|
| code writeback, recalled (age ≥ 30, util ≥ 2.0) | 25 → 20 (10) [ever 53 → 50] | 14 → 12 (29) [65 → 68] | 23 → 13 (12) [41 → 40] |
| s10 writeback, M-03 (age ≥ 10, util ≥ 3.0) | 29 → 25 (8) [62 → 54] | 21 → 8 (27) [103 → 72] | 35 → 12 (16) [59 → 49] |
| s10 promotion, M-11 (derived, age ≥ 20, util ≥ 5.0) | 0 → 0 | 0 → 0 | 0 → 0 |
| code promotion, derived (age ≥ 15, util ≥ 1.5) | 0 → 0 | 0 → 0 | 0 → 0 |
| s7.1b / M-05 eviction_min_utility 2.0 | 32 → 27 (10) | 23 → 16 (33) | 38 → 17 (17) |
| ForgettingPolicy.min_utility 0.5 | 45 → 40 (17) | 35 → 25 (40) | 45 → 35 (30) |

**Sensitivity (R1, flag on, old counts carried over, seed 7)**, against f1 at the defaults:

| setting | evicted | utility median / p90 | zero | M-03 crossings |
|---|---|---|---|---|
| f1 defaults | 190 | 1.7 / 10.5 | 16 | 25 |
| half-life 100 | 109 | 7.7 / 89.6 | 9 | 46 |
| age penalty 0 | 193 | 1.9 / 5.1 | 18 | 12 |
| display weight 0.5 | 189 | 2.6 / 9.7 | 12 | 28 |
| reset + half-life 100 + age 0 | 114 | 4.1 / 15.0 | 14 | 34 |

**Seed sweep (R1, rev 2; seeds 7, 11 and 13; `rev2/seed_sweep_stats.out`).** The turn script alone moves the final counts a lot, so single-seed numbers above are only indicative:

| setting | M-03 crossings, seeds 7 / 11 / 13 | items at 0 utility | utility p90 |
|---|---|---|---|
| f0 (flag off) | 29 / 35 / 21 | 11 / 13 / 28 | 98.8 / 107 / 81.9 |
| f1 defaults | 25 / 5 / 2 | 16 / 43 / 39 | 10.5 / 3.0 / 1.6 |
| f1 age penalty 0 | 12 / 8 / 3 | 18 / 29 / 37 | 5.1 / 3.3 / 2.5 |
| f1 half-life 100 | 46 / 21 / 12 | 9 / 17 / 26 | 89.6 / 54.6 / 47.0 |

Three orderings hold on every seed: f1 has fewer M-03 crossings than f0, half-life 100 has more than f1 defaults, and the flag-on p90 is far below the flag-off p90. The age-penalty effect has no consistent sign. Seed 7, the matrix seed, is the mildest of the three for f1: on seeds 11 and 13, two thirds of the R1 residents end at utility 0.

### Reading (rev 2)

- **M-11 (derived promotion)** cannot be measured on this replay: the reasoner is off (no parse or reasoner calls are allowed here), and the frozen derived items (0 to 5) are evicted early. No item crosses it either way. The inferred-from path is covered by GAP-5 and the unit tests only.
- **M-03 (writeback ≥ 3.0, age ≥ 10)**:
  - With the old counts carried over, the flag lowers M-03 crossings on all three states: R1 29 → 25, R2 21 → 8, R3 35 → 12. Revision 1 reported a rise on R2 (21 → 38). That rise came from query matches reviving old counts and is gone.
  - With the counts reset, M-03 crossings are 8 on R1, 27 on R2 and 16 on R3: 14%, 45% and 28% of residents. Revision 1's 76% to 80% was inflated by query credits. On R2, 3.0 still lets almost half the store through, because the echo match is broad there (39 of 58 items per echoed note).
- **Old counts.** One echo still brings back a whole old count, because the decay is applied to `last_use_tick`. On R2 (f1), one item ends at utility 284 while the median is 0, and the R3 maximum is 157. Without a reset, a few legacy items keep near-permanent residence on the strength of display-earned history.
- **Half-life** is the setting with the largest and most consistent effect. At 100 ticks the old counts stay alive: p90 is 47 to 90 and there are 12 to 46 M-03 crossings over the three seeds, against 2 to 25 at the default. The age penalty and the display weight move the R1 picture much less than revision 1 claimed. Age penalty 0 has no consistent direction across seeds, and display weight 0.5 (seed 7 only) gives 12 zero items against 16. Single-seed final counts are noisy because trajectories diverge after the first eviction (seed sweep).
- **At the defaults, with old counts kept, the flag-on store is thin on use.** On R1, seeds 11 and 13 end with 39 to 43 of 58 to 59 residents at utility 0, and p90 is 3.0 or lower. 40 turns with a 0.4 echo rate give about 16 echoes, and the 20-tick half-life (about 5 user turns here) wears most of them away by the end.
- **The age term** at 0.02 per tick is about −7 per day at the live rate of about 350 ticks per day. That is arithmetic, not a replay result: the 160-tick replay only accrues −3.2 per item, so it cannot show the live effect.

### Proposed re-checked thresholds (not decided)

1. **Before the flag goes on live, decide what happens to the old counts.** Option (i): reset `use_count`/`miss_count` at switch time. Option (ii): replace "uses × decay(since last use)" with a per-use decayed accumulator, so that a new echo cannot bring back old uses. Option (ii) still satisfies (c). It is a small change, but it departs from the order's formula, so I have not made it. The R2 item at 284 is the case it addresses.
2. **Tighten the echo match before relying on it for M-03.** For example, credit only the top 1 to 3 matches per reply, or require at least 40% overlap. Today, one echoed note credits on average 28/59 (R1), 39/58 (R2) and 11/38 (R3) items (echo_breadth.json, unchanged by the fix: it calls the matcher directly). The order kept record_use for echo, so I did not change it. A real reply paraphrases rather than quoting a whole note, so the live breadth may be lower; this was not measured.
3. **Half-life and old counts together.** A half-life of 100 ticks (about 7 h live) instead of 20 (about 1.4 h) only makes sense after option (i) or (ii); with old counts kept, it hands most of the store back to legacy counts (p90 89.6). Age term: about 0.002 per tick (about −0.7 per day), or count age only since the last use; the replay cannot settle this (see above).
4. **M-03 threshold:** keep writeback at 3.0 and re-measure after the echo is tightened and the half-life is chosen. On today's echo with counts reset, 3.0 passes 14% to 45% of residents (seed 7). With old counts kept and the default half-life, it passes 2 to 25 R1 residents depending on the seed alone.
5. **M-05 `eviction_min_utility` 2.0** and **ForgettingPolicy 0.5**: with the flag on and old counts kept, they cover 5 to 21 fewer items; with counts reset, between 28 fewer and 10 more. They should be re-checked together with M-05's normalisation decision.

## Open decisions (Ben / andy)

- **Display weight:** should display count at all? The default here is 0. At 0.5, R1 has 12 items at zero instead of 16, and 28 M-03 crossings instead of 25. Revision 1 said a display weight above 0 largely brings back today's behaviour; with the fix it does not (R1 p90 9.7 against 98.8 with the flag off).
- **+2 vs +10 STI for use:** `_reinforce` gives +2 STI when `last_use_tick == cycle`. Design §7.1a says +10. M-02 leaves +2. With the flag on, it fires only on real echoes, no longer on display or on query matches.
- **Old counts** (reset, or switch to a per-use accumulator) and **echo strictness**, as above.

## Evidence

/srv/hive-evidence/t-2026-11-30-wmtm-m02-usefulness/ keeps revision 1 at the top level (REPORT.md, out/, tools/ and the .out files). **Revision 2 is in rev2/**:
- **Run records and comparisons:** run_all.out, timing.out, flagoff_diff.out, flagon_stats.json and .out, displayed_only.out, rev1_vs_rev2.out, seed_sweep.out, seed_sweep_stats.out, notext_check.out, REPORT.md (this report) and SHA256SUMS.
- **out/:** per-run JSON with ids and numbers only, plus logs.
- **tools/:** run_all.sh, seed_sweep.sh, m02_replay.py (copy of the branch file), flagoff_diff.py, flagon_stats.py, displayed_only.py, rev1_vs_rev2.py, seed_stats.py, echo_breadth.py and notext_check.py.
- The full-suite output is at projects/omegaclaw/m02/branch_pytest.rev2.out.

To reproduce, run `sh /srv/hive-evidence/t-2026-11-30-wmtm-m02-usefulness/rev2/tools/run_all.sh` from projects/omegaclaw/m02, then, from rev2/, `python3 tools/flagoff_diff.py` and `python3 tools/flagon_stats.py <private dir>`.

## Limits

- The replay is a seeded synthetic conversation on real frozen states, not a recorded one. The live state does not log turns.
- R1 and R2 are replayed against the 30 Nov journal (a superset of the journal they were taken with).
- The flags are at SPEC defaults, not the live flags file.
- There is no reasoner, so no inferred-from uses and no derived promotion were measured on real data.
- The echo-breadth measurement uses whole-note replies, which is an upper bound.
- Final-state threshold counts come from one seed per configuration, except for the R1 seed sweep. They move by several items with the seed alone.
- Nothing was changed live. The flag is off by default and no flags file was touched.
