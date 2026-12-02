## Summary
You asked whether caching the warmed PeTTaChainer KB between shadow cycles could get prequery under the 12 s step-2 limit, so that all 4 S1 flags fit. **Outcome: it doesn't reach 12 s. Per andy's decision (2026-12-02) it is merged as an opt-in flag, `shadow_kb_cache`, which is off by default.** Nothing changed on live. The code is 3b712ee + b672e97 (code ref b672e97, base 7c53db1). On 5 live specs, the cache gives exactly the same answers as the normal path. A cache hit takes 15.3 to 20.1 s of prequery, against 18.5 to 27.6 s with the cache off, so it saves about 2 to 4 s per cycle. Every run is still over 12 s.

**Why 12 s is not met:** only the note-free prefix (447 of about 5,600 ops) can be cached. The note-scoped tail of about 5,150 ops has to be re-applied every cycle, and that alone takes about 15 s, even in-process with no fork. So even a cache that cost nothing could not get under 12 s.

**Follow-up for cos to file as a separate task:** cut the note-scoped tail. There are two options: (a) apply only the note diff between cycles, which needs order-independent loading of the note ops, or (b) reduce the number of note ops per cycle. The `shadow_kb_cache` flag is the base for (a). No new measurement was done in v2: this is checkpoint 2 of t-2026-12-01-wmtm-prequery-cache, carried over unchanged below.

## v2 (t-2026-12-02-wmtm-prequery-cache-v2)
- Report-only commit on top of 244139b (b672e97 + checkpoint-2 report/evidence), branch hive/t-2026-12-02-wmtm-prequery-cache-v2, base 7c53db1. No code change since b672e97 and no new measurement.
- Flag default verified: runtime_config SPEC `shadow_kb_cache` = (WMTM_PC_SHADOW_KB_CACHE, bool, False); tests/test_pc_kbcache.py asserts resolve()["shadow_kb_cache"] is False.
- Full checkpoint-2 evidence: reports/t-2026-12-01-wmtm-prequery-cache/evidence (EVIDENCE_SHA256SUMS).

## Checkpoint-2 report (carried over)
### Revision history
- 95384ee: first report, negative "hits slower" result. SUPERSEDED (cause misattributed to fork itself).
- b672e97: `set_prolog_flag(gc_thread, false)` in the server before fork; READY reports `kb_gc_thread`; test asserts it is False. tests/test_pc_kbcache.py 6/6 pass with vendored PeTTa (evidence/test_pc_kbcache_gcfix_1929Z.txt).
- This revision: rerun A/B on 5 live specs with the fix (ab_live2), corrected Summary, Speed and Why sections.

## What was built (commit 3b712ee, branch hive/t-2026-12-01-wmtm-prequery-cache, base 7c53db1; not pushed, no GitHub creds on host)
- `wmtm/workers/pc_kbcache.py`: a fork-server on a unix socket that only the owner can open. It keeps one PeTTaChainer warmed with the note-free `master_ops` prefix, cut at the first note-scoped op. Its key is the sha of the prefix, RULES, load_order, the petta/vendor MANIFEST+VERSION and the code shas. A request with the wrong key gets `ERR stale`, and that server is replaced. Each request forks a child that applies the remaining ops, atoms and CANARY in their original order.
- `wmtm/workers/pc_shadow_common.py`: RULES and CANARY are shared here. `pc_shadow.py` keeps `RULES = []` and asserts it equals the shared copy, so the existing f3v2 test passes unchanged.
- `pc_shadow.py` hook: if the server or the connection fails, it falls back to a plain Inner.
- Flags: `shadow_kb_cache` (False) and `shadow_kb_cache_idle_s` (3600), with rows added to the README flags table.
- commit b672e97: the server turns off swipl's GC thread before forking (see Why).
- `tests/test_pc_kbcache.py` (6 tests incl. the gc_thread regression check): the flag is off by default; the key covers every base input; when a note changes between cycles, no stale answer is returned and the answers match off; a server with the wrong key is refused.

