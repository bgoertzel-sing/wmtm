# WMTM three-parser pilot: result report (rev 4, review 3 fixes)

## Summary

We ran a 5-item, 8-question pilot from corpus v1_2 on three parsers (MH, PLN-RAG, Clerk) with Opus 5.5. At Anthropic's published Opus 5.5 rates the pilot spent USD 20.556 of the USD 22 hard cap (upper bound 21.819): MH 2.925, PLN-RAG 12.133 (this includes the first invalid run), and Clerk 5.498, now priced from Clerk's own token logs instead of the USD 0.15-per-call book value. Every system is scored under the same rule. Strict: MH 1 of 8 (by proof), PLN-RAG 0 of 8, Clerk 0 of 8. Lenient, where 'no proof' counts as right when the expected answer is 'unknown': MH 2, PLN-RAG 1, Clerk 0. PLN-RAG is INVALID because it dropped 7 ingest sentences across 5 of its 8 cases. Clerk is PARTIAL: it reached 2 items, admitted their 4 sentences, and answered 3 questions, all with 'no read', because it only proposed the transitivity rule and never admitted it.

Open for decision: the pilot can't rank the parsers yet. A full run of the 159 corpus questions plus the 45 extra multi-step questions recommended by the corpus review would cost about USD 436.46 at measured rates (159 questions: 326.75; 45 extra: 109.71). Before any full run I recommend two harness-only fixes: a retry on parse errors for PLN-RAG, and reading Clerk's tokens.jsonl as its spend meter. The full run needs andy's separate go.

Canary: the PLN-RAG canary v2 (ledger row 13) was VALID: 8 calls, USD 0.577 at published rates, 39.5 s; both ingest sentences went in, no fallback, query well aligned, proof non-empty, answer 'yes' as expected.

## Review 3 findings and what changed

| # | finding | fix |
|---|---|---|
| 1 | pilot/SHA256SUMS unreadable; __pycache__ outside the index | SHA256SUMS is now group r and has a hive-reviewer r ACL (mask r). harness/__pycache__ is deleted, and the index is rebuilt with `python3 -B` so none comes back. `find . ! -readable` by group is empty. |
| 2 | schema not in the report | Section 'Schema of results.json' below gives every field and type. |
| 3 | canary result missing | In the Summary and in 'Canary' below; also results.json canary. |
| 4 | time not kept; calls/tokens only in the ledger | results.json measures holds calls, tokens, USD and time per system and run; the table 'Calls, tokens, cost, time' is below. MH logged no timing, so its time is approximate, from file mtimes, and labelled that way. |
| 5 | Clerk token source not traced | See 'Where Clerk's token counts come from' below: the counts are provider-reported usage.prompt_tokens / usage.completion_tokens, written by the provider library shim Clerk loads, not by Clerk's own code. |
| 6 | ledger timezone; MH 36.78 arithmetic | Ledger note row timezone_correction_review3: earlier 'at' fields read as -07:00; order unchanged, so the cap history holds. MH full-run line now shows 458 calls x 0.0784 = 35.91, plus one cache-write call 0.873 = 36.78. |

## Review 2 findings and what changed (rev 3)

| # | finding | fix |
|---|---|---|
| 1 | scores not under one rule | Every answer now carries ok_strict and ok_lenient under one rule for all systems (results.json schema.scoring_rule). Strict: MH 1, PLN-RAG 0, Clerk 0. Lenient: MH 2, PLN-RAG 1 (T3-03-q2, same outcome as MH), Clerk 0. The hard-coded ok=False is gone. Also fixed: MH T5-05-q1 is now tagged path proof (the reader proved the uncorrected date) and is still wrong. |
| 2 | full-run cost answered the wrong question | The headline is now 159 + 45 extra = USD 436.46. The 45 are new two-or-more-step items (the corpus has only 15), costed at about 2 sentences each. The reviewer's 515 used Clerk at the 0.15 book value; with Clerk's measured per-call cost the Clerk share falls to 186.14 for the 159 questions. |
| 3 | Clerk spend was a book value | Priced from Clerk's own state/aradia-lib/artifacts/tokens.jsonl: smoke 5 calls USD 0.588, run2 8 calls 0.9719, run3 33 calls 3.7883, attempt1 has no token file so it stays booked at 0.15. Clerk total 5.498. No cache split was logged (cached=null), so the upper bound prices every prompt token at the cache-write rate, giving a total of 21.819. Either way the total is under 22. The 0.15 is not a per-call bound: the largest call cost 0.2113. Ledger row reprice_review2_clerk_tokens records this. |
| 4 | USD 10 statement contradicted the ledger | Rewritten from ledger rows 10 and 11; see 'Cap history' below. Rev 2's 'before andy's first raise' was wrong. |
| 5 | 91 evidence files unreadable | 32 directories under clerk_pilot/run*/home and smoke/clerk_smoke_home* were mode 700, so the reviewer ACL was masked. They are now group r-x, the mask is r-x, and no file in SHA256SUMS has a masked reviewer ACL. The four credentials/profile.json files hold only provider ('compatible'), a settings path, a 7-character source label, a name and flags. There is no key, and they are now readable for checking. |
| 6 | smaller gaps | The results.json schema is now a typed field map, not prose. SHA256SUMS.git no longer lists itself. The rest of finding 6 was cut off in the copy I received; please restate anything that is still open. |

