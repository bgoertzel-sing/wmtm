# WMTM three-parser pilot: result report (rev 3, review 2 fixes)

## Summary

We ran a 5-item, 8-question pilot from corpus v1_2 on three parsers (MH, PLN-RAG, Clerk) with Opus 5.5. At Anthropic's published Opus 5.5 rates the pilot spent USD 20.556 of the USD 22 hard cap (upper bound 21.819): MH 2.925, PLN-RAG 12.133 (this includes the first invalid run), and Clerk 5.498, now priced from Clerk's own token logs instead of the USD 0.15-per-call book value. Every system is scored under the same rule. Strict: MH 1 of 8 (by proof), PLN-RAG 0 of 8, Clerk 0 of 8. Lenient, where 'no proof' counts as right when the expected answer is 'unknown': MH 2, PLN-RAG 1, Clerk 0. PLN-RAG is INVALID because it dropped 7 ingest sentences across 5 of its 8 cases. Clerk is PARTIAL: it reached 2 items, admitted their 4 sentences, and answered 3 questions, all with 'no read', because it only proposed the transitivity rule and never admitted it.

Open for decision: the pilot can't rank the parsers yet. A full run of the 159 corpus questions plus the 45 extra multi-step questions recommended by the corpus review would cost about USD 436.46 at measured rates (159 questions: 326.75; 45 extra: 109.71). Before any full run I recommend two harness-only fixes: a retry on parse errors for PLN-RAG, and reading Clerk's tokens.jsonl as its spend meter. The full run needs andy's separate go.

## Review 2 findings and what changed

| # | finding | fix |
|---|---|---|
| 1 | scores not under one rule | Every answer now carries ok_strict and ok_lenient under one rule for all systems (results.json schema.scoring_rule). Strict: MH 1, PLN-RAG 0, Clerk 0. Lenient: MH 2, PLN-RAG 1 (T3-03-q2, same outcome as MH), Clerk 0. The hard-coded ok=False is gone. Also fixed: MH T5-05-q1 is now tagged path proof (the reader proved the uncorrected date) and is still wrong. |
| 2 | full-run cost answered the wrong question | The headline is now 159 + 45 extra = USD 436.46. The 45 are new two-or-more-step items (the corpus has only 15), costed at about 2 sentences each. The reviewer's 515 used Clerk at the 0.15 book value; with Clerk's measured per-call cost the Clerk share falls to 186.14 for the 159 questions. |
| 3 | Clerk spend was a book value | Priced from Clerk's own state/aradia-lib/artifacts/tokens.jsonl: smoke 5 calls USD 0.588, run2 8 calls 0.9719, run3 33 calls 3.7883, attempt1 has no token file so it stays booked at 0.15. Clerk total 5.498. No cache split was logged (cached=null), so the upper bound prices every prompt token at the cache-write rate, giving a total of 21.819. Either way the total is under 22. The 0.15 is not a per-call bound: the largest call cost 0.2113. Ledger row reprice_review2_clerk_tokens records this. |
| 4 | USD 10 statement contradicted the ledger | Rewritten from ledger rows 10 and 11; see 'Cap history' below. Rev 2's 'before andy's first raise' was wrong. |
| 5 | 91 evidence files unreadable | 32 directories under clerk_pilot/run*/home and smoke/clerk_smoke_home* were mode 700, so the reviewer ACL was masked. They are now group r-x, the mask is r-x, and no file in SHA256SUMS has a masked reviewer ACL. The four credentials/profile.json files hold only provider ('compatible'), a settings path, a 7-character source label, a name and flags. There is no key, and they are now readable for checking. |
| 6 | smaller gaps | The results.json schema is now a typed field map, not prose. SHA256SUMS.git no longer lists itself. The rest of finding 6 was cut off in the copy I received; please restate anything that is still open. |

## Cap history

Ledger row 8 (plnrag_pilot_run1, 2026-11-26 23:30) took my running total from 6.783 to 13.272 at the litellm proxy rates. Row 10 (23:35) called that a USD 10 cap breach; row 11 (23:38) retracted it: cos answer 1 (andy: Raise) had already set the cap to USD 18 before that spend, so no cap was passed. At published rates the same pre-row-12 spend is USD 9.857, under 10 in any case. Rev 2 said the 13.272 came 'before andy's first raise'; that was wrong and contradicted row 11. What did go wrong: I mis-tracked the cap twice (rows 10/11 flip, and again on Nov 27) and priced at the wrong rates.

