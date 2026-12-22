# T2: WMTM turnover in dialogue (F4 frozen working memory)

Status: all six final-code (fix 7) flag-on replays and the flag-off identity check are done; numbers below come from final-code runs only. After those runs only comments and one docstring in wmtm/api.py changed. Numbers here are ids/counts/hashes only; no transcript text.

## Files
- baseline_flag_off.md: flag-off replays of the four dev6 omega transcripts (F4 reproduction), plus WMTM-only flag-off replays of s1_oa A0_s0 and A0_s1, whose omega runs had no WMTM (not counted as F4 reproduction).
- flag_on.md: flag-on replays, every agent.
- identity.md: flag-off byte-identity to eb34fb6 (fixed clock, hashes).
- arm_c.md: what the flag does for arm C (omega pin, flags file, same WMTMMemory constructor).
- sim_gap.md: why the 12-14 bounded_stimulus sim did not show F4.

## How to turn it on
- Set the environment variable `WMTM_WM_TURNOVER=1` (runtime_config key `wm_turnover`, default false) for the process that runs WMTM.
- Leave `WMTM_WM_TURNOVER_RECENT` (3) and `WMTM_WM_TURNOVER_GRACE` (30) unset: the replays in flag_on.md use these defaults.
- omega at 43b0b76 pins WMTM 007ca489, which does not contain the flag, and its pin check refuses other commits unless `OMEGA_ALLOW_WMTM_DRIFT=1`. A run with the flag needs a WMTM checkout at the reviewed commit and either a moved pin or that override. See arm_c.md.

## Causes found (flag off, eb34fb6 + harness pin 007ca48)
1. Display counted as use: record_use on shown items (api.py:453) and _reinforce +2 (orchestrator.py:621) keep residents hot.
2. Readmit boost (store.py:65) re-raises resident STI; lowest-STI eviction (store.py:150) then evicts the newest items.
3. Multi-line notes lost their text: the journal is parsed line by line and the EventNote regex (recall_bridge.py:34, same line at 007ca48) needs the closing quote on the same line, so a multi-line turn gets an empty event_note and has no note text to match in recall.
4. Admission starvation: new turns enter WM only via recall admit (api.py:360); the recall loop (api.py:346-368) admits only what matches the query, within the recall budget. Neither commit has a path that admits the newest turns as such; the fix adds one (newest_clusters).
5. Same code at the harness pin 007ca48 (exact lines from git show, eb34fb6 -> 007ca48): record_use on shown items api.py:453 -> :438; recall admit initial_sti api.py:360 -> :346; _reinforce orchestrator.py:621 -> :506 (called :782 -> :664); readmit boost existing.attention.boost store.py:65 -> :65; lowest-STI eviction store.py:150 -> :149. The logic is the same at both commits, so F4 has the same cause in the harness as on main. (Line numbers in causes 1-4 are at eb34fb6.)

## Fixes (all behind wm_turnover, default off)
See README.md flag table row `wm_turnover`; tests in tests/test_wm_turnover.py (19). Run against base eb34fb6 (wmtm-t2-base, re-run 2026-12-22 17:17 with the final test file): all 14 flag-on tests fail, all 5 flag-off tests pass. Several of the 14 fail because the new API is missing (TypeError/AttributeError), not because of behaviour, so this is not a per-fix revert check.

## Admission formula history
The admission STI was changed after looking at flag-on replays of the omega transcripts, so these replays are not a held-out test of the final formula.
1. Review 1 (F1) found that semantic recall admits were clamped to at most 10 and evicted in the same call.
2. First fix: recall admits scaled up to the resident median. They tied with the newest turns and evicted them; A0_s1 at r200 had 17/23/19 recent, so A3 failed for two agents.
3. Next version: recall admits lifted to the resident lower quartile, newest-turn admits at the resident median. A0_s1 failed A3 for one agent (recent at r200: KPTSG 16, MJFMX 23, OUBDT 22; result json sha256 prefix f263398459).
4. Final version (fix 7): newest-turn admits enter at the resident max, floor 10. Recall admits are unchanged from step 3. All results in flag_on.md use this version.

## Limits (read before any decision on live use)
Figures in 1 and 2 come from the end-of-run state files of all six flag-on replays (18 agents).
1. Most evicted items were in working memory only briefly. Of the last 500 forget records per agent, 265-319 were evicted at age 3 or less and 147-206 at age 1 or less. None was evicted at age 0, so the same-call eviction from review 1 (F1) does not appear in these records. Older forget records are pruned and were not checked this way.
2. STI barely separates residents with the flag on. The middle half of the 60 items spans only 5.6-11.2 STI points per agent, around medians of 178-209 (A0 runs) and 58-72 (dev6 runs). STI is therefore a weak ranking signal among residents.
3. The replay does not rebuild the live store exactly. Flag off, R_s1 ends with 25 items per agent, not 60, and the s1_oa replays end with far fewer than 60. Possible reasons are that the replay makes no hook.check redo calls and no items() reads; this was not tested.
