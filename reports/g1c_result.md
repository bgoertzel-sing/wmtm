# G1c: driver fix and G1b correction (information only)

## Summary
G1b tested whether the redesigned need sensors respond to the agents' moves, and it failed. Afterwards I found that its replay driver sometimes gave one agent another agent's text. Andy asked for the driver to be fixed and G1b to be rescored with the right text, for information only. Both are done. The correction changes the numbers slightly and no outcome: all three rows still fail, and each move kind passes or fails as before. G1b's FAIL stands as recorded.

The rerun on the fixed memory is on hold and was not run, so this report says nothing about how the sensors would do on that memory. It will be a separate task with a new rule file. One point for that task: G1b's sensor constants were chosen on partly wrong text and have not been recalibrated. Spend was $0.

## The bug and the fix
Note ids are write times in seconds, so two agents can hold different texts under one id. G1b's driver stored one text per id and run, and the offline step then used it for every agent. `tools/g1c_replay.py` now puts the agent's name in front of each stored id. It runs G1b's driver with only the wmtm folder and the stored ids substituted; live ids and live needs are not touched.

## Correction, information only
`tools/g1b_rescore.py` gives each read the reading agent's own text, from G1b's stored flag-off snapshots. The needs and analysis scripts then ran unchanged, once on R. The tool was committed (7fa41ec) before R was scored.

Row 1, eta2 of the need change by move kind (R runs, 1198 changes):

| need | recorded | corrected |
|---|---|---|
| novelty | 0.1654 | 0.1691 |
| relatedness | 0.0049 | 0.0041 |
| uptake | 0.0017 | 0.0010 |
| closure | 0.0081 | 0.0079 |
| coverage | 0.0547 | 0.0547 |

Row 2, change in the mapped need (R runs):

| kind | need | n | recorded mean (SE) | corrected mean (SE) | at least 2 SE down, recorded / corrected |
|---|---|---|---|---|---|
| DevelopNeglected | novelty | 210 | -0.0821 (0.0185) | -0.0864 (0.0183) | yes / yes |
| ConnectClusters | relatedness | 204 | -0.0020 (0.0201) | -0.0029 (0.0192) | no / no |
| Predict | uptake | 208 | -0.0012 (0.0096) | +0.0013 (0.0098) | no / no |
| Objection | closure | 215 | +0.0233 (0.0154) | +0.0233 (0.0154) | no / no |
| ReviveStale | closure | 132 | +0.0076 (0.0228) | +0.0152 (0.0215) | no / no |
| FarRecall | novelty | 229 | +0.2639 (0.0249) | +0.2676 (0.0250) | no / no |

D2g resting mean deficit (2400 reads):

| need | recorded | corrected |
|---|---|---|
| novelty | 0.4291 | 0.4260 |
| relatedness | 0.5009 | 0.5030 |
| uptake | 0.4916 | 0.5098 |
| closure | 0.4684 | 0.4783 |
| coverage | 0.5274 | 0.5274 |

Text sources:

| run | reads | item reads | text corrected | share | approximate |
|---|---|---|---|---|---|
| D2g_s0 | 1200 | 68442 | 12796 | 18.7% | 0 |
| D2g_s1 | 1200 | 44444 | 1208 | 2.7% | 0 |
| R_s0 | 1200 | 68242 | 11483 | 16.8% | 0 |
| R_s1 | 1200 | 21843 | 533 | 2.4% | 0 |

- "Approximate" means that an id was found in neither source, so the stored text was kept. There were none: `user-` ids are the md5 of their text, and every other id was in the agent's own journal.
- Check on the text source: the first agent to read an id wrote the stored text, so its journal must hold exactly that text. This held for every such read in all four runs.
- Row 3 does not use the text and is unchanged (mean 2.4 of the last 20 over all runs, fail).

## Why the two D2g rescoring scripts differed
| need | first script | second script (withdrawn) |
|---|---|---|
| novelty | .426 | .442 |
| relatedness | .503 | .491 |
| uptake | .510 | .489 |
| closure | .479 | .517 |

The first is right. It reads the journal with wmtm's own `parse_journal`, and matches the live item counts on all 2400 D2g reads. The second used my own regex reader, which returned full multi-line notes that the live store did not hold with the flag off. The final D2g closure mean is .4783.

## Flag-off canary with the fixed driver
D2g_s0, rounds 1-5, 30 reads, wmtm 65cb77a, turnover flag off on all 150 checks. STI, LTI and admit cycle equal G1b's on every read, and live needs agree within 1.4e-17. Of 66 stored texts, 51 equal the agent's own journal and 15 are `user-` items whose id matches the md5 of the text. 11 ids were shared by agents with different texts, and each agent kept its own.

## Disclosures
- While diagnosing G1b's R_s0 divergence I compared needs between its run 1 and run 3. No gate row was computed from that and nothing was tuned.
- The D2g rescore took three starts: the first was cut off by a 5-second tool timeout, the second was killed by my own cleanup command before it ran, and the third ran to the end in a fresh folder and is the one reported. R was scored once.
- The new driver has run only on the hand-built test and the 5-round canary, not on a full replay.
- The branch is local on vm3 and not pushed, as ordered.

## Self-check
| row | status |
|---|---|
| A1-A7 | superseded by answer 1 |
| B1 | Met. Fix in 978ebf7. The diff from c00ff91 on g1b_replay, g1b_sensors (with CONST), g1b_needs, g1b_calibrate, g1b_calibration.json, g1_sensors and g1_analyze (map and marks) is empty. |
| B2 | Met. tests/test_g1c_replay.py: each agent gets its own text with the new driver; the old driver gives agent B agent A's text. |
| B3 | Met. Section above. |
| B4 | Met. Section above. |
| B5 | Met. Tables above; also tools/g1b_corrected_results.json and tools/g1b_corrected_counts.json. Note added to reports/g1b_result.md, original numbers kept. |
| B6 | Met. No flag-on gate replay or pilot was run. Spend $0. |
| Useless if | Nothing was tuned and no rerun verdict is claimed. |

Full test suite: 1931 passed, 98 skipped, 7 expected failures. reports/g1c_rule.md is marked superseded.