## Correctness (ab_live2, with the fix; evidence/ab_live2_1922Z.txt)
| spec | off proved / qsha | on kb | on proved / qsha |
|---|---|---|---|
| c22128 | 269 / 8aa029b2 | miss | 269 / 8aa029b2 |
| c22129 | 273 / c4b881bf | hit | 273 / c4b881bf |
| c22130 | 272 / 32e097ff | hit | 272 / 32e097ff |
| c22131 | 272 / 32e097ff | hit | 272 / 32e097ff |
| c22133 | 277 / fde74c66 | miss | 277 / fde74c66 |
add_fail was 0 in every arm. The earlier smoke run (precheck3 spec, off/miss/hit, proved 105, qsha cfc6f51f) also matched.

## Speed (ab_live2, with the fix, load1 5 to 7, prequery_s)
| spec | off warm / pre | on warm / pre | kb |
|---|---|---|---|
| c22128 | 19.4 / 21.0 | 23.5 / 25.8 | miss |
| c22129 | 25.8 / 27.6 | 18.5 / 20.1 | hit |
| c22130 | 46.7 / 48.3 (load spike) | 13.6 / 15.3 | hit |
| c22131 | 17.0 / 18.5 | 15.4 / 16.7 | hit |
| c22133 | 20.0 / 22.5 | 22.1 / 23.9 | miss |
Hits are 1.8 to 7.5 s faster than off on the same spec (c22130 excluded: the off arm hit a load spike). Misses pay about 3 to 5 s extra to start the server. No run is under 12 s. The pre-fix numbers (ab_live_1856Z.txt: hits 29.2 and 33.5 s) are kept as evidence of the bug.

## Why (probes on c22130)
- apply_probe: ctor 3.6 s, prefix (447 ops) 0.66 s, tail (5151 note-scoped ops) about 15.5 to 16 s in-process. That tail is the floor for any base cache.
- fork_cost_probe3 (evidence/fork_cost_probe3_1916Z.txt): child with default gc_thread 28.3 s; child with gc_thread=false set before fork 16.5 and 16.1 s; parent with no fork 15.5 s. So the earlier "fork penalty" (probes 1 and 2: 25 to 28 s, unchanged by garbage_collect or Python gc) was the lost GC thread, not COW or fork itself.
- Consecutive specs share a common prefix of 5544, 880 and 1287 ops (c22128->29->30->31). So caching the whole previous spec would help only occasionally.

## Scope and deviations
- 5 live specs were A/B'd with the fix (3 before it). The order asked for 20+. I stopped at 5 because the bound above settles the question no matter how many specs are run: even a cache with zero cost cannot reach 12 s, since the note-scoped tail alone takes about 15 s. The capture (read-only) yields about one spec every 15 min.
- Full suite: with the change, 6 failed and 1728 passed. On the unchanged base 7c53db1, at the same load, the same 5 real-engine tests fail (5 failed, 1724 passed), all with warm_fail. The 6th failure with the change is the new kbcache integration test, which fails the same way. All 6 pass when run alone. So this is an existing flake in the full-suite run, not a regression. Note: never run the real-engine suite under `chrt -i`, because that starves warm-up.
- No live change. Evidence contains no note-derived spec files, only timings, counts and hashes.

## Evidence (evidence/, sha in EVIDENCE_SHA256SUMS)
ab_live2_1922Z.txt (post-fix A/B, counts/timings/hashes only), fork_cost_probe3_1916Z.txt + fork_cost_probe3.py, test_pc_kbcache_gcfix_1929Z.txt, ab_smoke_1806Z.txt, ab_live_1856Z.txt, apply_probe_1859Z.txt, fork_cost_probe_1903Z.txt, fork_cost_probe2_1906Z.txt, ctor/fork/split probes, live_last40_1720Z.txt (live load context), suite_base_7c53db1_1846Z.txt, suite_change_1844Z.txt, fails_isolated_1842Z.txt, synth_isolated_1841Z.txt, plus the scripts.
