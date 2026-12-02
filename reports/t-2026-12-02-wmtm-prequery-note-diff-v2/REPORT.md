# t-2026-12-02-wmtm-prequery-note-diff-v2: result 3

## Summary

You asked whether the shadow worker's prequery time can drop to 12 s or less by not reloading note ops that did not change since the last cycle. **It can't, not with this design: the 12 s target was not met.** I built it as an opt-in flag, `shadow_kb_note_image`, which is off by default. With the flag on, a cycle starts from a warmed "note image" that already holds the expensive note groups that did not change, then loads only the rest. The fixed version gives the same answers as a fresh run on all 48 A/B cycles (24 with S1 on, 24 with S1 off), including the strict check that compares proof strings. On the 10 cycles that actually used an image, prequery took about 6-7 s. The catch is that only about 1 cycle in 5 uses an image (5 of 23 cycles). So the median prequery time falls from about 26 s to 17.4 s, which is still above 12 s.

My recommendation is to merge it as an off-by-default flag, or to leave it unmerged. Don't turn it on in live yet. The first version was not answer-safe with S1 on: loading the image's groups first changed note-group order, and that changed one goal's STV on every cycle that used an image. The fix only reuses an image when its groups are an exact ordered prefix of the cycle's note groups. This removed the mismatches, but it also lowered the hit rate. One decision is open for you; see "Needs decision" below.


## Needs decision
Status: done; 12 s not met; flag off by default; answers identical 48/48.
Before: merging the branch, and any further work on note images.
1. Spend more work on the image hit rate (stable note-group order on the producer side, or statement removal in the live engine)? yes: a new task, producer-side change, then a new A/B / no: this line stops here; merge as an off-by-default flag or don't merge.
Recommend: no. Merge as an off-by-default flag (or leave unmerged); don't enable it live.
If nobody answers: the flag stays off and no follow-up task is proposed.

## Base and commits
- Base: hive/t-2026-12-02-wmtm-prequery-cache-v2 (e1eac44); the prequery-cache PR had not merged into main (7c53db1) when the task started.
- Code: 2aa5498 on hive/t-2026-12-02-wmtm-prequery-note-diff-v2. New flag `shadow_kb_note_image` (default off; needs `shadow_kb_cache`), with `shadow_kb_note_image_min_s` (0.2) and `shadow_kb_note_image_pool` (2).
- Evidence: /srv/hive-evidence/t-2026-12-02-wmtm-prequery-note-diff-v2 (SHA256SUMS). Not ids-only: obs/spec_c22131_s1on.built.json is a full built spec of a live snapshot (master_ops atom strings, goals, master_notes), and the order/imgorder probe JSONs hold full proof strings. That is allowed on pop-os only. This repository copy holds ids, hashes and counts only.

## Step 1: how much the note ops change between cycles
39 copied live built specs (c22128 to c22248), 38 consecutive pairs; note part = ops after the note-free prefix (447 ops).
- Share of note ops added or removed, defined as (added+removed)/(prev+cur) note ops of the pair: median 1.9%, max 10.6%; the 17 gap-1 pairs: median 0.7%; 3 pairs identical (obs/step1_note_diff.json). With a per-cycle denominator ((added+removed)/cur) the same pairs give median 3.7%, max 19.2% (review 2 recompute); the conclusion is unchanged.
- Changes are always whole note groups (a pred run plus its atoms): 0 groups changed inside over 38 pairs. No duplicate pred or atom op, none repeats the prefix (obs/step1_per_label.json, step1_optionb_dups.json).
- Removals are common and scattered: 28 of 38 pairs remove at least one group; only 10 are append-only. The longest common prefix of note ops in recipe order is a median 12.6% of the note part.

