# WP10 watch: forecast/settle watcher on real switches

> **Correction 2026-12-23 (t-2026-12-23-selfpln-people-audit, branch hive/t-2026-12-23-selfpln-people-audit, rule selfpln/harness/people/people_rule.py classify_v2, counts results/people/counts.json).** The real before/after windows replayed machine turns, not messages from people. s1 before has 30 parser, 4 agent-tick and 6 ambiguous parser/tick turns. stepB1 before has 37 ticks and 3 parser turns. e07v3 before has 40 parser turns. WP10's merged turn index (13,952 turns, 2026-11-17 to 2026-12-15) holds 3 messages from people (Dec 4-5), none of them in any forecast or settle window. The rule-A labels in these windows come from parser prompts. Still valid: the watcher mechanics, the canary, the constructed control, and the claim that the new flags gave the same block as the old on these machine inputs. Not valid: any claim about real user turns. The figures below are left as written and are marked **[machine turns, see correction 2026-12-23]**.

## Summary
The task was to build a watcher that predicts, before a config switch goes live, whether it changes what the agent shows (the "shown block"), and then checks that prediction afterwards. The watcher (watch.py: forecast, settle, hash-chained ledger) works. The canary passed, and a constructed positive control shows that it reports differences when a change reaches the copy. Review 1 asked for these changes: copies cut at the switch time, the order's labelled skills, and rule-A labels only (cos answer 1, 12-20). With those in place, the three real switches still forecast **no change** (same=20/20 on all 5 label-free skills), and every settle shows the new flags give the same block as the old flags (same-block 40/40, 23/23, 60/60; n_outdated=0). Settled with the ledger's own holds() (90% interval of the committed truth), **14 of 15 forecasts held and 1 did not**: e07v3 fresh-shown forecast truth 0.55 (interval 19-46 of 60) but the outcome was 6/60, a base-rate shift that hit both arms alike. 2 of 3 switches held in full. **A2 is partial**: in-view and some-needed are a rule-A baseline, thin, with no cases in the forecast windows; half-on-subject and remembering at 60 turns are not computable on real turns (reasons in "Ordered skills and A2 status").

The s1 and stepB1 nulls are null by construction. The harness OVERRIDES pin pc_shadow=False and reasoner=off, so their keys are inert on copies. Only e07v3 is informative, and only about statement_corrections_v3, which makes 0 corrections here. Two things are still open. (1) The labelled skills in-view and some-needed have **no cases** in any forecast window, because rule A labels only 3 needed notes in s1-before (messages 14 and 19, outside the newest 20) and 0 in the other before-windows. So they could not be forecast, and they stay open with that reason. (2) Watching pc_shadow paths needs a harness that keeps pc_shadow on. That decision is outside this order.

## Evidence (text-free: counts, flags, hashes only)
| run | switch / flags | n | result |
|---|---|---|---|
| canary/ | canary-noop, canary-noop2 | 3, 5 | forecast same=n; settle k: some 5/5, fresh 4/5, same 5/5, top 5/5; chain OK |
| constructed_control/forecast_seeded4 | constructed-e07v3-probes-dir, n_outdated=15 | 20 | same: some 20, fresh 20, same-block **14**, top-kept **19**, no-outdated **14** (old_k 14 -> new_k 20) |
| real_forecasts/s1 | shadow_budget_s=45 | 20 | same=20/20 on all 5 skills (inert under OVERRIDES) |
| real_forecasts/stepB1 | 4 Step-B keys | 20 | same=20/20 on all 5 skills (inert under OVERRIDES) |
| real_forecasts/e07v3 | statement_corrections_v3 + Step-B keys | 20 | same=20/20 on all 5 skills, n_outdated=0, 368 s |

## Review-1 re-run: cut-journal copies, rule-A labels (evidence/rerun1_ruleA/)
Exact commands: evidence/rerun1_ruleA/forecasts.sh and settles.sh. Copies are work/cutsnap_<switch>: the journal is cut at the switch time (sha equals copies/pre_<switch>.metta: s1 d183976a, stepB1 5bdcdd53, e07v3 690c9cbd) and the state is chain_full/snap_<switch>. Labels come from label_watch_ruleA.py (rule A only: the reply quotes the note id as a whole token), with output in labelsA/. Each ledger holds 10 lines (5 forecasts, 5 outcomes), and the hash chain is intact.