## Full-run cost (published Opus 5.5 rates)

- MH: 458 calls at 0.0784 each = USD 36.78
- PLN-RAG: 159 cases at 0.653 each = USD 103.83
- Clerk: 3.75 calls per sentence and 6.0 per question at 0.1148 per call (measured) = USD 186.14
- 159 questions: USD 326.75. 45 extra multi-step questions: USD 109.71. Total about USD 436.46. Headline = the 159 corpus v1_2 questions plus the 45 extra two-or-more-step questions the corpus review recommended (order step 3). The corpus holds only 15 two-step questions, so the 45 are new items; costed at about 2 sentences each (MH 3 calls, 1 PLN-RAG case, Clerk 2 sentences + 1 question).

## Results by item (no corpus text)

| item | gold fact | MH | PLN-RAG | Clerk |
|---|---|---|---|---|
| T1-05 | 1 | hit | hit | hit |
| T1-05 | 2 | hit | partial | hit |
| T2-07 | 1 | hit | hit | hit |
| T2-07 | 2 | hit | hit | hit |
| T3-03 | 1 | hit | miss | not_run |
| T3-03 | 2 | hit | partial | not_run |
| T3-03 | 3 | hit | partial | not_run |
| T4-01 | 1 | hit | hit | not_run |
| T4-01 | 2 | partial | miss | not_run |
| T5-05 | 1 | miss | hit | not_run |

| question | system | ok strict | ok lenient | path |
|---|---|---|---|---|
| T1-05-q1 | mh | True | True | proof |
| T1-05-q2 | mh | False | False | none |
| T1-05-q1 | plnrag | False | False | none |
| T1-05-q2 | plnrag | False | False | none |
| T1-05-q1 | clerk | False | False | none |
| T1-05-q2 | clerk | False | False | none |
| T2-07-q1 | mh | False | False | none |
| T2-07-q1 | plnrag | False | False | LLM |
| T2-07-q1 | clerk | False | False | none |
| T3-03-q1 | mh | False | False | none |
| T3-03-q2 | mh | False | True | none |
| T3-03-q1 | plnrag | False | False | none |
| T3-03-q2 | plnrag | False | True | none |
| T4-01-q1 | mh | False | False | none |
| T4-01-q2 | mh | False | False | none |
| T4-01-q1 | plnrag | False | False | LLM |
| T4-01-q2 | plnrag | False | False | LLM |
| T5-05-q1 | mh | False | False | proof |
| T5-05-q1 | plnrag | False | False | LLM |

## Parse kinds

- mh: Typed instance frames per sentence (named-entity, witness, comparative, range/quantifier, group with count, activity, measure, time) with explicit cross-sentence coref; constructions it cannot map are listed as UNMAPPED with a code instead of being guessed. Reader turns them into PLN atoms over skolem constants and proves by rule.
- plnrag: The LLM writes PLN atoms directly, one call per sentence, with an ad-hoc predicate name invented per relation and often adds a general rule (transitivity). A reply that fails dspy's output parse drops the whole sentence.
- clerk: Admitted s-expression records over numbered individuals (a naming record per entity plus the relation), with general rules (transitivity, asymmetry) only recorded as proposals, not admitted. Questions are answered from admitted reads only, so with the rules unadmitted it derived nothing.

## Pins

MH 32722e26, PLN-RAG 4aa9fb77, Clerk e2e6aba; MH prompt sha256 54f4729f.

## Evidence

/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/: results.json (sha256 1005504758f1078508ab923490dc48ba3a398ef2761bd8f3eae8d819e12e3393), results.v1.json and results.v2.json (earlier revisions), spend_ledger.jsonl, pricing files, plnrag/run_v3, clerk_pilot/run2 and run3 (now readable, including Clerk tokens.jsonl), mh/, harness/ (build_results_v2/v3.py, build_report_v3.py), SHA256SUMS. No repo code was changed and no live calls were made in rev 3.
