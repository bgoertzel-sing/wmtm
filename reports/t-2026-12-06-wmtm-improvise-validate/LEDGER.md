# Ledger: t-2026-12-06-wmtm-improvise-validate (ids, hashes, counts only)

Accepted 2026-12-05 22:12 PT. Base wmtm bfb46b5. Worktree projects/omegaclaw/worktrees/improvise-validate. Evidence: /srv/hive-evidence/t-2026-12-06-wmtm-improvise-validate (EV). Input: EV_OLD = /srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032 (C_r1..r3 parsed.jsonl, shadow specs, score_ab.py, p02.py), read only. Parse calls: 0.

## Sanity-gate checks (docs/EXPERIMENT_SANITY_GATE.md)
1. Known-answer canaries through the production path (pc_shadow worker, score_ab.py, p02.py):
   - filter "none" (the spec copied unchanged): admitted C/W/U 38/1/1, 36/1/2, 30/2/2 and P-02 10/10/8, equal to EV_OLD score_judged.json and p02.json.
   - filter "drop all improvised": correct 22/21/21, equal to EV_OLD's proof-level estimate (C without improvised-using proofs).
   - collect.py reproduces the admitted correct proofs over improvised instances, 16/15/9 (EV_OLD proof_improv.json).
2. Per-unit structural checks: score_ab.py asserts status ok / canary ok / negative not proved for every filtered run; there are 0 unjudged admitted goals in every filtered run (so no new verdicts were needed); merge.py refuses a label set with a missing item; ws2.py checks that every signature resolves; worksheet, key, sample and proof_use sha256 were unchanged after the iids_all fix (re-run of collect.py).
3. Found and fixed: 3 improvised entries repeat identical content in one sentence (count_check.py, dup_check.py). One of them (r3, a measure instance, faithful) has 1 atom under its second id. Drop filters now remove every id of a signature (iids_all). Re-run F0-F5: only P-02 changed for drop-all r3 (4 -> 3) and allow-list r3 (5 -> 4); F0, F2, F2b and F4 give identical counts and atoms removed to the first pass (filt_v1/ kept in EV). p02_src.py remapped: r3 row 2 measure_same now shows the faithful instance as its improvised provider (it was shown as non-improvised).
4. Blindness: the judges got only the worksheet text inline (no goals, verdicts, rules or proof membership; proof and sample items shuffled, seed 6122026) and were told not to use tools. The stricter-label merge rule was fixed before unblinding. I did not judge (I had seen proof terms while checking the format).

## Steps
- 22:12 collect.py -> 493 unique improvised instances, 24 proof instances, 469 non-proof population, sample of 60 (seed 20261206), worksheet of 84 items.
- 22:20 two blind judges (subagents) -> judges_raw.json (83 + 84 labels; J083 judged again for judge 1 together with worksheet2).
- p02_src.py: C's added P-02 rows 9/9/7; 20 improvised providers not on worksheet 1 -> worksheet2 (K001-K020), same two judges -> judges2_raw.json.
- merge.py -> labels.json: 104 items, agreement 94. Proof 23/1/0, sample 49/4/7, P-02 providers 16/3/1 (F/TS/W).
- rule_reads.py on seeded_rules.pettachainer-master.metta (sha 380227aa): 118 rule comments with "(reads: ...)", 22 templates read, 182 premise heads.
- filter_run.py F0-F5 (mkdrops.py writes the drop lists before the runs) -> filt/*/result.json; tables.py -> tables.json, TABLES.md.
