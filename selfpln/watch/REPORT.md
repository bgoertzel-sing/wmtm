# WP10 watch: forecast/settle watcher on real switches

## Summary
The task was to build a watcher that predicts, before a config switch goes live, whether it changes what the agent shows (the "shown block"), and later checks that prediction. The watcher (watch.py: forecast, settle, hash-chained ledger) works. The canary passed, and a constructed positive control shows it reports differences when a change reaches the copy. On the three real switches it predicts **no change**: s1, stepB1 and e07v3 each gave same=20/20 on all 5 skills.

Only the e07v3 null tells us something, and only about its `statement_corrections_v3` flag, which makes 0 corrections on this journal. The s1 and stepB1 nulls are null by construction, because the harness OVERRIDES set pc_shadow=False and reasoner=off. That leaves shadow_budget_s and the four Step-B keys inert on copies. These results therefore say nothing about those switches live. Watching pc_shadow paths needs a harness that keeps pc_shadow on, and that decision is open.

## Evidence (text-free: counts, flags, hashes only)
| run | switch / flags | n | result |
|---|---|---|---|
| canary/ | canary-noop, canary-noop2 | 3, 5 | forecast same=n; settle k: some 5/5, fresh 4/5, same 5/5, top 5/5; chain OK |
| constructed_control/forecast_seeded4 | constructed-e07v3-probes-dir, n_outdated=15 | 20 | same: some 20, fresh 20, same-block **14**, top-kept **19**, no-outdated **14** (old_k 14 -> new_k 20) |
| real_forecasts/s1 | shadow_budget_s=45 | 20 | same=20/20 on all 5 skills (inert under OVERRIDES) |
| real_forecasts/stepB1 | 4 Step-B keys | 20 | same=20/20 on all 5 skills (inert under OVERRIDES) |
| real_forecasts/e07v3 | statement_corrections_v3 + Step-B keys | 20 | same=20/20 on all 5 skills, n_outdated=0, 368 s |

## Limits
- n=20 messages per forecast. fresh-shown old_k=0 on the real copies, so it can't discriminate there.
- same-block and top-kept are trivially old_k=n on old flags, so they detect only changes, not quality.
- Constructed control: earlier attempts (seeded, seeded2, seeded3 / e07v3b) showed no difference because the seeded turns did not query the corrected subjects. seeded4 used probe queries.
- Process: the first two e07v3 launches failed on arguments (repo path, then the library dir instead of lib_selfpln.metta). launch3 is the one reported.