## Canary

- PLN-RAG canary v2 (ledger row 13, plnrag/canary_v2/): VALID. Checks: valid=True, ingest_ok=True, n_ingest=2, n_texts=2, fallback_used=False, query_status=well_aligned, proof_nonempty=True, answer_starts_yes=True, expected=yes. 8 calls, 133885 prompt + 2075 completion tokens, USD 0.577, wall 39.5 s.
- MH: first MH call (cache_write 176370 tokens), logged in the ledger; no separate MH canary verdict was recorded.
- Clerk: Clerk smoke run before the pilot, booked in ledger rows 2 and 4; evidence in smoke/.

## Calls, tokens, cost, time (published Opus 5.5 rates)

| system | run | calls | input/prompt tokens | output tokens | USD | time |
|---|---|---|---|---|---|---|
| MH | first call (cache write) | 1 | 176416 (cache write 176370) | 258 | (in MH total) | n/a |
| MH | pilot parse | 26 | 4592859 (cache read 4409250) | 12235 | 2.925 MH total | ~144.3 s parse (block1 14.2 + rest 130.1), ~217.8 s results; approximate, file mtimes |
| PLN-RAG | canary | 8 | 133792 | 1476 | 0.5647 | 24.7 s wall |
| PLN-RAG | run | 57 | 1158830 | 27787 | 5.1911 | 363.6 s wall |
| PLN-RAG | canary_v2 | 8 | 133885 | 2075 | 0.577 | 39.5 s wall |
| PLN-RAG | run_v3 | 57 | 1157843 | 29634 | 5.2241 | 383.5 s wall |
| PLN-RAG | ledger rows 5-6 (preflight, spawn re-import) | 10 | see ledger | see ledger | (in PLN-RAG total 12.133) | n/a |
| Clerk | smoke | 5 | 131868 | 3027 | 0.588 (upper 0.7199) | 24.3 s wall |
| Clerk | run2 | 8 | 227086 | 3178 | 0.9719 (upper 1.199) | 27.9 s wall |
| Clerk | run3 | 33 | 842087 | 20999 | 3.7883 (upper 4.6304) | 216.0 s wall |
| Clerk | attempt1 | 1 | no token file | - | 0.15 (upper 0.2113) | n/a |

PLN-RAG run_v3 time per case: average 47.4086 s, median 42.3457 s (parse, ingest and query timed separately in the benchmark json). Time sources: benchmark json timing per case (parse/ingest/query); run wall_s = last minus first usage.jsonl t stamp; Clerk: first to last t stamp in tokens.jsonl (provider calls only); Clerk event clock in clerk_pilot_result.json agrees.

## Where Clerk's token counts come from

Clerk loads its provider library from PARSER_CLERK_HYPERNOIA_SRC (demo.py provider_environment), here the shim /home/openclaw/work/t-2026-11-18-wmtm-clerk-ab/shim/hypernoia-src/lib_llm_ext.py (sha256 69de161f2630efee6f7b923f1d5a81da5d988dab098f5bd7b7875b844007ea8e). Its _tokens_add writes one row per provider response to <state>/aradia-lib/artifacts/tokens.jsonl with prompt = response.usage.prompt_tokens and completion = response.usage.completion_tokens, i.e. provider-reported counts. cached = usage.prompt_tokens_details.cached_tokens (absent on this endpoint, so null). cost is 0.0 because the shim's _PRICE_IN/_PRICE_OUT are 0 and the endpoint returns no usage.cost. Clerk's own code (e2e6aba) does not write the file.