Forecasts (n=20, newest 20 before-messages):
| switch | some-shown | fresh-shown | same-block | top-kept | no-outdated | n_outdated | labelled skills | seconds | peak MB |
|---|---|---|---|---|---|---|---|---|---|
| s1 | old 20, same 20 | old 19, same 20 | 20, 20 | 20, 20 | 20, 20 | 0 | no cases | 267 | 243 |
| stepB1 | 20, 20 | 20, 20 | 20, 20 | 20, 20 | 20, 20 | 0 | no cases | 293 | 251 |
| e07v3 | 20, 20 | old 11, same 20 | 20, 20 | 20, 20 | 20, 20 | 0 | no cases | 350 | 270 |

Settles (k/m on the new arm over the observation period):
| switch | m | some-shown | fresh-shown | same-block | top-kept | no-outdated | n_outdated | seconds | peak MB |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 40 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | 0 | 360 | 315 |
| stepB1 | 23 | 23/23 | 22/23 | 23/23 | 23/23 | 23/23 | 0 | 291 | 329 |
| e07v3 | 60 | 60/60 | 6/60 | 60/60 | 60/60 | 60/60 | 0 | 579 | 365 |

Reading:
- **Per-forecast settlement (review 2, F1).** Each forecast is settled with the ledger's own `holds(T, k, n)` (k inside the 90% interval of the committed truth T). Table from evidence/rerun1_ruleA/held_table.py (output held_table.md):

| switch | skill | truth (s, c) | 90% interval of k | outcome k/m | held |
|---|---|---|---|---|---|
| s1 | some-shown | (1.00, 0.94) | 35-40 of 40 | 40/40 | yes |
| s1 | fresh-shown | (0.95, 0.94) | 31-40 of 40 | 40/40 | yes |
| s1 | same-block | (1.00, 0.94) | 35-40 of 40 | 40/40 | yes |
| s1 | top-kept | (1.00, 0.94) | 35-40 of 40 | 40/40 | yes |
| s1 | no-outdated | (1.00, 0.94) | 35-40 of 40 | 40/40 | yes |
| stepB1 | some-shown | (1.00, 0.94) | 20-23 of 23 | 23/23 | yes |
| stepB1 | fresh-shown | (1.00, 0.94) | 20-23 of 23 | 22/23 | yes |
| stepB1 | same-block | (1.00, 0.94) | 20-23 of 23 | 23/23 | yes |
| stepB1 | top-kept | (1.00, 0.94) | 20-23 of 23 | 23/23 | yes |
| stepB1 | no-outdated | (1.00, 0.94) | 20-23 of 23 | 23/23 | yes |
| e07v3 | some-shown | (1.00, 0.94) | 53-60 of 60 | 60/60 | yes |
| e07v3 | fresh-shown | (0.55, 0.94) | 19-46 of 60 | 6/60 | **no** |
| e07v3 | same-block | (1.00, 0.94) | 53-60 of 60 | 60/60 | yes |
| e07v3 | top-kept | (1.00, 0.94) | 53-60 of 60 | 60/60 | yes |
| e07v3 | no-outdated | (1.00, 0.94) | 53-60 of 60 | 60/60 | yes |


**14 of 15 forecasts held, 1 did not (e07v3 fresh-shown). 2 of 3 switches held in full.** No forecast is unsettled. The labelled skills made no forecast (no cases), so they are not in the table.
- **The block did not change.** same-block is m/m everywhere, so the new flags never changed the block. That is a statement about the switch effect, not about the forecasts: the forecast is the committed truth, and one of those missed.
- **fresh-shown on e07v3 did not hold (6/60, interval 19-46).** The cause is a base-rate shift, not a switch effect, but it counts as a miss. The forecast gave the new arm truth 0.55 (old_k 11/20), but the settle found 6/60. The observation period runs 12-15 06:53 to 12-16 21:04, so most of its messages are more than 24 h past the copy's newest notes. Because same-block=60/60, the old arm has the same 6/60. The forecast carries the before-window base rate over to a later window. That is a limit of the "new holds" question for time-dependent skills, and I list it under Limits.
- **Labelled skills (in-view, some-needed).** Rule-A needed notes: s1-before has 3 (messages 14 and 19 of 40), e07v3-after has 6 note cases over 5 messages, and every other window has 0. The forecast uses the newest 20 before-messages, which hold 0 cases, so watch.py writes no_cases and makes no forecast. The settle therefore has nothing to settle. Both skills stay open: "no labelled cases in the forecast window under rule A". They are a **rule-A baseline, thin**: labelled-pair counts per window are s1-before 3 (2 messages), e07v3-after 6 (5 messages), all other windows 0; stepB1 replies are nearly empty, so it has no cases.
- **Why n=20.** I kept n=20 so the re-run is comparable with the first runs and keeps three PeTTa forecasts in parallel within memory. With n=40, s1 would have had 3 in-view and 2 some-needed cases, but s1-after has 0 cases, so those forecasts could not have been settled.
- Peak MB comes from getrusage. In the forecasts, peak_mb_children (243/251/270) is the PeTTa/swipl subprocess. In the settles, children=0 because the settle runs no subprocess. getrusage counts resident memory only, so the per-message /dev/shm copies of the state folder (13 MB for cutsnap_e07v3, up to 36 MB for chain_full snaps) are NOT in these figures and RLIMIT_AS does not cap them. The "about 2 GB" in progress 56 was an estimate, not a measurement; I withdraw it. The three forecasts ran at the same time, and so did the three settles. Run times include that contention.
- The earlier A/B-label run was stopped and moved aside unused (work/rerun1_ruleAB_discarded/, not evidence).

