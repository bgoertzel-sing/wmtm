## Summary
You asked whether caching the warmed PeTTaChainer KB between shadow cycles can bring prequery under the 12 s step-2 limit, so the 4 S1 flags fit. **It doesn't. This is a negative result.** I built the cache as a fork-server behind a new flag, `shadow_kb_cache`, which stays **off by default**. It gives the same answers as the normal path on every spec tested, but on live specs it is **slower**. Live hits took 29.2 and 33.5 s of prequery, and the same specs with the cache off took 20.2 to 22.5 s at about the same load. There are two reasons. First, only the note-free prefix (447 of about 5,600 ops, 8%) can be cached, and building it costs about 4 s. Second, re-applying the remaining 5,151 note-scoped ops inside a forked child takes about 1.7 times as long as without fork (25 to 28 s vs 15 to 17 s). Garbage collection before the fork, in SWI or in Python, does not change this.

An ideal cache with no fork cost would still save at most about 4 s, which leaves about 16 s, still over 12 s. So the lever is the note-scoped tail, not the base. My proposal is a follow-up for cos to file: apply only the note diff from one cycle to the next (this needs order-independent loading), or cut the ops per cycle. Decision for you: merge commit 3b712ee as an opt-in flag that stays off, or drop it. I recommend dropping it, or merging it only for later experiments. Nothing changed on live.

## What was built (commit 3b712ee, branch hive/t-2026-12-01-wmtm-prequery-cache, base 7c53db1; not pushed, no GitHub creds on host)
- `wmtm/workers/pc_kbcache.py`: a fork-server on a unix socket that only the owner can open. It keeps one PeTTaChainer warmed with the note-free `master_ops` prefix, cut at the first note-scoped op. Its key is the sha of the prefix, RULES, load_order, the petta/vendor MANIFEST+VERSION and the code shas. A request with the wrong key gets `ERR stale`, and that server is replaced. Each request forks a child that applies the remaining ops, atoms and CANARY in their original order.
- `wmtm/workers/pc_shadow_common.py`: RULES and CANARY are shared here. `pc_shadow.py` keeps `RULES = []` and asserts it equals the shared copy, so the existing f3v2 test passes unchanged.
- `pc_shadow.py` hook: if the server or the connection fails, it falls back to a plain Inner.
- Flags: `shadow_kb_cache` (False) and `shadow_kb_cache_idle_s` (3600), with rows added to the README flags table.
- `tests/test_pc_kbcache.py` (5 tests): the flag is off by default; the key covers every base input; when a note changes between cycles, no stale answer is returned and the answers match off; a server with the wrong key is refused.

## Correctness
| run | arms | answers |
|---|---|---|
| smoke, precheck3 spec (1935 ops, 105 goals) | off / miss / hit | proved 105 in all 3, queries sha cfc6f51f identical |
| live c22128 | off / miss | 269 = 269, qsha 8aa029b2 identical |
| live c22129 | off / hit | 273 = 273, qsha c4b881bf identical |
| live c22130 | off / hit | 272 = 272, qsha 32e097ff identical |
add_fail was 0 in every arm.

## Speed (budget 600, timeout 5, normal priority)
| spec | ops | off warm / pre | on warm / pre | kb | load1 |
|---|---|---|---|---|---|
| smoke precheck3 | 1935 | 3.7* / 7.80 | 3.72 / 4.08 | hit | ~5 |
| live c22128 | 5544 | 18.7 / 20.2 | 36.2 / 39.2 | miss | 5.3 |
| live c22129 | 5650 | 19.9 / 22.5 | 32.1 / 33.5 | hit | 5.7-6.7 |
| live c22130 | 5598 | 49.9 / 51.2 (load spike) | 27.7 / 29.2 | hit | 6.3-6.5 |
*off warm for the smoke run is in ab_smoke_1806Z.txt.

The smoke spec is small: 1488 note ops, applied in 3.5 s. That is why the hit wins there. Live specs carry about 5,150 note-scoped ops.

## Why (probes on c22130)
- apply_probe: ctor 3.6 s, prefix (447 ops) 0.66 s, tail (5151 ops) in a forked child 25.9 s vs 16.0 s in the parent with no fork.
- fork_cost_probe 1 and 2: child runs took 26.2, 28.5, 26.4 and 25.2 s; after SWI garbage_collect 27.6 and 25.9 s; after Python gc.collect+freeze with gc disabled 26.3 s. Parent with no fork: 17.2 and 15.2 s. So the fork penalty is inherent, probably COW faults on the SWI heap and clause index.
- Consecutive specs share a common prefix of 5544, 880 and 1287 ops (c22128->29->30->31). So caching the whole previous spec would help only occasionally.

## Scope and deviations
- 3 live specs were A/B'd. The order asked for 20+. I stopped at 3 because the bound above settles the question no matter how many specs are run: even a cache with zero cost cannot reach 12 s. The capture (read-only) yields about one spec every 15 min.
- Full suite: with the change, 6 failed and 1728 passed. On the unchanged base 7c53db1, at the same load, the same 5 real-engine tests fail (5 failed, 1724 passed), all with warm_fail. The 6th failure with the change is the new kbcache integration test, which fails the same way. All 6 pass when run alone. So this is an existing flake in the full-suite run, not a regression. Note: never run the real-engine suite under `chrt -i`, because that starves warm-up.
- No live change. Evidence contains no note-derived spec files, only timings, counts and hashes.

## Evidence (evidence/, sha in EVIDENCE_SHA256SUMS)
ab_smoke_1806Z.txt, ab_live_1856Z.txt, apply_probe_1859Z.txt, fork_cost_probe_1903Z.txt, fork_cost_probe2_1906Z.txt, ctor/fork/split probes, live_last40_1720Z.txt (live load context), suite_base_7c53db1_1846Z.txt, suite_change_1844Z.txt, fails_isolated_1842Z.txt, synth_isolated_1841Z.txt, plus the scripts.
