"""Rev 4 (review 3 fixes). Reads results.v3.json, writes results.json v4. No model calls.
F3 canary block; F4 per-system calls/tokens/cost/time ('measures'); F5 Clerk token source; F6 MH full-run arithmetic."""
import json, os, hashlib
p = "/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot/"
R = json.load(open(p + "results.v3.json"))
led = [json.loads(l) for l in open(p + "spend_ledger.jsonl")]
def uj(f):
    r = [json.loads(l) for l in open(p + f)]
    return dict(calls=len(r), prompt=sum(x.get('prompt_tokens') or 0 for x in r), completion=sum(x.get('completion_tokens') or 0 for x in r), wall_s=round(r[-1]['t'] - r[0]['t'], 1))
def pub(prompt, completion): return round(prompt * 4e-6 + completion * 20e-6, 4)
mt = lambda f: os.path.getmtime(p + f)
mh_rows = {x['call']: x for x in led if x['system'] == 'mh'}
u1, u3 = mh_rows['mh_canary_acquisition']['usage'], mh_rows['mh_pilot_parse_26']['usage']
mh_time = {"block1_s": round(mt("mh/block1.stdout") - mt("mh/block1.jsonl"), 1), "rest_s": round(mt("mh/rest.stdout") - mt("mh/rest.jsonl"), 1),
           "results_s": round(mt("mh/results.stdout") - mt("mh/results.stderr"), 1)}
mh_time["parse_total_s"] = round(mh_time["block1_s"] + mh_time["rest_s"], 1)
bm = json.load(open(p + "plnrag/run_v3/parser_benchmark_wmtm_pilot5_v1_isolated_d7ab82f3.json"))
cases = bm['parsers']['canonical_senf_pln']
ct = R['spend']['clerk_detail']
def ctime(f):
    r = [json.loads(l) for l in open(p + f + "/state/aradia-lib/artifacts/tokens.jsonl")]; return round(r[-1]['t'] - r[0]['t'], 1)
R['measures'] = {
 "note": "calls, tokens, cost (published Opus 5.5 rates) and time per system and run. Time sources differ and are named per row.",
 "mh": {"canary_acquisition": {"calls": 1, "input": u1['input'], "output": u1['output'], "cache_write": u1['cache_write']},
        "pilot_parse": {"calls": 26, "input": u3['input'], "output": u3['output'], "cache_read": u3['cached'], "cache_write": u3['cache_write']},
        "usd": R['spend']['by_system']['mh'],
        "time": dict(mh_time, source="APPROXIMATE: MH logs no timing. Wall time = mtime of the stdout file minus mtime of the input .jsonl it read (file timestamps only, about +-1 s).")},
 "plnrag": {"runs": {k: dict(uj(f"plnrag/{k}/usage.jsonl"), usd=pub(**{kk: uj(f"plnrag/{k}/usage.jsonl")[kk] for kk in ('prompt', 'completion')})) for k in ('canary', 'run', 'canary_v2', 'run_v3')},
            "other_rows": "ledger row 5 preflight (1 call, ~10 tokens) and row 6 canary_run2_spawn_reimport (9 calls) have no usage.jsonl in a run folder; they are in the ledger",
            "usd": R['spend']['by_system']['plnrag'],
            "time_per_case_run_v3": {c['case']['case_id']: c['timing']['total_seconds'] for c in cases},
            "time_avg_case_s": bm['summary']['canonical_senf_pln']['avg_latency_seconds'], "time_median_case_s": bm['summary']['canonical_senf_pln']['median_latency_seconds'],
            "time_source": "benchmark json timing per case (parse/ingest/query); run wall_s = last minus first usage.jsonl t stamp"},
 "clerk": {"runs": {k: {"calls": v['calls'], "prompt": v.get('prompt'), "completion": v.get('completion'), "usd": v['usd'], "usd_upper": v['usd_upper_all_prompt_cache_write']} for k, v in ct.items()},
           "wall_s": {"smoke": ctime("smoke/clerk_smoke_home"), "run2": ctime("clerk_pilot/run2/home"), "run3": ctime("clerk_pilot/run3/home")},
           "usd": R['spend']['by_system']['clerk'],
           "time_source": "first to last t stamp in tokens.jsonl (provider calls only); Clerk event clock in clerk_pilot_result.json agrees",
           "token_source": "Clerk loads its provider library from PARSER_CLERK_HYPERNOIA_SRC (demo.py provider_environment), here the shim /home/openclaw/work/t-2026-11-18-wmtm-clerk-ab/shim/hypernoia-src/lib_llm_ext.py (sha256 69de161f2630efee6f7b923f1d5a81da5d988dab098f5bd7b7875b844007ea8e). Its _tokens_add writes one row per provider response to <state>/aradia-lib/artifacts/tokens.jsonl with prompt = response.usage.prompt_tokens and completion = response.usage.completion_tokens, i.e. provider-reported counts. cached = usage.prompt_tokens_details.cached_tokens (absent on this endpoint, so null). cost is 0.0 because the shim's _PRICE_IN/_PRICE_OUT are 0 and the endpoint returns no usage.cost. Clerk's own code (e2e6aba) does not write the file."}}
c2 = next(x for x in led if x['call'] == 'plnrag_canary_v2')
cv = uj("plnrag/canary_v2/usage.jsonl")
R['canary'] = {"plnrag_canary_v2": {"ledger_row": 13, "verdict": "VALID", "checks": json.loads(c2['result'].split("canary VALID: ", 1)[1]), "calls": cv['calls'], "prompt": cv['prompt'], "completion": cv['completion'], "usd_published": pub(cv['prompt'], cv['completion']), "wall_s": cv['wall_s'], "evidence": "plnrag/canary_v2/"},
               "mh_canary_acquisition": {"ledger_row": 1, "note": "first MH call (cache_write %d tokens), logged in the ledger; no separate MH canary verdict was recorded" % u1['cache_write']},
               "clerk_smoke": {"ledger_rows": [2, 4], "note": "Clerk smoke run before the pilot, booked in ledger rows 2 and 4; evidence in smoke/"}}
f = R['full_run_estimate']['mh']
cw = round(f['usd'] - f['calls'] * f['usd_per_call_measured'], 3)
f['arithmetic'] = "%d calls x %.4f = %.2f, plus one cache-write call %.3f = %.2f" % (f['calls'], f['usd_per_call_measured'], f['calls'] * f['usd_per_call_measured'], cw, f['usd'])
R['ledger_timezone_note'] = "spend_ledger 'at' fields carry '-08:00' but were written in local time -07:00 (Clerk events and usage epochs agree); see ledger row timezone_correction_review3. Ordering of rows is unchanged."
R['schema']['measures'] = "per system: calls, tokens, usd, time (+ source of each)"; R['schema']['canary'] = "per system canary: ledger row, verdict, checks, calls, tokens, usd, wall_s"
R['status'] = "pilot result v4 (review 3 fixes); partial: budget exhausted"
json.dump(R, open(p + "results.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: R['measures'][k].get('time', R['measures'][k].get('wall_s')) for k in ('mh', 'clerk')}), json.dumps(R['canary']['plnrag_canary_v2'])[:300], f['arithmetic'])
print({k: v for k, v in R['measures']['plnrag']['runs'].items()})
