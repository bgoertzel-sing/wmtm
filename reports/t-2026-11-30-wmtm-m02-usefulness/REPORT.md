## Summary

The order (M-02, S2 build order) was to make WMTM utility measure use (the reply echoing an item, or a conclusion being reasoned from it) instead of display, behind a flag that is off by default. It is done on branch hive/t-2026-11-30-wmtm-m02-usefulness, based on wmtm main 6505b58 (the P-01a rebase, PR #65, was already merged). With `usefulness_signal` off, behaviour matches main exactly. The full suite passes (1700 passed, which is base 1687 plus 13 new tests). A 40-turn replay of three real frozen states on pop-os gives byte-identical final states, utilities and eviction order against base. With the flag on, tests (a) to (c) and GAP-5's test pass, and a displayed-only item gains no use: through the real api it ends with use 0, shown 5, misses 4 or more and utility 0.

On real states, the flag shifts the threshold picture a lot, and in both directions. Two findings matter before anyone turns it on. **(1) The echo signal itself is not specific.** When the reply is one resident note's text, it credits on average 28 of 59 items (R1), 39 of 58 (R2) and 11 of 38 (R3) as used. "Use" is therefore still broad. **(2) The use counts already stored were mostly earned by display.** With recency decay on `last_use_tick` (the form the order asked for), one new echo brings an item's whole old count back. On R2 the median utility rises from 1.1 to 7.0 and the maximum stays at 385. I propose, but have not decided, these threshold and setting changes: reset or migrate the old counts, tighten the echo match, and re-scale the age term to the live tick rate. Three decisions are open for Ben or andy: whether display should count at all (default weight 0), +2 or +10 STI for a use, and the points above. The flag stays off live.

## What changed (code)

Branch `hive/t-2026-11-30-wmtm-m02-usefulness`. Base `6505b58` (main, including PR #65).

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
  - displayed items call `record_shown` (flag off: `record_use`, unchanged);
  - last turn's display is settled at the next user turn, after `observe()` has checked the reply for echoes;
  - recall-admitted and stimulus-matched items are marked relevant.
- `wmtm/context.py` (`check_response_feedback`), flag on: only a **response** echo is a use. A **query** match marks the item relevant (the STI boosts are unchanged). Without this, the user's own question credited a "use" every turn: it was 4 of 5 turns in the api test.
- `wmtm/orchestrator.py`: `_sync_eviction_cfg` also sets `utility.cfg` (one config read, as for M-05). `record_inferred_from` passes the tick.
- `tests/test_m02_usefulness.py` has 13 tests. `tools/m02_replay.py` is the frozen-replay driver. No note text is in the repository.

Choices the order left to me:
1. **When a display is judged.** It is judged at the next *user* turn, not the next tick. Live, most ticks are automated (about 15 per hour), and the echo of a reply can only arrive with the next user turn. A per-tick rule would count a miss before the echo can land; the test `test_automated_ticks_do_not_judge_a_pending_display` covers this.
2. **Query matches** count as relevance, not use (see above).
3. **The inference tick** (`last_inferred_tick`) is decayed with the same half-life.
4. **Default half-life 20 and age penalty 0.02** are in design units (s10: max_age 50, survival 10/20). The replay shows that 0.02 is harsh at the live tick rate (see the proposals).

## Acceptance

1. **Flag on.** All of these pass under pytest:
   - (a) `test_a_displayed_never_used_scores_below_echoed_once`: shown 5 times with use 0 scores below an item echoed once;
   - (b) `test_b_displayed_unused_accrues_misses_never_relevant_accrues_none` (5 misses against 0; a never-relevant item has 0 misses over 6 ticks) and `test_b_recall_match_unused_is_a_miss_used_is_not`;
   - (c) `test_c_recent_use_scores_higher_than_old_use`: equal use counts, equal misses and equal age, and the more recently used item scores higher;
   - GAP-5: `test_s3_5_trivial_restatement_ranked_below_nontrivial_conclusion` passes unchanged with the flag off (full suite) and with `WMTM_USEFULNESS_SIGNAL=1` (`test_gap5_trivial_restatement_with_flag_on`);
   - "Use does not fire on display": `test_api_displayed_only_item_gains_no_use_with_flag_on` drives the real `WMTM` api for 5 turns. The item is shown 5 times and ends with use_count 0, at least 4 misses and utility 0.0. The flag-off twin gets 5 or more uses.
   - In the frozen replay (R1, flag on), 18 of the 39 shown items still resident got no new use. Example: `fact-r32-critical-fix` was shown 2 times, its use stayed 0 → 0, it had 7 misses and utility 0.0 (displayed_only.out).
2. **Full suite.** `python3 -m pytest -q tests` gives 1700 passed, 72 skipped and 4 xfailed. Base 6505b58 gives 1687 passed, 72 skipped and 4 xfailed.
3. **Flag off is identical to main on the frozen replay** (flagoff_diff.out: ALL IDENTICAL). The comparison covers every output field: eviction order with ticks, final per-item utility/use/miss/STI/LTI, threshold crossings, final state file sha256 and utility-record sha256.

| state | evictions base / branch | final state sha256 | utility records sha256 |
|---|---|---|---|
| R1 | 129 / 129 | dd3ac08c0096 both | 5afd17ffbf68 both |
| R2 | 56 / 56 | 617af4878954 both | 0b5339043190 both |
| R3 | 113 / 113 | 01e804d87f03 both | 724f1ebf1bfe both |

Reruns are deterministic: base f0 and branch f1 each give identical results when run twice. The parse-budget dir stayed empty in every run (0 files), so there were no parse calls.

## Frozen replay

The inputs are frozen read-only copies, kept privately at projects/omegaclaw/m02/private (mode 400; they contain note text). Their sha256 values are listed in snapshots.sha256.
- **R1:** the protocosmo2 live state of 27 Nov (1143609573ae…), the same snapshot M-05 used. 59 items, cycle 20724.
- **R2:** the 14 Nov switch backup (5e4ad7b25ef3…). 58 items, cycle 16228.
- **R3:** a live state copy taken today, 2026-11-30T20:22Z (a37e3f59beae…). 38 items, cycle 21662.
- **Journal:** the live journal, copied today (59e179eb236e…).

The driver is `tools/m02_replay.py` (also copied to tools/ here). Each run is 40 user turns with 3 automated fast-path turns after each, so 160 ticks. It uses a fresh `WMTM` instance per turn, as Iter does, and the real api code of the chosen checkout. The clock is frozen at 60 s per turn, PYTHONHASHSEED is 0, reasoner is off and the WMTM_* environment is cleared. The flags file holds only `usefulness_signal` and `reasoner`; everything else is at SPEC defaults, not the live flags. The turn script is seeded (seed 7):
- the user message is a resident's or a journal note's text;
- the reply is, with probability 0.4, the text of one item shown in the previous turn (an echo), or otherwise a fixed neutral sentence.

This makes it a synthetic driver on real states, not a recorded conversation.

## Flag on: distribution, eviction, thresholds

These are final values after 160 ticks; the median is the upper median and p90 is v[int(0.9n)]. "f1" is the flag on as it would be turned on live, with the old counts carried over. "f1 reset" zeroes the old use, miss and inferred counts first, an analysis-only option that shows the steady state without display-earned history.

| run | evicted | Jaccard vs f0 | utility median / p90 / max | zero | items at 0 utility / n |
|---|---|---|---|---|---|
| R1 f0 | 129 | – | 3.9 / 98.8 / 204 | 11 | 11/56 |
| R1 f1 | 150 | 0.36 | 0.0 / 15.4 / 27.4 | 32 | 32/60 |
| R1 f1 reset | 100 | 0.33 | 12.1 / 32.5 / 43.2 | 9 | 9/59 |
| R2 f0 | 56 | – | 1.1 / 14.3 / 381 | 24 | 24/59 |
| R2 f1 | 66 | 0.14 | 7.0 / 121 / 385 | 13 | 13/59 |
| R2 f1 reset | 100 | 0.08 | 12.5 / 25.2 / 33.1 | 5 | 5/60 |
| R3 f0 | 113 | – | 3.3 / 12.2 / 18.3 | 14 | 14/59 |
| R3 f1 | 107 | 0.54 | 0.9 / 7.6 / 36.6 | 21 | 21/59 |
| R3 f1 reset | 68 | 0.31 | 1.3 / 15.1 / 29.3 | 18 | 18/59 |

**Eviction order.** With the flag on, eviction order diverges from flag off at once: the common prefix is 1 on R1 and R2, and 17 and 6 on R3. The evicted sets overlap at a Jaccard of 0.08 to 0.54. Of the final residents, only 9 to 28 are the same as with the flag off.

**Threshold crossings.** These are counts of items at the end of the run, with "ever" in brackets meaning crossed after any user turn. The age is the item's store age; f0 → f1 (f1 reset).

| threshold | R1 | R2 | R3 |
|---|---|---|---|
| code writeback, recalled (age ≥ 30, util ≥ 2.0) | 25 → 19 (43) [ever 53 → 71] | 14 → 27 (44) [65 → 80] | 23 → 19 (21) [41 → 61] |
| s10 writeback, M-03 (age ≥ 10, util ≥ 3.0) | 29 → 17 (45) [62 → 72] | 21 → 38 (47) [103 → 109] | 35 → 17 (22) [59 → 71] |
| s10 promotion, M-11 (derived, age ≥ 20, util ≥ 5.0) | 0 → 0 | 0 → 0 | 0 → 0 |
| code promotion, derived (age ≥ 15, util ≥ 1.5) | 0 → 0 | 0 → 0 | 0 → 0 |
| s7.1b / M-05 eviction_min_utility 2.0 | 32 → 21 (48) | 23 → 39 (51) | 38 → 26 (27) |
| ForgettingPolicy.min_utility 0.5 | 45 → 26 (50) | 35 → 45 (55) | 45 → 36 (35) |

**Sensitivity (R1, flag on, old counts carried over)**, against f1 at the defaults:

| setting | utility median / p90 | zero | M-03 crossings |
|---|---|---|---|
| f1 defaults | 0.0 / 15.4 | 32 | 17 |
| half-life 100 | 11.2 / 105 | 5 | 52 |
| age penalty 0 | 12.0 / 96.5 | 7 | 44 |
| display weight 0.5 | 15.0 / 84.2 | 3 | 53 |
| reset + half-life 100 + age 0 | 11.2 / 56.5 | 3 | 50 |

### Reading

- **M-11 (derived promotion)** cannot be measured on this replay: the reasoner is off (no parse or reasoner calls are allowed here), and the frozen derived items (0 to 5) are evicted early. No item crosses it either way. The inferred-from path is covered by GAP-5 and the unit tests only.
- **M-03 (writeback ≥ 3.0, age ≥ 10)**:
  - With the old counts carried over, the flag lowers M-03 crossings on R1 (29 → 17) and R3 (35 → 17). It raises them on R2 (21 → 38), where old display counts are brought back by a single echo.
  - With the counts reset, M-03 crossings are 45 on R1, 47 on R2 and 22 on R3: 76 to 80% of residents on R1 and R2. That is because the echo credits so many items.
  - A threshold of 3.0 is therefore not selective while the echo matches about half the store.
- **The age term at 0.02 per tick** is about −7 per day at the live rate of about 350 ticks per day. On R1 with old counts, it drives 32 of 60 items to zero.

### Proposed re-checked thresholds (not decided)

1. **Before the flag goes on live, decide what happens to the old counts.** Option (i): reset `use_count`/`miss_count` at switch time. Option (ii): replace "uses × decay(since last use)" with a per-use decayed accumulator, so that a new echo cannot bring back old uses. Option (ii) still satisfies (c). It is a small change, but it departs from the order's formula, so I have not made it.
2. **Tighten the echo match before relying on it for M-03.** For example, credit only the top-1 to top-3 matches per reply, or require at least 40% overlap. Today, one echoed note credits on average 28/59 (R1), 39/58 (R2) and 11/38 (R3) items (echo_breadth.json). The order kept record_use for echo, so I did not change it. Note that a real reply paraphrases rather than quoting a whole note, so the live breadth may be lower; this was not measured.
3. **Age term:** about 0.002 per tick (about −0.7 per day), or count age only since the last use. **Half-life:** 100 ticks (about 7 h live) rather than 20 (about 1.4 h).
4. **M-03 threshold:** with display gone and the echo tightened, keep writeback at 3.0 but re-measure. On the current echo, use the "f1 reset" numbers above as the upper bound: 45, 47 and 22 crossings.
5. **M-05 `eviction_min_utility` 2.0** and **ForgettingPolicy 0.5** both move by −11 to +16 items with the flag on (tables above). They should be re-checked together with M-05's normalisation decision.

## Open decisions (Ben / andy)

- **Display weight:** should display count at all? The default here is 0. At 0.5, R1 has 3 items at zero instead of 32, and M-03 crossings are 53 instead of 17. A display weight above 0 largely brings back today's behaviour.
- **+2 vs +10 STI for use:** `_reinforce` gives +2 STI when `last_use_tick == cycle`. Design §7.1a says +10. M-02 leaves +2. With the flag on, it fires only on real echoes, no longer on display.
- **Old counts** (reset, or switch to a per-use accumulator) and **echo strictness**, as above.

## Evidence

/srv/hive-evidence/t-2026-11-30-wmtm-m02-usefulness/ contains:
- **Run records and comparisons:** REPORT.md (this report), run_all.out, flagoff_diff.out, flagon_stats.json and .out, echo_breadth.json, displayed_only.out, notext_check.out, snapshots.sha256 and SHA256SUMS.
- **out/:** per-run JSON with ids and numbers only, plus logs.
- **tools/:** run_all.sh, m02_replay.py (copy of the branch file), flagoff_diff.py, flagon_stats.py, echo_breadth.py, displayed_only.py and notext_check.py.

To reproduce, run `sh tools/run_all.sh` from projects/omegaclaw/m02, then `python3 tools/flagoff_diff.py` and `python3 tools/flagon_stats.py <private dir>`. The suites were run on the base worktree projects/omegaclaw/m02/base (detached at 6505b58) and on the branch worktree projects/omegaclaw/m02/wmtm-wt.

## Limits

- The replay is a seeded synthetic conversation on real frozen states, not a recorded one. The live state does not log turns.
- R1 and R2 are replayed against today's journal (a superset of the journal they were taken with).
- The flags are at SPEC defaults, not the live flags file.
- There is no reasoner, so no inferred-from uses and no derived promotion were measured on real data.
- The echo-breadth measurement uses whole-note replies, which is an upper bound.
- Nothing was changed live. The flag is off by default and no flags file was touched.
