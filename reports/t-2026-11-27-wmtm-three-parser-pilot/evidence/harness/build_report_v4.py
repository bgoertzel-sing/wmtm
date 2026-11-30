"""Write pilot/report.md rev 4: rev 3 report (build_report_v3.py) + review 3 fixes: schema in report, canary,
per-system measures (calls/tokens/cost/time), Clerk token source, MH full-run arithmetic, ledger timezone. No corpus text."""
import json, hashlib, subprocess, sys
p = "/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/"
subprocess.run([sys.executable, "-B", p + "harness/build_report_v3.py"], check=True, stdout=subprocess.DEVNULL)
R = json.load(open(p + "results.json")); rs = hashlib.sha256(open(p + "results.json", "rb").read()).hexdigest()
t = open(p + "report.md").read()
M = R['measures']; C = R['canary']['plnrag_canary_v2']; f = R['full_run_estimate']
t = t.replace("(rev 3, review 2 fixes)", "(rev 4, review 3 fixes)")
t = t.replace("The full run needs andy's separate go.", "The full run needs andy's separate go.\n\nCanary: the PLN-RAG canary v2 (ledger row 13) was VALID: %d calls, USD %s at published rates, %s s; both ingest sentences went in, no fallback, query well aligned, proof non-empty, answer 'yes' as expected." % (C['calls'], C['usd_published'], C['wall_s']), 1)
t = t.replace("- MH: %d calls at %s each = USD %s" % (f['mh']['calls'], f['mh']['usd_per_call_measured'], f['mh']['usd']), "- MH: %s" % f['mh']['arithmetic'])
r3 = ["## Review 3 findings and what changed", "", "| # | finding | fix |", "|---|---|---|",
 "| 1 | pilot/SHA256SUMS unreadable; __pycache__ outside the index | SHA256SUMS is now group r and has a hive-reviewer r ACL (mask r). harness/__pycache__ is deleted, and the index is rebuilt with `python3 -B` so none comes back. `find . ! -readable` by group is empty. |",
 "| 2 | schema not in the report | Section 'Schema of results.json' below gives every field and type. |",
 "| 3 | canary result missing | In the Summary and in 'Canary' below; also results.json canary. |",
 "| 4 | time not kept; calls/tokens only in the ledger | results.json measures holds calls, tokens, USD and time per system and run; the table 'Calls, tokens, cost, time' is below. MH logged no timing, so its time is approximate, from file mtimes, and labelled that way. |",
 "| 5 | Clerk token source not traced | See 'Where Clerk's token counts come from' below: the counts are provider-reported usage.prompt_tokens / usage.completion_tokens, written by the provider library shim Clerk loads, not by Clerk's own code. |",
 "| 6 | ledger timezone; MH 36.78 arithmetic | Ledger note row timezone_correction_review3: earlier 'at' fields read as -07:00; order unchanged, so the cap history holds. MH full-run line now shows %s. |" % f['mh']['arithmetic'], ""]
t = t.replace("## Review 2 findings and what changed", "\n".join(r3) + "\n## Review 2 findings and what changed (rev 3)", 1)
L = ["", "## Canary", ""]
L += ["- PLN-RAG canary v2 (ledger row 13, plnrag/canary_v2/): VALID. Checks: " + ", ".join("%s=%s" % kv for kv in C['checks'].items()) + ". %d calls, %d prompt + %d completion tokens, USD %s, wall %s s." % (C['calls'], C['prompt'], C['completion'], C['usd_published'], C['wall_s']),
      "- MH: " + R['canary']['mh_canary_acquisition']['note'] + ".", "- Clerk: " + R['canary']['clerk_smoke']['note'] + "."]
L += ["", "## Calls, tokens, cost, time (published Opus 5.5 rates)", "", "| system | run | calls | input/prompt tokens | output tokens | USD | time |", "|---|---|---|---|---|---|---|"]
mh = M['mh']; mt = mh['time']
L.append("| MH | first call (cache write) | 1 | %d (cache write %d) | %d | (in MH total) | n/a |" % (mh['canary_acquisition']['input'], mh['canary_acquisition']['cache_write'], mh['canary_acquisition']['output']))
L.append("| MH | pilot parse | 26 | %d (cache read %d) | %d | %s MH total | ~%s s parse (block1 %s + rest %s), ~%s s results; approximate, file mtimes |" % (mh['pilot_parse']['input'], mh['pilot_parse']['cache_read'], mh['pilot_parse']['output'], mh['usd'], mt['parse_total_s'], mt['block1_s'], mt['rest_s'], mt['results_s']))
for k, v in M['plnrag']['runs'].items():
    L.append("| PLN-RAG | %s | %d | %d | %d | %s | %s s wall |" % (k, v['calls'], v['prompt'], v['completion'], v['usd'], v['wall_s']))