## Ordered skills and A2 status (cos answer 1; review 2, F2)
**A2 is partial.** Of the five ordered skills:
| skill | status | reason |
|---|---|---|
| in-view | rule-A baseline, thin: no cases in forecast windows | rule A (reply quotes the note id) labels 3 pairs in s1-before, 6 in e07v3-after, 0 elsewhere |
| some-needed | rule-A baseline, thin: no cases in forecast windows | same labels as in-view |
| half-on-subject | **not computable on real turns** | needs topic_of for each shown note; no topic labelling of real notes exists, and cos answer 1 ruled out a stand-in |
| remembering at 60 turns | **not computable on real turns** | needs a note to be settled 60 turns after it was written, with a needed-label; the observation periods are 40/23/60 turns and rule A gives 0 such cases |
| (label-free) some-shown, fresh-shown, same-block, top-kept, no-outdated | forecast and settled | 14/15 held (table above) |

## Real settles (A1/A2): observation period replayed on copies
| switch | m | some-shown | fresh-shown | same-block | top-kept | no-outdated | n_outdated | seconds | peak MB |
|---|---|---|---|---|---|---|---|---|---|
| stepB1 | 23 | 23/23 | 0/23 | 23/23 | 23/23 | 23/23 | 0 | 374 | 681 |
| e07v3 | 60 | 60/60 | 0/60 | 60/60 | 60/60 | 60/60 | 0 | 901 | 698 |
| s1 | 40 | 40/40 | 0/40 | 40/40 | 40/40 | 40/40 | 0 | 1057 | 679 |

Every settle matches its forecast of no change. The evidence is in evidence/real_settles/<switch>/ (settle_result.json plus the settled ledger: 5 forecasts and 5 outcomes, hash chain intact).

## Paths (A1/U2): strace canary
evidence/paths/run_strace.sh traces a settle (canary-noop2, m=3: 69 s, 525 MB peak) with strace -f over open/openat/creat/unlink/rename. Result (evidence/paths/path_classes.txt): 0 lines mention .openclaw or iter-agents. All writes and unlinks go to the /dev/shm/wmtm* temporary copies and the task ledger.

## Cost per switch (A4)
$WP10 = projects/omegaclaw/wp10, $W = $WP10/work. Every run goes through `watch.py detach`, which applies nice 19, ionice -c3, RLIMIT_AS 6000 MB and a 6 h timeout.
| run | command (abridged) | seconds | peak MB |
|---|---|---|---|
| forecast s1 | `watch.py detach forecast <repo> <PeTTa> lib_selfpln.metta $W/chain_full/snap_s1 $W/watch_s1/new_s1.json $W/watch_s1/before.jsonl ledger.jsonl --name s1 --n 20` | 598 | not recorded* |
| forecast stepB1 | same form, snap_stepB1, new_stepB_effective.json, --name stepB1 --n 20 (the exact line was not kept; the launch log holds only the pid) | 447 | not recorded* |
| forecast e07v3 | `watch.py detach forecast $WP10/wt <PeTTa> .../lib_selfpln.metta $W/chain_full/snap_e07v3 new_e07v3_effective.json $W/watch_in/before_e07v3.jsonl ledger.jsonl --name e07v3 --n 20` (launch3) | 368 | not recorded* |
| settle s1 | `watch.py detach settle $WP10/wt $W/chain_full/snap_s1 new_s1_effective.json $W/watch_s1/after.jsonl ledger.jsonl --name s1 --m 40` | 1057 | 679 |
| settle stepB1 | same form, --name stepB1 --m 23 (exact line not kept) | 374 | 681 |
| settle e07v3 | `watch.py detach settle $WP10/wt $W/chain_full/snap_e07v3 new_e07v3_effective.json $W/watch_in/after_e07v3.jsonl ledger.jsonl --name e07v3 --m 60` | 901 | 698 |

