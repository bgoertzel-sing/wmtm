"""Write pilot/report.md v2 from results.json v2. No corpus text: items by id, gold facts by index."""
import json, hashlib
p = "/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/"
R = json.load(open(p + "results.json")); rs = hashlib.sha256(open(p + "results.json", "rb").read()).hexdigest()
sp = R['spend']; f = R['full_run_estimate']; sc = R['scores']; by = sp['by_system']
L = ["# WMTM three-parser pilot: result report (rev 2, review 1 fixes)", "", "## Summary", "",
f"We ran a 5-item, 8-question pilot from corpus v1_2 on three parsers (MH, PLN-RAG, Clerk) with Opus 5.5. Repriced at Anthropic's published Opus 5.5 rates, the pilot spent USD {sp['total']} of the USD 22 hard cap: MH {by['mh']}, PLN-RAG {by['plnrag']} (this includes the first invalid run), and Clerk {by['clerk']} (booked at the USD 0.15-per-call ceiling). MH is the only valid, complete result: {sc['mh']['ok']} of 8 correct, and {sc['mh']['proof']} of those came from a proof. PLN-RAG is INVALID. It dropped {sc['plnrag']['sentences_lost']} ingest sentences across {sc['plnrag']['cases_with_loss']} of its 8 cases (dspy parse errors) and got 0 of 8 right. Clerk is PARTIAL. It admitted all {sc['clerk']['sentences_admitted']} sentences of the 2 items it reached and answered 3 questions, all 'no read'. It held the base relations but admitted no transitivity rule, so it derived nothing and got 0 right.",
"",
f"Open for decision: the pilot can't rank the parsers yet. A full run of all 159 questions would cost about USD {f['total_usd']} (MH {f['mh']['usd']}, PLN-RAG {f['plnrag']['usd']} measured, Clerk {f['clerk']['usd']} as a ceiling upper bound). Before a full run I recommend two harness-only fixes: PLN-RAG retry on parse error, and real token metering for Clerk. The full run needs andy's separate go.",
"", "## Review 1 findings and what changed", "",
"| # | finding | fix |", "|---|---|---|",
f"| 1 | wrong rates (litellm Opus 5 proxy 5/25) | All rows repriced from their own token counts at the published Opus 5.5 rates (4/20, cache read 0.20, write 5). See pricing_opus55_published.json; the old file is kept as pricing.v1_litellm_proxy.json. The ledger row reprice_review1 gives the total before run 3 as 17.008. With the USD 4.95 that was freed, Clerk run 3 continued, with its cap guard set to that amount. The total is now {sp['total']}. |",
f"| 2 | results.json is not the step-2 deliverable | results.json v2 (sha256 {rs}): for each item, its sentences, gold facts, each system's parse with a one-line gloss, checklist hit/partial/miss/not_run for each gold fact with a reason, and path-tagged answers. It also has parse_kind (what kind of parse each system makes), a schema, pins and the full-run estimate. It is built by harness/build_results_v2.py; the checklist calls are my judgment, with a reason for each. |",
"| 3 | corpus text in git, report, chat | The branch was rebuilt from base and was never pushed, so no commit with corpus text remains. Git now holds only this report (no corpus text), the harness scripts, and SHA256SUMS of the evidence files. Corpus-bearing files (results.json, run outputs) stay only in the evidence folder. Chat will get only this summary. |",
"| 4 | commit pins not recorded | results.json pins: MH 32722e26, PLN-RAG 4aa9fb77, Clerk e2e6aba (from setup/pins.txt). MH prompt sha256 54f4729f. Clerk and PLN-RAG build their prompts inside the pinned code, so I took no separate prompt hash. |",
f"| 5 | missing statements | See 'USD 10 cap' and 'Full-run cost' below. |",
"| 6 | path tags contradict the rule | PLN-RAG: fallback_used now takes precedence and is tagged LLM (T2-07-q1, T4-01-q1, T4-01-q2, T5-05-q1). In each of these the fallback query proved an unrelated stored fact, and the answer was 'I don't know', scored wrong. MH T3-03-q2: lenient scoring, where 'no proof' counts as correct for expected 'unknown'. This is stated in the schema. |",
"| 7 | evidence hygiene | pilot/SHA256SUMS now covers every readable pilot file. mh/SHA256SUMS.mh is stale for spend_ledger.jsonl, which grew after hashing; the new file supersedes it. I checked all four Clerk credentials/profile.json files (295 bytes each): none holds a key pattern. The first Clerk child wrapper was recovered and archived as harness/clerk_child_metered.run1.py; its sha256 a92f6346 matches harness.sha. The PLN-RAG v3 count is 7 lost sentences, not 6. |",
"| 8 | first PLN-RAG run not stopped on repeating API errors | Correct: 36 response_format rejections repeated, and I let the run finish (USD 5.19 at published rates). That broke the order's stop rule. Later runs had a cap guard but no repeat-error stop; v3 had 0 API errors. |",
"| 9 | gpt-4o-mini in the feature config | This is the SENF feature-provider default (langextract model id) under provider 'none', so it is never called. The usage logs show only claude-opus-5-5. |",
"", "## USD 10 cap", "", sp['usd10_breach'], "",
"## Full-run cost (published Opus 5.5 rates)", "",
f"- MH: {f['mh']['calls']} calls at {f['mh']['usd_per_call_measured']} each (measured) = USD {f['mh']['usd']}",
f"- PLN-RAG: {f['plnrag']['cases']} cases at {f['plnrag']['usd_per_case_measured']} each (measured) = USD {f['plnrag']['usd']}",
f"- Clerk: {f['clerk']['usd_per_sentence_ceiling']} per sentence and {f['clerk']['usd_per_question_ceiling']} per question at the ceiling = USD {f['clerk']['usd']} (upper bound)",
f"- Total about USD {f['total_usd']}. {f['note']}", "",
"## Results by item (no corpus text)", "", "| item | gold fact | MH | PLN-RAG | Clerk |", "|---|---|---|---|---|"]
for it in R['items']:
    for k, c in enumerate(it['checklist']):
        L.append(f"| {it['id']} | {k+1} | {c['mh']['status']} | {c['plnrag']['status']} | {c['clerk']['status']} |")
L += ["", "| question | system | expected | ok | path |", "|---|---|---|---|---|"]
for it in R['items']:
    for a in it['answers']:
        L.append(f"| {a['q']} | {a['system']} | (in results.json) | {a['ok']} | {a['path']} |")
L += ["", "## Parse kinds", ""] + [f"- {k}: {v}" for k, v in R['parse_kind'].items()]
L += ["", "## Spend ledger (published rates)", "", f"Total USD {sp['total']} of 22. By system: {json.dumps(by)}. Clerk is booked at the ceiling; real tokens were not measured, because the metering hook's stderr lines never reached the log.", "",
"## Evidence", "", "In /srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/: results.json, spend_ledger.jsonl, pricing_opus55_published.json, plnrag/run_v3, clerk_pilot/run3 (and run2), mh/, harness/, SHA256SUMS. No repo code was changed."]
open(p + "report.md", "w").write("\n".join(L) + "\n")
print(hashlib.sha256(open(p + "report.md", "rb").read()).hexdigest()[:12])