L.append("| PLN-RAG | ledger rows 5-6 (preflight, spawn re-import) | 10 | see ledger | see ledger | (in PLN-RAG total %s) | n/a |" % M['plnrag']['usd'])
for k, v in M['clerk']['runs'].items():
    L.append("| Clerk | %s | %d | %s | %s | %s (upper %s) | %s |" % (k, v['calls'], v['prompt'] if v['prompt'] is not None else 'no token file', v['completion'] if v['completion'] is not None else '-', v['usd'], v['usd_upper'], ("%s s wall" % M['clerk']['wall_s'][k]) if k in M['clerk']['wall_s'] else 'n/a'))
L += ["", "PLN-RAG run_v3 time per case: average %s s, median %s s (parse, ingest and query timed separately in the benchmark json). Time sources: %s; Clerk: %s." % (M['plnrag']['time_avg_case_s'], M['plnrag']['time_median_case_s'], M['plnrag']['time_source'], M['clerk']['time_source'])]
L += ["", "## Where Clerk's token counts come from", "", M['clerk']['token_source']]
L += ["", "## Schema of results.json", "", "Top level: status (str), schema (obj, this map), pins (obj of commit shas), parse_kind (obj str->str), scores (obj), spend (obj), measures (obj), canary (obj), full_run_estimate (obj), ledger_timezone_note (str), items (list).", "",
      "| field | type | meaning |", "|---|---|---|",
      "| items[].id / tier | str | corpus v1_2 item id and tier |", "| items[].traps | list[str] | trap labels |", "| items[].sentences | list[str] | sentence ids (text only in evidence) |", "| items[].gold_facts | list[str] | gold facts |",
      "| items[].parses.mh | list[{sent:int,text:str,gloss:str,parse:obj}] | MH parse per sentence |",
      "| items[].parses.plnrag | list[{case:str,sent:int,text:str,status:str,gloss:str,atoms:list[str],error:str\\|null}] | PLN-RAG ingest per case and sentence |",
      "| items[].parses.clerk | list[{sent:int,text:str,ok:bool,gloss:str,admitted:list[str],proposed_not_admitted:list[str],glance_status:str,failures:list[str]}] or 'not_run ...' | Clerk admission per sentence |",
      "| items[].checklist[] | {gold:str, mh\\|plnrag\\|clerk:{status:hit\\|partial\\|miss\\|not_run, why:str}} | gold fact check per system |",
      "| items[].answers[] | {system:mh\\|plnrag\\|clerk, q:str, expected:str, got:str, ok:bool (=ok_strict), ok_strict:bool, ok_lenient:bool, path:proof\\|LLM\\|none, note:str} | one answer |",
      "| scores.<system> | {n_questions:int, answered:int, strict_ok:int, lenient_ok:int, strict_ok_by_proof:int, + valid/notes} | scores; scores.rule:str |",
      "| spend | {rates:str, by_system:{mh,plnrag,clerk:float}, total:float, total_upper:float, cap:float, clerk_detail:obj, clerk_basis:str, cap_history:str} | USD at published rates |",
      "| measures.<system> | calls, tokens, usd, time + source strings | per-system measurement |",
      "| canary.<name> | {ledger_row:int, verdict:str, checks:obj, calls:int, prompt:int, completion:int, usd_published:float, wall_s:float} or {note} | canary results |",
      "| full_run_estimate | {corpus:obj, mh:{calls,usd_per_call_measured,usd,arithmetic}, plnrag:obj, clerk:obj, base_159_usd, extra_45_usd, total_usd:float, note:str} | full-run cost |", "",
      "Path tag rule: " + str(R['schema'].get('path_tag_rule')), "", "Scoring rule: " + R['scores']['rule'], ""]
t = t.replace("\n## Cap history", "\n".join(L) + "\n## Cap history", 1)
t = t.replace("Ledger row 8 (plnrag_pilot_run1, 2026-11-26 23:30)", "Ledger row 8 (plnrag_pilot_run1, 2026-11-26 23:30 local, -07:00; the ledger's '-08:00' label is wrong, see row timezone_correction_review3)")
import re
t = re.sub(r"results\.json \(sha256 [0-9a-f]+\)", "results.json (sha256 %s)" % rs, t)
t = t.replace("results.v1.json and results.v2.json (earlier revisions)", "results.v1/v2/v3.json (earlier revisions)").replace("build_results_v2/v3.py, build_report_v3.py", "build_results_v2/v3/v4.py, build_report_v3/v4.py").replace("no live calls were made in rev 3", "no live calls were made in rev 3 or rev 4")
open(p + "report.md", "w").write(t)
print(hashlib.sha256(t.encode()).hexdigest()[:12], len(t.splitlines()))
