# Result: t-2026-12-06-wmtm-improvise-validate

## Summary
The question was whether wmtm can trust the instances that improvise mode makes up (semantic-parsing-hitl ea005032, --mode improvise, arm C of t-2026-12-04-wmtm-manhin-ea005032), and whether a cheap filter could keep the faithful ones. Two blind judges saw only the sentence, the instance and its atoms, never the conclusion it fed or its verdict. They found that 23 of the 24 improvised instances that feed admitted proofs are faithful. The one exception is judged too strong: a portion read as a subset, which feeds one subset_is_part conclusion in C_r1. When only faithful instances are kept, C still gets 37/36/30 correct conclusions (range 30-37) with 1-2 wrong. That is the same wrong ids as before, and none of them rests on an improvised instance. A gets 21-22 and B 20-22, so the gain is well outside run-to-run noise. Of the 40 extra correct conclusions across the three runs, 39 still hold, and all 25 P-02 rows that C adds still hold.

The proof premises are cleaner than improvise mode in general, though. In a random sample of 60 improvised instances that are not in proofs, 11 are not faithful (4 too strong and 7 wrong, about 18%, 95% interval about 10-30%). The proofs are clean because today's rules read mostly time, part-whole and portion instances, and those are mostly faithful. Improvising is not reliable in general. None of the cheap filters I tested earns its place. An allow-list of the three named heads costs 0-2 correct conclusions per run, and so does a "templates the rule file reads" filter. Neither removes any wrong conclusion, because improvised instances caused none, and neither keeps a cleaner set than no filter (on the sample, 6 of 8 and 21 of 27 kept instances are faithful, against 49 of 60 unfiltered). A confidence discount changes nothing, because live admission has no confidence cutoff. **My recommendation is to run improvise as is, without a filter, as a shadow first.** Tag the conclusions whose proofs use improvised instances, and judge those conclusions again once the shadow has seen new notes, before any live use. The live switch is andy's decision. Nothing on the live bot was changed, and no parse calls were made.

## Question and data
- Runs: C_r1..r3 of t-2026-12-04-wmtm-manhin-ea005032 (ea005032 + --mode improvise, improvise.txt 3b50d13c), the frozen f3-ab notes (20 notes, 124 sentences). Specs, shadows and verdicts are unchanged from that task (EV_OLD = /srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032). 0 of 124 permitted parse calls used.
- Improvised entries per run: 241/238/241 (reply.improvised). After deduplication by (note, sentence, instance content with references resolved) there are 493 unique instances. Three entries repeat identical content within one sentence (r1 x2, r3 x1); each is judged once, and the filters drop every id of a signature.
- Proof instances: the improvised instances used by any admitted proof in any C run, deduplicated. There are 24, and they reproduce the earlier count of admitted correct proofs over improvised instances, 16/15/9. No admitted wrong or unsupported conclusion uses one.

## Method: blind judging
- tools/collect.py writes one worksheet with the 24 proof instances and the 60 sampled non-proof instances, shuffled together (seed 6122026). Each item has only a blind id, the note id, the sentence, the instance (references shown as their spans, no instance id) and the atoms it lowers to. The worksheet has no goals, rules, verdicts or proof membership. The key is kept in a separate file.
- Sample: from the 469 unique improvised instances that feed no admitted proof (all three runs), seed 20261206, n = 60. The population list and the draw are in data/sample.json.
- P-02 providers: 20 more improvised instances give C's added P-02 rows their premise predicate and are not on the first worksheet. They went on a second blind worksheet (tools/p02_src.py, tools/ws2.py).
- Judges: two independent subagents. Each got the worksheet text inline, was told not to read files or use tools, and used fixed definitions of faithful, too strong and wrong (prompt in the evidence directory). The merge rule was fixed before unblinding: the stricter label wins (wrong > too strong > faithful). They agree on 94 of 104 items. Judge 1 skipped one item (J083), and it was asked again on its own with the same prompt.
- I did not judge. In this session I had already seen proof terms while checking the shadow output format, so I was not blind.

## Acceptance items mapped to evidence
| # | item | status | where |
|---|---|---|---|
| 1 | proof-instance labels, blind; 60-sample labels with population and seed | done | TABLES.md sections 1-2; data/labels.json, data/sample.json; the worksheets with sentence text are only in the evidence directory |
| 2 | extra-conclusion table, holds or not on faithful only, by id; and C's added P-02 rows | done | TABLES.md sections 4-5, checked two ways: from the labels, and by re-running the shadow with only faithful improvised atoms (F2) |
| 3 | per-head counts | done | TABLES.md section 6 (by instance template; by the rule fed) |
| 4 | filters measured against A/B with run-to-run ranges, plus a recommendation | done | TABLES.md sections 7-8; the recommendation is above |

## Main results
- Proof instances (24): 23 faithful, 1 too strong, 0 wrong. The too-strong one is 7384f05003df (note 004843Z, sentence 3, template portion, heads Cardinality/GroupOf/SubsetOf). Both judges labelled it too strong. It feeds f936b028ff2c (subset_is_part, C_r1 only). Earlier, at note level, that conclusion was judged correct. So a premise that is too strong for its sentence can still give a conclusion that the whole note supports.
- 60-sample: 49 faithful, 4 too strong, 7 wrong. P-02 providers: 16 faithful, 3 too strong (all measure, note 153222Z), 1 wrong (locative, 004843Z).
- Extra conclusions on faithful instances only: 15/16 (r1), 15/15 (r2), 9/9 (r3). The labels and the re-run agree on every id.
- P-02 rows C adds: 9/9/7. All of them hold on faithful instances only. Some have a non-improvised provider too, and in the others at least one provider is faithful. The faithful-only re-run keeps P-02 at 10/10/8 of 33, against 1/1/1 for A and B.
- Per head (all 104 judged items): measure 20 faithful / 4 too strong / 0 wrong, time 11/1/0, part-whole 9/0/1, portion 5/1/0, witness 8/0/0, copular 3/0/3, activity 4/0/1, coref 0/2/0, generic 2/0/1, others small (TABLES.md). By rule fed (proof instances): month_class 10/0/0, subset_is_part 4/1/0, coref_part 4/0/0, partof_trans 1/0/0, coref_member, coref_patient, coref_possession and result_holds 1/0/0 each.

