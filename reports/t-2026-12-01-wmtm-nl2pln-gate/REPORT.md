# t-2026-12-01-wmtm-nl2pln-gate: result 5 (addresses review 4 of result 4; review 3 rows kept below)

## Summary

The gate parsed 2 real notes (12 sentences) with PLN-RAG's NL2PLN parser through `CanonicalPLNParser.parse_batch` with provider caching, loaded the output into PeTTaChainer with the pinned rules, and checked whether anything beyond restatements proves. Review 3 accepted the numbers but failed result 3 on handling: note-derived atoms were committed to wmtm, the evidence folder was missing, two note fragments were quoted, and the adapter code had a digit-based instance test that the pre-committed mapping lacks. Results 4 and 5 make no new model calls. All note-derived files now live only in /srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/ (with SHA256SUMS), the local branch history has been rewritten so no commit on it contains them (older remote branches on the hive origin still hold earlier commits; see review 4 row 5), and this report carries only IDs, rule names, hashes and counts.

**The adapter finding changes the verdict.** Under the mapping as committed before the model calls (c750bd4), the 8 IsA subjects become SubsetOf instead of Member, and 8 extra subset_is_part goals prove on the engine. I judge all 8 **wrong**: each subject is a single named thing (a task, a post, a patch, a branch, a folder), so reading it as a part of its class is an adapter error. Under the committed mapping the gate therefore gives **7 correct and 8 wrong** note-dependent goals (6 of the correct ones are one inference pattern from one sentence, and 1 is a restatement). The 7 correct goals are unaffected by the mapping. With the undeclared digit test the result is 7 correct and 0 wrong, but that test was added after the first calls, so I do not count it.

**Recommendation:** do not run the full arm as-is. More wrong goals than correct ones under the pre-committed mapping fails the spirit of the pass rule (at least 22 correct and at most 6 wrong on the full run). If andy wants to continue, the cheaper next step is to pre-commit an instance rule (for example, the digit test or Name-binding extended to file/task identifiers) *before* any new calls, then rerun this same 2-note gate (about USD 0.31). Cost findings are unchanged: USD 0.15 to 0.16 per note, under half of Man Hin's A runs. Total spend USD 1.951 of the USD 3 cap; this result added USD 0.

## Review 4 findings, row by row