## Why option (a) cannot be a plain "apply the diff"
- The live engine (pettachainer-bdae8d7e) has no statement removal (only `withdraw-named-rules!` for rules). `remove_statement` exists only in the 36b3fe6-dedup build and rematerializes the whole KB.
- So a warmed KB can only be reused if every note group it holds is still present. Policy simulation over the 39 snapshots (obs/step2_*.json): an image of the whole previous cycle hits 7/38 times; intersections over up to 8 cycles still re-apply a median of about 4,400 of 4,500 note ops.

## Cost of the note ops
- c22137: ctor 3.8 s, prefix 0.7 s, 934 note preds 0.3 s, 4,031 note atoms 14.1 s (add_atom) vs 15.0 s (add_atoms_no_check, which loops compileadd too). Validation is negligible. Batching gains nothing (obs/cost_probe_*).
- Per note group (277 groups, 13.8 s): the top 20 groups take 52% of the time, the top 50 take 74%. Cost follows content, not position: forward vs reversed per-group correlation 0.85, 18 of the top 20 the same (obs/pergroup_probe_22137*.json, pergroup_rev_summary.json). Measured on 4 snapshots (c22137, 22166, 22200, 22229).
- Option (b), fewer note ops: 87-93% of note-group ops carry a label that appears in a goal, so pruning by goal reachability would save at most about 10%, and would risk dropping atoms that matter. Not taken.

