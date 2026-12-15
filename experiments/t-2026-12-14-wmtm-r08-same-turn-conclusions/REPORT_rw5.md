## Summary
Rework 5 of r08 fixes both points from review 5. No new runs; the decision stays DROP and same_turn_reasoning stays default off. (1) Parse calls are now counted in windows taken from the runs' own per-turn start stamps (turn_t0, written by api.py at the start of every turn), not directory ctime. In all six arms there are 0 parse_log rows at or after the first turn start, so 0 calls in the run window under any end bound; the log's last row predates the first turn by 147.5 s to 2044.4 s. The per-turn stamps, per-turn durations and every parse_log timestamp are committed (results/rw5/parse_recompute_inputs.json), and rw5_verify.py recomputes the count from the repository alone. (2) The blind worksheets (text), private keys, judgment files, per-arm parse logs and state files, and the raw replay logs are all now under /srv/hive-evidence/<task>/ (blind/, stats/, rundirs/, rw*.json/.log, goallogs/). A full evidence-side manifest SHA256SUMS_full.txt (78 files, 0 non-OK) is there, and a copy (names + hashes only) is committed as results/rw5/evidence_SHA256SUMS_full.txt. Scripts now read only from the evidence dir, not /tmp; rerunning build_rel_pairs_rw4.py from the evidence dir reproduces the blind worksheet and key byte-for-byte, and rerunning rw3/rw4 scripts leaves every committed result unchanged.

Limit: the reviewer environment cannot read /srv/hive-evidence; the committed manifest lets anyone with access verify the evidence-side files, and the parse-call result is fully recomputable from committed data.

## Parse calls (results/rw5/parse_calls_rw5.json)
| arm | turns | parse_log rows | rows at/after first turn | calls in window | last row before first turn (s) | semparse_feed |
|---|---|---|---|---|---|---|
| rw1_off_a | 135 | 10177 | 0 | 0 | 147.6 | false |
| rw1_on_a | 135 | 10177 | 0 | 0 | 147.5 | false |
| rw1_off_b | 135 | 10207 | 0 | 0 | 940.0 | false |
| rw1_on_b | 135 | 10207 | 0 | 0 | 939.9 | false |
| rw2_on_a | 135 | 10267 | 0 | 0 | 1996.2 | false |
| rw2_on_b | 135 | 10267 | 0 | 0 | 2044.4 | false |

## Unchanged
Do 1 shown timing (rw4 table), blind relevance (rw4, 64 pairs, seed 4040), C/U/W of shown 0/1/0 (rw3), rw2_on 270/270 killed at 3 s, p95 +3.27/+3.59 s. DROP.
