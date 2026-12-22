# T2: WMTM turnover in dialogue (F4 frozen working memory)

Status: DRAFT (flag-on replays pending). Numbers here are ids/counts/hashes only; no transcript text.

## Files
- baseline_flag_off.md: flag-off replays of the four dev6 omega transcripts (cause reproduction).
- flag_on.md: flag-on replays, every agent.
- identity.md: flag-off byte-identity to eb34fb6 (fixed clock, hashes).
- arm_c.md: what the flag does for arm C (omega pin, flags file, same WMTMMemory constructor).
- sim_gap.md: why the 12-14 bounded_stimulus sim did not show F4.

## Causes found (flag off, eb34fb6 + harness pin 007ca48)
1. Display counted as use: record_use on shown items (api.py:451) and _reinforce +2 (orchestrator.py:621) keep residents hot.
2. Readmit boost (store.py:63) re-raises resident STI; lowest-STI eviction (store.py:148) then evicts the newest items.
3. Multi-line notes lost text, so new turns matched nothing in semantic recall.
4. Admission starvation: new turns enter WM only via recall admit (api.py:357, STI<=10); the semantic loop (api.py:346-368) uses the recall budget before the newest path, so newest turns are evicted at age 0.
5. Same code at the harness pin 007ca48 (exact lines from git show, eb34fb6 -> 007ca48): record_use on shown items api.py:453 -> :438; recall admit initial_sti api.py:360 -> :346; _reinforce orchestrator.py:621 -> :506 (called :782 -> :664); readmit boost existing.attention.boost store.py:65 -> :65; lowest-STI eviction store.py:150 -> :149. The logic is the same at both commits, so F4 has the same cause in the harness as on main. (Lines 1-4 above cite the nearby statement or block start at eb34fb6.)

## Fixes (all behind wm_turnover, default off)
See README.md flag table row `wm_turnover`; tests in tests/test_wm_turnover.py (16). Run against base eb34fb6 (wmtm-t2-base, 08:28): all 11 flag-on tests fail, all 5 flag-off tests pass. Several of the 11 fail because the new API is missing (TypeError/AttributeError), not because of behaviour, so this is not a per-fix revert check.