## What was built (option a, restricted to stable expensive groups)
After a cycle, the worker asks the base kb_cache server to fork a "note image" that holds this cycle's expensive groups (measured load time >= 0.2 s). The next cycle forks from an image only if ALL of that image's groups are in its own groups (group id = sha256 of the group's ops, so a note changed in any way is a different group); it then loads only the missing groups. Otherwise the image refuses ("stale") and the client falls back to the base. At most 2 images live; images are built only from the base, never from images; an image with a failed op is never served.

Order independence (loading image groups first changes the order): 2/2 probes identical, then every A/B cycle below.
- c22128 -> c22129 append (old notes, then the new ones) vs fresh: same qsha c7195e68695ea432, 273/273 proved, 0/273 goals differ (proof strings and STV).
- c22137 note groups in reversed order vs recipe order: same qsha 6a0190ec1b8e5d99, 265/265, 0/265 differ.

## A/B
Harness pqnd/ab (ab.sh, chain.sh, analyze.py); 24 copied live snapshots (c22128 onward), arms off / cache / img run in sequence per cycle, each with --config = a copy of the live worker_config for that arm. Evidence: obs/ab_summary.json.

### S1 off (72/72 runs rc=0)
- Answers identical across all three arms on 24/24 cycles, strict check (proof strings) included; 273/273-class goals proved on every arm.
- Prequery median / p95 (first cycle excluded): off 26.2 / 27.6 s, cache 22.2 / 28.5 s, img 21.1 / 27.0 s.
- Warm median: 18.6 / 14.9 / 13.8 s. img hits 9/24. Under 12 s: 1 img cycle only -> the 12 s target is not met at load ~5.

### S1 on
Original code 2aa5498, 72/72 runs rc=0.
- Prequery median / p95 (first cycle excluded): off 25.7 / 34.5 s, cache 21.8 / 30.2 s, img 21.9 / 27.0 s. Warm median 17.8 / 13.7 / 13.2 s. Image hits 4/24. Under 12 s: 0.
- Answers identical in only 20/24 cycles. The 4 mismatches (22129, 22131, 22134, 22141) are exactly the 4 cycles that used an image (see below).

### Main finding: note images are not answer-safe with S1 on
On every img hit with S1 on, exactly one goal changes: goal 65459b8c92da (sha256[:12] of the goal atom, as in the probe files) stays proved, but STV goes from [0.8953, 0.8289] (off, cache, img without hit) to [0.8953, 0.35]. In off/cache a short merge/revision of two paths wins; with the image's groups loaded first, a longer conditioned/factored-revision proof via coref_sym wins.
Offline repro on c22131 (obs/imgorder_22131_*.json): recipe order and recipe-with-preds-first give qsha 10b44a10 / target 0.8289; image order and image-with-preds-first give 0ed46d71 / dbb48373, target 0.35. So note-group order alone changes the answer once the S1 flags (shadow_extra_rules, shadow_note_impl_goals, shadow_label_replace, class_links) are on. The earlier 2/2 order probes were S1 off and do not cover this.


### Fix: an image is reused only if it is an exact ordered prefix (uncommitted -> commit A)
`_handle` refuses an image ("stale") unless the image's group sequence equals the first groups of this cycle, in the same order. `_become_image` accepts only an ordered-prefix request. `request_image` asks for the ordered prefix up to the last expensive group, which can include cheap groups that have no reported cost. Those cheap groups first caused a `KeyError` on `costs[g]`, so the first fixed run built no images at all. That run reported "identical" while testing nothing. It is archived as `pqnd/ab/imgfix_s1_1_keyerror_invalid` and is not used. The KeyError was fixed, and `test_request_image_prefix_with_uncosted_group` was added.

Rerun with the fixed code (pqnd/ab/imgfix_chain.sh, same 24 snapshots, img arm compared with the original off arm; obs/imgfix_summary.json):

| S1 | cycles | identical (strict) | image hits | prequery median: off / fixed img | warm median: off / fixed img |
|---|---|---|---|---|---|
| on | 24 | 24/24 | 5 | 25.7 / 17.4 s | 17.8 / 10.7 s |
| off | 24 | 24/24 | 5 | 26.2 / 17.4 s | 18.6 / 11.7 s |

Answer matches, split by whether the cycle used an image (first cycle excluded):
- S1 on: hit 5/5 identical, prequery median 6.8 s, warm 0.41 s, 5/5 under 12 s; miss 18/18 identical, prequery 18.6 s, 0/18 under 12 s.
- S1 off: hit 5/5 identical, prequery 6.2 s, warm 0.41 s; miss 18/18 identical, prequery 17.6 s.
- Hit cycles in both settings: 22129, 22141, 22148, 22154, 22171. Over all S1-on cycles: 4/4 mismatches before the fix vs 0/5 after; over all image hits: 0 mismatches in 10.

How much the prefix rule lowers the hit rate: hits go from 9/24 (old subset rule, S1 off) to 5/24. Prequery on miss cycles is also lower in the rerun (17.6-18.6 s, vs 21-22 s for the old cache/img arms). I can't explain that from the code, since a miss takes the same base path. The rerun ran only the img arm, under different load, so compare timings across runs with care. Compare answers freely, because they don't depend on load. Three causes of misses: (1) the image is not a prefix of the next cycle (a note group early in the order was added or removed; this is the common case, since 28 of 38 pairs remove groups); (2) the base key changed (c22133 kb_cache miss), so the base server was replaced and its images died; (3) a restart of the base server.

Overlap and validity windows: an order probe ran on the same machine from 01:13 to 01:29 (its first, wrong-spec run was discarded into obs/imgorder_s1off_spec_discard). A pytest run took about 01:35-01:38. Code-change window: the original A/B (ab.sh) ran from the wmtm-wt working tree, not a frozen copy. The prefix-fix edit to wmtm/workers/pc_kbcache.py landed there at about 01:33, while the S1=1 run was going. So S1=1 img-arm cycles from c22142 onward (img run ended 01:34:56) may have run the edited code, which had the KeyError, so no images were built. Only S1=1 cycles c22128-c22141 are clean evidence for the original code: 10 cycles, 4 image hits, 4 mismatches. This is why the original S1-on hit count is 4 and why no hits come after c22141. The mismatch finding itself comes from those clean cycles and from the offline c22131 repro. The S1=0 A/B ended before 01:33 and is clean. The imgfix rerun used a frozen copy (pqnd/wmtm-imgfix-snap); its pc_kbcache.py is byte-identical to the code in commit A. The probe and the pytest run can affect timings in their windows, but not answers. The KeyError-invalid run is archived and not counted.

## Tests
- Full suite without -x after the reruns (pqnd/ab/tests_final2.log): 1721 passed, 76 skipped, 4 xfailed, rc=0. This includes the new test_request_image_prefix_with_uncosted_group, which uses a fake socket and needs no PeTTa.
- Earlier: kbcache tests after the prefix fix (obs/test_kbcache_prefixfix*.log).

## Open
- Decision for you: merge as an off-by-default flag, or don't merge. Do not enable it live. The 12 s target is not met (fixed img median 17.4 s, p95 20.1-20.2 s with S1 off and 22.2-22.3 s with S1 on, from the per-cycle rows in obs/imgfix_summary.json; image-hit cycles alone 6-7 s).
- A higher hit rate would need either statement removal in the live engine, which only exists in the 36b3fe6-dedup build and rematerializes the KB, or note groups emitted in a stable order with new groups appended at the end. That second option is a change on the producer side and is not part of this task.
- Cosmetic: `_images` keeps kbimg_*.json files for dead image servers after the base key changes. It should unlink them.
- Order sensitivity with S1 on (proof search picks a different winning path depending on atom order) is worth its own look. It also affects anything else that reorders note groups.

## Revision 2 (review 1)
- F1 (blocking): the parser goal atom in this report is replaced by its 12-hex id 65459b8c92da (sha256[:12] of the goal atom, as in the probe files). A grep for note-skolem suffixes (ep-note or fact stems with the double-underscore prefix) over the files this branch adds or changes now finds nothing.
- F2: the evidence line is corrected. The pop-os evidence is not ids-only: obs/spec_c22131_s1on.built.json is a full built spec and the order/imgorder probe JSONs hold full proof strings (allowed on pop-os only).
- F3: AF_UNIX path limit. `request_image` returns `sock_path_too_long` (shown in kb_note_image_build) when the image socket path would exceed 107 bytes, and `_become_image` refuses the same case before ACK, so no image is silently lost. Test: test_request_image_reports_long_socket_path.
- F4: module docstring now says pool+1 warmed processes with the flag on.
- F5: `request_image` first calls `_reap_other_keys`, which stops live images of another base key and removes dead registry/socket files. Test: test_reap_other_key_images.
- F6: the probe scripts are now in the evidence (obs/probe_scripts/: img_order_probe.py, order_probe.py, cost/growth/pergroup probes). The 137/143 rc values are expected: the probes print DONE and write their JSON, then the swipl process hangs on exit (a known PeTTa/janus shutdown hang), so the runner killed them after DONE. Every counted probe JSON was written before the kill; qsha = sha256[:16] of json.dumps(res, sort_keys=True), res keyed by sha256[:12] of each goal (img_order_probe.py lines 27-30).
- F7: the open question is now a decision card ("Needs decision" above) and is repeated in the hive result.
- Tests after revision 2 (obs/tests_rev2.log): full suite 1723 passed, 76 skipped, 4 xfailed, rc=0 (two new tests).

## Revision 3 (review 2)
- F1 (blocking): test_request_image_prefix_with_uncosted_group no longer depends on pytest's temp path length (it monkeypatches `_sock_ok`; it is not a socket-path test). The real image tests now run in a short /tmp/pkb* directory (fixture short_dir). The full suite was run with pytest's default temp dir (no --basetemp).
- F2: `_reap_other_keys` only kills a registry pid whose /proc/<pid>/cmdline contains pc_kbcache, so a recycled pid is never killed; its stale registry/socket files are still removed. Test: test_reap_never_kills_recycled_pid.
- F3: the step-1 share now states its denominator (prev+cur) and gives the per-cycle-denominator figures too; the fixed-arm p95 is corrected to the per-cycle evidence values (20.1-20.2 s S1 off, 22.2-22.3 s S1 on).
- Tests after revision 3: full suite with the default pytest temp dir 1724 passed, 76 skipped, 4 xfailed, RC=0 (obs/tests_rev3.log); kbcache tests with a 72-byte --basetemp 10 passed, 4 skipped (obs/tests_rev3_longtmp.log).