*watch.py now prints peak_mb_self and peak_mb_children (from getrusage) for both forecast and settle. That change came after the forecasts ran, so peak memory exists only for the settles. In the settles peak_mb_children=0 because no subprocess runs; in the forecasts the children figure is the PeTTa subprocess (see the re-run notes). The three settles ran at the same time; their run times include that contention.

## Contract rule (A3)
I answer the order's A3 against the paper's Contract rule (self_epistemic_wmtm.txt §6): "the first change that touches one of these pairs ends what is known about it, and the canary has to be run again". This applies to E-07 v3, which has no margin at 15/30 natural and 18/30 constructed.
- The watcher does not evaluate the Contract rule. It forecasts and settles shown-block skills, not the E-07 pass-line pairs.
- e07v3 is the switch that set the zero-margin line. On the copies, statement_corrections_v3 made 0 corrections (n_outdated=0 in forecast and settle). So this observation saw it touch none of the shown blocks, but it says nothing about the 30+30 pairs.
- s1 and stepB1 are inert on copies (see Summary), so the watch cannot say whether they touch the pairs.
- Consequence: by the Contract rule, the next change that touches the E-07 pairs needs a canary re-run. That is decided outside this watcher. Adding a "touches E-07 pairs?" check to the forecast is open, and I propose it as follow-up.