## Filters (measured: the C specs with the filtered improvised atoms removed, the same worker as before, scored with the same score_ab.py and p02.py)
| filter | correct r1/r2/r3 | correct range | wrong range | P-02 |
|---|---|---|---|---|
| none (canary: reproduces C) | 38/36/30 | 30-38 | 1-2 | 10/10/8 |
| drop all improvised (canary: = C without improvised proofs) | 22/21/21 | 21-22 | 1-2 | 4/5/3 |
| faithful only (oracle: needs the judges' labels) | 37/36/30 | 30-37 | 1-2 | 10/10/8 |
| drop only judged non-faithful | 37/36/30 | 30-37 | 1-2 | 10/10/8 |
| allow-list time, part-whole, portion | 36/34/30 | 30-36 | 1-2 | 8/8/4 |
| only templates the seeded rule file reads (22 templates) | 36/35/30 | 30-36 | 1-2 | 10/10/8 |
| confidence 0.5 on every improvised atom | 38/36/30 | 30-38 | 1-2 | 10/10/8 |
| A (prior task) | 22/22/21 | 21-22 | 1-1 | 1/1/1 |
| B (prior task) | 20/22/21 | 20-22 | 0-1 | 1/1/1 |

- Every filter that keeps improvised atoms stays at 30 or more correct in every run, above the A/B maximum of 22. The differences between filters (0-2 per run) are inside C's own run-to-run range (30-38), so no filter's gain or loss over "none" can be called real.
- The wrong counts (1/1/2) do not change under any filter. In unfiltered C the wrong ones are 153222Z coref_member 681ab8d57707 (all runs) and 051320Z coref_member 3ad065cd80ef (r3), and neither uses an improvised instance (data/proof_use.json).
- Precision on the judged items (TABLES.md section 8). The allow-list keeps 6/1/1 of the sample and drops 4 faithful proof instances (the named-entity, activity, witness and change-of-state instances that feed coref rules and result_holds). The rule-read filter keeps 21/4/2 of the sample (it drops 5 of the 7 wrong ones, but keeps all 4 too-strong ones and the too-strong proof instance) and drops 3 faithful proof instances (named-entity, activity and witness instances that feed coref rules). Neither is cleaner than no filter (49/4/7). The bad instances are spread over measure, coref, copular, part-whole and portion, so no template list separates them.
- The confidence discount is a no-op under today's admission: pc_admit has no confidence cutoff and the R-10 floor is off. With a floor turned on it would act like "drop all" on proofs from a single improvised premise, so it is not selective either.

## Recommendation
Run improvise as is, without a filter, as a shadow first. Reasons: on these notes its extra conclusions rest on faithful readings (39 of 40), they are outside A/B noise, and they cost no wrong conclusions. None of the cheap filters improves precision or removes a wrong conclusion. But about 18% of improvised instances in general are not faithful, and only today's rule coverage keeps them out of proofs. So the shadow should (a) tag each admitted conclusion whose proof uses an improvised instance (the fact-id join in tools/collect.py does this), (b) report that share, and (c) have those conclusions judged again on fresh notes before any live switch. If a rule that reads measure, coref or copular instances is added, the gate should be checked again, because those are the templates where the bad instances sit. Turning improvise off is defensible only as a way to avoid an unreviewed parse-time path. It would give up about 9-16 correct conclusions per run on this set.

## Limits
- The judges are two instances of the same LLM, not humans, so their errors may be correlated. The stricter-label merge offsets some leniency. The earlier conclusion verdicts were also single-judge.
- The sample is small. 11/60 not faithful has a 95% Wilson interval of about 10-30%. Per-template counts are mostly single digits.
- Only atoms were judged and filtered. 192 of the 493 unique improvised instances lower to no atoms of their own (they shape other instances' names or modifiers), and an atom filter cannot remove what they contribute.
- Three runs on 20 frozen notes. C's run-to-run range (30-38) is wide.
- The faithful-only filter is an oracle (it uses the judges' labels) and cannot be deployed as it stands. The allow-list was taken from the heads the order names, not tuned on these labels.
- In the P-02 "holds" column, a row counts as holding when any provider is non-improvised or faithful. The re-run checks the same thing with the real atoms.

## Stop-lines
No live change, no pin or mode change. No note text in the repository or this report, only ids, hashes, template, rule and predicate names, and counts. The worksheets, the judges' raw output (one-line reasons), the key files and all filtered specs and shadows are in /srv/hive-evidence/t-2026-12-06-wmtm-improvise-validate/ with SHA256SUMS. 0 parse calls (limit 124), so no 429 risk.

## Code
Branch hive/t-2026-12-06-wmtm-improvise-validate from wmtm main bfb46b5. reports/t-2026-12-06-wmtm-improvise-validate/: REPORT.md, TABLES.md, LEDGER.md, tools/ (collect.py, p02_src.py, ws2.py, merge.py, mkdrops.py, rule_reads.py, filter_run.py, tables.py, count_check.py, dup_check.py), data/ (note-text-free JSON: instances, labels, sample, proof_use, p02_src, rule_reads, tables, filter results). The tools read EV_OLD (score_ab.py and p02.py from the prior task) and the mh5 worktree, the same as that task.