| # | Finding | Fix |
|---|---|---|
| 1 | Note paraphrase in harness/build_r3.py:47,49 (blocking) | The two evidence strings moved to private/evidence_strings_r3.json in the evidence folder; build_r3.py now loads them from there (format string, no eval). Rebuilding reproduces the 7 r3 conclusions exactly. I scanned the whole committed tree for 5-word fragments of the note text and note-derived names: no hits. |
| 2 | Key evidence unreadable (mode 600) | cacheprobe.json, gate_parser/engine_confirm.log and gate_parser_strict/engine_confirm_partial.log are now 644; no file under runs/ lacks group read. Strict goals 1-8 (S01-S08) were rerun one per process, so the "8 wrong" half rests on readable pergoal/g1-g8.json, not the partial log. private/ stays group-readable (640) for reviewers. |
| 3 | spent_task() spliced into spent() in gate_batch.py, gate_run.py | Fixed: spent() body restored; usd() added per script at that script's own rates; spent_task() defined after it. Tested in isolation: both return numbers, no NameError. |
| 4 | SHA256SUMS lists __pycache__ files | Regenerated from tracked files only (git ls-files); sha256sum -c passes in a clean checkout. |
| 5 | Old remote branches still hold note atoms | Not something I can change from here (no push credentials; andy's rule is not to request rewrites). The report no longer says history was rewritten without qualification: only the local branch was. Deleting hive/t-2026-12-01-wmtm-nl2pln-gate (ada5559) and ...-r2 (d1ba61d) on the origin is a human decision. |

## Review 3 findings, row by row

| # | Finding | Fix |
|---|---|---|
| 1 | Note-derived atoms committed (blocking) | Every run file (parses, checked parses, goals, engine output and logs, r2/r3 tables, usage, cache probe, hook inputs) moved to the evidence folder. The branch was rewritten from c750bd4 so that no commit contains `runs/`, the older REPORT.md versions, or the older build_r2/build_r3 versions that embedded goal atoms. build_r2.py and build_r3.py now read note-derived verdicts and names from `private/` in the evidence folder and write their tables there. REPORT.md lists goals as P01-P07 and S01-S08; the ID-to-atom map is in `private/goal_ids.json`. The basis column no longer paraphrases sentences. |
| 2 | No evidence folder | /srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/ with SHA256SUMS. It also holds `private/pre_rewrite.bundle`, a git bundle of the old branch (head d1ba61d), so the original commit timestamps (card a83d3f3, mapping c750bd4, notes f873f3a) stay verifiable. |
| 3 | Note wording in gate_notes.md | The two quoted fragments are removed, in the current file and, via the history rewrite, in f873f3a's rewritten counterpart. |
| 4 | Adapter instance test not the fixed mapping | Disclosed. `adapt_goals_batch.py` now documents that the digit test was added in code at 19:41:50, after the first calls, and `ADAPTER_STRICT=1` applies only the committed rule (sk_, quoted, bound by Name). Default mode still reproduces the committed 65 atoms byte for byte. Strict mode: same 65 atoms, 8 Member become SubsetOf, 36 goals become 44, the 7 earlier note-dependent goals are kept, and 8 subset_is_part goals are added. All 15 were run on the engine (below) and judged. **The strict result is the one that counts.** |
| 5 | Cap check per run | gate_parser.py, gate_batch.py and gate_run.py now check `spent_task()`, the sum over every usage.jsonl in the task's evidence runs, and record `cap_usd` and `spent_task` in run_meta. |
| 6 | Minor | canary_parser run_meta now states the 0.20/M rate; the old field is kept, labelled (the logged value did not change because that call had no cache reads). Caching wording corrected: the compat route returned no cache fields because litellm's OpenAI provider does not apply the injection point; that says nothing definite about the endpoint. Recovery is claimed only per note. |

## Engine results under both mappings

Engine sanity in every engine process: canary (Member grace person) proved, negative control (Member grace robot) returned only the population prior, add_fail 0, pred_fail 0. Rules seeded_rules.sph-660127d9.metta; PeTTa 3681b9b, PeTTaChainer bdae8d7e.

The strict run first ran all 15 goals in one process; goal 10 hit a Prolog stack resource error and I stopped it at 3.1 GB RSS. In result 5 **all 15 strict goals were rerun one per process** (`ONLY_GOALS`, ulimit 4 GB), so every strict proof now has its own readable JSON: runs/gate_parser_strict/pergoal/g1.json to g15.json (strict goals 1-8 = S01-S08, 9-15 = P01-P07), merged in engine_confirm_strict_merged.json. All 15 proved; in each process the canary proved, the negative control did not, add_fail 0, pred_fail 0. The earlier partial log is kept but no longer needed.

| ID | rule | default mapping (digit test) | committed mapping (strict) | C/W/U | kind |
|---|---|---|---|---|---|
| S01 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S02 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S03 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S04 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S05 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S06 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S07 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| S08 | subset_is_part | not a goal | proved | W | adapter error: named individual read as a subset |
| P01 | part_located | proved | proved | C | 2-premise inference |
| P02 | part_located | proved | proved | C | 2-premise inference |
| P03 | part_located | proved | proved | C | 2-premise inference |
| P04 | part_located | proved | proved | C | 2-premise inference |
| P05 | part_located | proved | proved | C | 2-premise inference |
| P06 | part_located | proved | proved | C | 2-premise inference |
| P07 | becauseof_cause | proved | proved | C | restatement |

Totals. Default mapping: 7 C, 0 W, 0 U. Committed mapping: 7 C, 8 W, 0 U. Verdicts are mine, checked against the private note text; the atoms behind each ID are in the evidence folder.

## Cost (unchanged from result 3)

| note | sentences | input | cache read | cache write | output | USD |
|---|---|---|---|---|---|---|
| ep-note-20261028T183317Z | 7 | 24697 | 3258 | 0 | 3248 | 0.151368 |
| ep-note-20261104T193740Z | 5 | 24683 | 3258 | 0 | 3476 | 0.155872 |

| run on the same 2 notes | total USD |
|---|---|
| A0 (t-2026-11-12 sentence_parse s1) | 0.727764 |
| A1 official (a1frozen) | 0.739772 |
| r1 | 0.737772 |
| r2 | 0.706563 |
| r3 | 0.755192 |
| B fixed (Clerk, bfixed) | 0.47972 |
| NL2PLN ordered path | 0.30724 |

Spend: result1_single 1.042644, result1_canary 0.071556, result2_batch 0.239848, result3_canary 0.104734, result3_cacheprobe 0.185396, result3_ordered 0.30724, total 1.951418. Rates: input 4, cache read 0.20, cache write 5, output 20 USD per M. Result 4 added no model calls.

## Atoms (ordered path)
Emitted 69, invented Implication rules dropped 4, loaded 65, renamed by adapter 8. Vocabulary heads among loaded atoms: 11/61. The parser hook lists 8 heads as preferred. Per-predicate counts are in runs/r3_tables.json in the evidence folder.

## What is where
- Repository (branch hive/t-2026-12-01-wmtm-nl2pln-gate): vocab_card.md, adapter_map.md, gate_notes.jsonl (ids, hashes, lengths), gate_notes.md, harness/, REPORT.md, SHA256SUMS.
- Evidence: /srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/ (runs/, private/, SHA256SUMS). Not in the repository.