## Schema of results.json

Top level: status (str), schema (obj, this map), pins (obj of commit shas), parse_kind (obj str->str), scores (obj), spend (obj), measures (obj), canary (obj), full_run_estimate (obj), ledger_timezone_note (str), items (list).

| field | type | meaning |
|---|---|---|
| items[].id / tier | str | corpus v1_2 item id and tier |
| items[].traps | list[str] | trap labels |
| items[].sentences | list[str] | sentence ids (text only in evidence) |
| items[].gold_facts | list[str] | gold facts |
| items[].parses.mh | list[{sent:int,text:str,gloss:str,parse:obj}] | MH parse per sentence |
| items[].parses.plnrag | list[{case:str,sent:int,text:str,status:str,gloss:str,atoms:list[str],error:str\|null}] | PLN-RAG ingest per case and sentence |
| items[].parses.clerk | list[{sent:int,text:str,ok:bool,gloss:str,admitted:list[str],proposed_not_admitted:list[str],glance_status:str,failures:list[str]}] or 'not_run ...' | Clerk admission per sentence |
| items[].checklist[] | {gold:str, mh\|plnrag\|clerk:{status:hit\|partial\|miss\|not_run, why:str}} | gold fact check per system |
| items[].answers[] | {system:mh\|plnrag\|clerk, q:str, expected:str, got:str, ok:bool (=ok_strict), ok_strict:bool, ok_lenient:bool, path:proof\|LLM\|none, note:str} | one answer |
| scores.<system> | {n_questions:int, answered:int, strict_ok:int, lenient_ok:int, strict_ok_by_proof:int, + valid/notes} | scores; scores.rule:str |
| spend | {rates:str, by_system:{mh,plnrag,clerk:float}, total:float, total_upper:float, cap:float, clerk_detail:obj, clerk_basis:str, cap_history:str} | USD at published rates |
| measures.<system> | calls, tokens, usd, time + source strings | per-system measurement |
| canary.<name> | {ledger_row:int, verdict:str, checks:obj, calls:int, prompt:int, completion:int, usd_published:float, wall_s:float} or {note} | canary results |
| full_run_estimate | {corpus:obj, mh:{calls,usd_per_call_measured,usd,arithmetic}, plnrag:obj, clerk:obj, base_159_usd, extra_45_usd, total_usd:float, note:str} | full-run cost |

Path tag rule: mh: proof if the reader returned a proof term, else none. plnrag: LLM if fallback_used (precedence), else proof if proof non-empty, else none. clerk: none if 'no read' (no admitted derivation), proof if answer cites a derivation.

Scoring rule: strict: answer string equals expected (case-insensitive). lenient: strict, or expected 'unknown' and the system said it has no proof / doesn't know. Same rule for every system.

## Cap history

Ledger row 8 (plnrag_pilot_run1, 2026-11-26 23:30 local, -07:00; the ledger's '-08:00' label is wrong, see row timezone_correction_review3) took my running total from 6.783 to 13.272 at the litellm proxy rates. Row 10 (23:35) called that a USD 10 cap breach; row 11 (23:38) retracted it: cos answer 1 (andy: Raise) had already set the cap to USD 18 before that spend, so no cap was passed. At published rates the same pre-row-12 spend is USD 9.857, under 10 in any case. Rev 2 said the 13.272 came 'before andy's first raise'; that was wrong and contradicted row 11. What did go wrong: I mis-tracked the cap twice (rows 10/11 flip, and again on Nov 27) and priced at the wrong rates.

## Full-run cost (published Opus 5.5 rates)

- MH: 458 calls x 0.0784 = 35.91, plus one cache-write call 0.873 = 36.78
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

/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/: results.json (sha256 5040ee5d2b8aa5ce54886652f961326e06004dc18ef2b783365095f3bd4d2c0e), results.v1/v2/v3.json (earlier revisions), spend_ledger.jsonl, pricing files, plnrag/run_v3, clerk_pilot/run2 and run3 (now readable, including Clerk tokens.jsonl), mh/, harness/ (build_results_v2/v3/v4.py, build_report_v3/v4.py), SHA256SUMS. No repo code was changed and no live calls were made in rev 3 or rev 4.
