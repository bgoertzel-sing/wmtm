"""Write pilot/report.md rev 3 from results.json v3. No corpus text: items by id, gold facts by index."""
import json, hashlib
p = "/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/"
R = json.load(open(p + "results.json")); rs = hashlib.sha256(open(p + "results.json", "rb").read()).hexdigest()
sp = R['spend']; f = R['full_run_estimate']; sc = R['scores']; by = sp['by_system']; cd = sp['clerk_detail']
L = ["# WMTM three-parser pilot: result report (rev 3, review 2 fixes)", "", "## Summary", "",
f"We ran a 5-item, 8-question pilot from corpus v1_2 on three parsers (MH, PLN-RAG, Clerk) with Opus 5.5. At Anthropic's published Opus 5.5 rates the pilot spent USD {sp['total']} of the USD 22 hard cap (upper bound {sp['total_upper']}): MH {by['mh']}, PLN-RAG {by['plnrag']} (this includes the first invalid run), and Clerk {by['clerk']}, now priced from Clerk's own token logs instead of the USD 0.15-per-call book value. Every system is scored under the same rule. Strict: MH {sc['mh']['strict_ok']} of 8 (by proof), PLN-RAG {sc['plnrag']['strict_ok']} of 8, Clerk {sc['clerk']['strict_ok']} of 8. Lenient, where 'no proof' counts as right when the expected answer is 'unknown': MH {sc['mh']['lenient_ok']}, PLN-RAG {sc['plnrag']['lenient_ok']}, Clerk {sc['clerk']['lenient_ok']}. PLN-RAG is INVALID because it dropped {sc['plnrag']['sentences_lost']} ingest sentences across {sc['plnrag']['cases_with_loss']} of its 8 cases. Clerk is PARTIAL: it reached 2 items, admitted their {sc['clerk']['sentences_admitted']} sentences, and answered 3 questions, all with 'no read', because it only proposed the transitivity rule and never admitted it.",
"",
f"Open for decision: the pilot can't rank the parsers yet. A full run of the 159 corpus questions plus the 45 extra multi-step questions recommended by the corpus review would cost about USD {f['total_usd']} at measured rates (159 questions: {f['base_159_usd']}; 45 extra: {f['extra_45_usd']}). Before any full run I recommend two harness-only fixes: a retry on parse errors for PLN-RAG, and reading Clerk's tokens.jsonl as its spend meter. The full run needs andy's separate go.",
"", "## Review 2 findings and what changed", "", "| # | finding | fix |", "|---|---|---|",
f"| 1 | scores not under one rule | Every answer now carries ok_strict and ok_lenient under one rule for all systems (results.json schema.scoring_rule). Strict: MH {sc['mh']['strict_ok']}, PLN-RAG {sc['plnrag']['strict_ok']}, Clerk {sc['clerk']['strict_ok']}. Lenient: MH {sc['mh']['lenient_ok']}, PLN-RAG {sc['plnrag']['lenient_ok']} (T3-03-q2, same outcome as MH), Clerk {sc['clerk']['lenient_ok']}. The hard-coded ok=False is gone. Also fixed: MH T5-05-q1 is now tagged path proof (the reader proved the uncorrected date) and is still wrong. |",
f"| 2 | full-run cost answered the wrong question | The headline is now 159 + 45 extra = USD {f['total_usd']}. The 45 are new two-or-more-step items (the corpus has only 15), costed at about 2 sentences each. The reviewer's 515 used Clerk at the 0.15 book value; with Clerk's measured per-call cost the Clerk share falls to {f['clerk']['usd']} for the 159 questions. |",
f"| 3 | Clerk spend was a book value | Priced from Clerk's own state/aradia-lib/artifacts/tokens.jsonl: smoke {cd['smoke']['calls']} calls USD {cd['smoke']['usd']}, run2 {cd['run2']['calls']} calls {cd['run2']['usd']}, run3 {cd['run3']['calls']} calls {cd['run3']['usd']}, attempt1 has no token file so it stays booked at 0.15. Clerk total {by['clerk']}. No cache split was logged (cached=null), so the upper bound prices every prompt token at the cache-write rate, giving a total of {sp['total_upper']}. Either way the total is under 22. The 0.15 is not a per-call bound: the largest call cost {max(v.get('max_call_usd',0) for v in cd.values())}. Ledger row reprice_review2_clerk_tokens records this. |",
"| 4 | USD 10 statement contradicted the ledger | Rewritten from ledger rows 10 and 11; see 'Cap history' below. Rev 2's 'before andy's first raise' was wrong. |",
"| 5 | 91 evidence files unreadable | 32 directories under clerk_pilot/run*/home and smoke/clerk_smoke_home* were mode 700, so the reviewer ACL was masked. They are now group r-x, the mask is r-x, and no file in SHA256SUMS has a masked reviewer ACL. The four credentials/profile.json files hold only provider ('compatible'), a settings path, a 7-character source label, a name and flags. There is no key, and they are now readable for checking. |",
"| 6 | smaller gaps | The results.json schema is now a typed field map, not prose. SHA256SUMS.git no longer lists itself. The rest of finding 6 was cut off in the copy I received; please restate anything that is still open. |",
"", "## Cap history", "", sp['cap_history'], "",
"## Full-run cost (published Opus 5.5 rates)", "",
f"- MH: {f['mh']['calls']} calls at {f['mh']['usd_per_call_measured']} each = USD {f['mh']['usd']}",
f"- PLN-RAG: {f['plnrag']['cases']} cases at {f['plnrag']['usd_per_case_measured']} each = USD {f['plnrag']['usd']}",
f"- Clerk: {f['clerk']['calls_per_sentence']} calls per sentence and {f['clerk']['calls_per_question']} per question at {f['clerk']['usd_per_call_measured']} per call (measured) = USD {f['clerk']['usd']}",
f"- 159 questions: USD {f['base_159_usd']}. 45 extra multi-step questions: USD {f['extra_45_usd']}. Total about USD {f['total_usd']}. {f['note']}", "",
"## Results by item (no corpus text)", "", "| item | gold fact | MH | PLN-RAG | Clerk |", "|---|---|---|---|---|"]
for it in R['items']:
    for k, c in enumerate(it['checklist']):
        L.append(f"| {it['id']} | {k+1} | {c['mh']['status']} | {c['plnrag']['status']} | {c['clerk']['status']} |")
L += ["", "| question | system | ok strict | ok lenient | path |", "|---|---|---|---|---|"]
for it in R['items']:
    for a in it['answers']:
        L.append(f"| {a['q']} | {a['system']} | {a['ok_strict']} | {a['ok_lenient']} | {a['path']} |")
L += ["", "## Parse kinds", ""] + [f"- {k}: {v}" for k, v in R['parse_kind'].items()]
L += ["", "## Pins", "", f"MH {R['pins']['mh'][:8]}, PLN-RAG {R['pins']['plnrag'][:8]}, Clerk {R['pins']['clerk'][:7]}; MH prompt sha256 {R['pins']['mh_prompt_sha256'][:8]}.", "",
"## Evidence", "", f"/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/: results.json (sha256 {rs}), results.v1.json and results.v2.json (earlier revisions), spend_ledger.jsonl, pricing files, plnrag/run_v3, clerk_pilot/run2 and run3 (now readable, including Clerk tokens.jsonl), mh/, harness/ (build_results_v2/v3.py, build_report_v3.py), SHA256SUMS. No repo code was changed and no live calls were made in rev 3."]
open(p + "report.md", "w").write("\n".join(L) + "\n")
print(hashlib.sha256(open(p + "report.md", "rb").read()).hexdigest()[:12])