## Input timing (A2/U1): no post-switch data in forecast inputs
Message timestamps (UTC). Each forecast input ends before the first settle message:
| switch | forecast input | n | first ts | last ts | settle input first ts |
|---|---|---|---|---|---|
| s1 | watch_s1/before.jsonl | 40 (newest 20 used) | 2026-12-01T02:06:45 | 2026-12-01T03:10:45 | 2026-12-01T03:14:00 |
| stepB1 | watch_in/before_stepB1.jsonl | 40 (newest 20 used) | 2026-12-06T03:11:37 | 2026-12-06T10:02:01 | 2026-12-06T10:06:18 |
| e07v3 | watch_in/before_e07v3.jsonl | 40 (newest 20 used) | 2026-12-15T04:43:44 | 2026-12-15T06:02:44 | 2026-12-15T06:53:41 |
The state copies are work/chain_full/snap_<switch>, the pre-switch snapshots. Forecast ledger lines record time and are hash-chained before any settle line (evidence/real_settles/*/ledger.jsonl).

## Stage 1 pass line
Stage 1 needs 20 switches with 80% held. Here 3 switches were watched. In the review-1 re-run 2 of 3 switches held in full and 14 of 15 forecasts held (e07v3 fresh-shown did not). That is 3 of the 20 switches. Two of the three (s1, stepB1) are inert on copies, so only e07v3 counts as an informative switch: 1/20.

## Input copies: what they are and where they come from (review 1, F3)
All hashes are in evidence/inputs/input_sha256.txt, and the journal cut times are in evidence/inputs/cuts.txt. The switch times and their sources are in evidence/inputs/switch_timeline.txt, and the replay positions of the snapshots are in evidence/inputs/snap_points.jsonl.
- **State (`chain_full/snap_<switch>/_wmtm_state.json`):** NOT a frozen pre-switch copy. It is rebuilt. chain_replay.py starts from WP1's frozen stretch s-20261124 (/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze) and replays the user turns of the gap through WMTM with OVERRIDES on. The gap turns are taken read-only from the agent's zst session archives and sqlite transcript (index/extract_gap.py, 0 hash mismatches against the merged turn index). At each switch time it snapshots the state. Between switches the flags are approximate, because they come from the pre-switch flag backups plus OVERRIDES.
- **Journal (`snap_*/_journal/journal.metta`):** byte-identical in all three snapshots (sha e2b6833d...). It is the WP1 s-20261124 journal (sha 275afd82..., an exact byte prefix) plus 350 clusters that the replay appended, timestamped 2026-11-17 to 2026-11-19. It holds nothing after 2026-11-24T04:09:32Z. So it is pre-switch for every switch, but for stepB1 and e07v3 it is NOT the journal as it was just before the switch. The journal copies cut at the switch times (work/copies/pre_*.metta, made by cut_journal.py by ClusterOpenedAt from a read-only copy of the live journal taken 2026-12-19T10:33Z) are hashed in cuts.txt. The first runs did not use them; the review-1 re-run did (work/cutsnap_<switch> = cut journal + chain_full state and flags, hashes in input_sha256.txt). The scripts that built the inputs are committed in evidence/inputs/scripts/ (cut_journal.py, chain_replay.py, index/extract_gap.py). cut_journal.py keeps untimed clusters only before the cut point and REFUSES if any cluster after it is untimed or older than T.
- **Flags:** for the old arm, the snapshot's _wmtm_flags.json. For the new arm, the *_effective.json files (the switch's flags after OVERRIDES), hashed in input_sha256.txt.
- **Messages:** before/after files, built from the same merged turn index (sqlite transcript). Their hashes are in input_sha256.txt and their time windows are in the Input timing table.
- Sources outside the WP1 freeze and WP4: the live agent's journal file (one read-only copy) and its sqlite transcript and session archives (read-only). Only the input-building scripts read them. The watcher itself never did.

## Paths read and written (review 1, A1 note)
evidence/paths/path_classes_rw.txt counts every open, openat, creat, unlink and rename in the strace of a watch.py settle (canary-noop2, m=3), grouped by path class. It covers reads as well as writes.
- **Reads:** python packages (~/.local, /usr), the code in $WP10/wt (watch, harness, wmtm), PeTTa in petta-memory, the work copies and ledger in $W, and the /dev/shm/wmtm* temporary copies.
- **Writes:** only the /dev/shm/wmtm* temporary copies.
- **Live memory folder:** the live folder is protocosmo2/iter-port/repos/memory, which is watch.py's LIVE constant. The grep for that path, and for .openclaw and iter-agents, finds 0 lines.
- **Limit:** this trace is of a canary settle. The real settles use the same code path (`watch.py detach settle`) on other input files.

## Settle method and which 12-06 switch (review 1 notes)
- **Settle method:** the order asks to settle against what the canary and the observation period recorded (WP4's table). WP4's histories_switch.json excludes all three switches as live_path_switch, so no recorded per-turn outcome exists for these skills. Instead, I replay the observation-period messages on copies under the old flags and under the new flags, and compare the two.
- **s1 and stepB1:** in both arms, OVERRIDES pin pc_shadow=False and reasoner=off. The keys these switches change are read only by pc_shadow, master_loader and pc_admit, so both arms run identical code. Their settles cannot fail, by construction.
- **Which 12-06 switch:** the order names "the guard/Man Hin switch (12-06)". There were two that day: guard step 2 (03:47:13Z) and Step B apply #1 (10:02:05Z), which was rolled back at 20:17:33Z (evidence/inputs/switch_timeline.txt). I used Step B apply #1, because it is the one with a known live outcome (a real rollback trigger at cycle 25159). Its flag keys are inert on copies, though, so on reflection guard step 2 may be the better 12-06 case. A re-run on it will be listed alongside, if the re-runs allow.

## Limits
- **watch.py after the re-run (review 2):** the only code change moves refuse_live() before the library imports in forecast and settle, so a live path is refused before anything else is opened. Forecast and settle logic are unchanged; the re-run evidence was made with c30ea2a's watch.py.
- Forecasts ask whether the new arm holds the skill. For time-dependent skills (fresh-shown), the before-window base rate need not carry over to the observation period (e07v3: 11/20 before, 6/60 after, the same in both arms).
- Under rule A, the labelled skills have no cases in any forecast window (see Review-1 re-run).
- n=20 messages per forecast. fresh-shown old_k=0 on the real copies, so it can't discriminate there.
- same-block and top-kept are trivially old_k=n on old flags, so they detect only changes, not quality.
- Constructed control: earlier attempts (seeded, seeded2, seeded3 / e07v3b) showed no difference because the seeded turns did not query the corrected subjects. seeded4 used probe queries.
- Process: the first two e07v3 launches failed on arguments (repo path, then the library dir instead of lib_selfpln.metta). launch3 is the one reported.
