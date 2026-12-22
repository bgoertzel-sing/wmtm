# G1c rule (committed before the first replay)

**Superseded: the rerun is on hold and will have a new rule file.**

Task t-2026-12-22-omega-collapse-g1c-rerun-fixed-memory. One rerun of the G1b gate with T2's turnover flag on. $0, offline.

## Pin and flags
- Replayed memory: wmtm 65cb77abc3c66c73f87acc1d16f094320f56ce00 (named by cos; G1b's main 46d08da plus T2's 1e12645), clean worktree.
- Flag: `WMTM_WM_TURNOVER=1`, its sub-settings at their defaults (wm_turnover_recent 3, wm_turnover_grace 30). No other `WMTM_*` variable. All other flags as the omega-collapse provider sets them, as in G1b. omega-collapse at 43b0b76, as in G1b.
- Driver: G1b's `tools/g1b_replay.py`, run by `tools/g1c_replay.py`, which substitutes the wmtm folder, passes the flag, and records the flag value on every config read.
- G1b replayed wmtm eb34fb6. The pin therefore also contains the code merged between eb34fb6 and T2. Canary 1 tests that this makes no difference with the flag off.

## Unchanged from G1b (c00ff91)
- `tools/g1b_sensors.py` with CONST: novelty K13/T.10; relatedness K5/T.02; uptake K13/T.02; closure K13/T.30. No recalibration.
- `tools/g1b_needs.py`, `tools/g1b_calibrate.py`, `tools/g1_sensors.py`, `tools/g1_analyze.py` (kind-to-need map, marks, analysis).
- Row 1: eta^2 >= .10 for at least 3 of 5 needs, R runs. Row 2: each kind's primary need falls by at least 2 SE, R runs pooled over agents. Row 3: at least 20 of 60 items from the last 20 rounds.

## Runs, in this order, one at a time
R_s0, R_s1, D2g_s0, D2g_s1 from /home/omegarunner/work/dev6_runs/do3/ (read-only). D2g is only for resting values (and row 3's pooled mean below).

## Checks before the full runs (D2g data only)
1. Canary: D2g_s0, rounds 1-5, flag OFF at the pin. Expected: needs, item counts and STI equal to G1b's stored rows.
2. Pilot: D2g_s0, rounds 1-25, flag ON. Expected: structural check passes and every config read returns wm_turnover True.
These are tool checks. No gate row is computed from them.

## When a run counts
- A run counts if it exits 0 and passes `g1c_check.py struct`: the same reads as G1b in the same order, no unexpected empty store, at most 60 items, flag read as True every time.
- A completed run is never repeated because of its result. If a completed run fails the structural check, I stop and ask cos.
- A run is killed and restarted only if another heavy replay starts on vm3 while it is running, before any of its numbers are looked at. Each such event is reported.
- Replays use the wall clock, as in G1b, so they can vary slightly with load. Start time, wall time and load are recorded.

## Verdict
- Scored once with the unchanged `g1_analyze.py`, R runs for rows 1 and 2.
- Row 3's verdict is that code's own output, the mean over the agents of all four runs. The R-only mean is reported beside it, and any disagreement between the two is stated.
- PASS only if all three rows pass. If any row fails: this design stops, with no further sensor redesign or rerun. The G1 and G1b FAILs stand either way.

## Known limit, fixed in advance
The driver keeps an item's first admission cycle even if the item leaves working memory and returns. With the flag on, items leave and return more often. This is G1b's behaviour and is not changed.
