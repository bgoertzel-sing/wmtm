"""Rev 3 (review 2 fixes). Reads results.v2.json, writes results.json v3. No model calls.
F1 one scoring rule (strict primary, lenient secondary, same for all systems); MH T5-05-q1 path=proof.
F2 full-run headline includes the 45 extra multi-step questions. F3 Clerk priced from Clerk's own tokens.jsonl.
F4 cap statement from ledger rows 10/11. F6 structured schema."""
import json, hashlib
S = "/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/"; p = S + "pilot/"
R = json.load(open(p + "results.v2.json"))
UNK = ("no proof", "i don't know")
def lenient(a):
    if a['ok']: return True
    return a['expected'].strip().lower() == 'unknown' and any(str(a['got']).lower().startswith(u) for u in UNK)
mh_raw = json.load(open(p + "mh/results.json"))
for it in R['items']:
    for a in it['answers']:
        a['ok_strict'] = (str(a['got']).strip().lower() == a['expected'].strip().lower())
        if a['system'] == 'mh' and a['q'] == 'T5-05-q1':
            a['path'] = 'proof'; a['note'] += " Path is proof: the reader proved the (uncorrected) date from s1; the value is wrong."
        a['ok_lenient'] = a['ok_strict'] or lenient({**a, 'ok': a['ok_strict']})
        a['ok'] = a['ok_strict']
sc = {}
for s in ('mh', 'plnrag', 'clerk'):
    A = [a for it in R['items'] for a in it['answers'] if a['system'] == s]
    sc[s] = {"n_questions": 8, "answered": len(A), "strict_ok": sum(a['ok_strict'] for a in A), "lenient_ok": sum(a['ok_lenient'] for a in A),
             "strict_ok_by_proof": sum(a['ok_strict'] and a['path'] == 'proof' for a in A)}
sc['plnrag'].update(valid=False, sentences_lost=7, cases_with_loss=5); sc['clerk'].update(items_loaded=2, sentences_admitted=4, valid="partial")
sc['rule'] = "strict: answer string equals expected (case-insensitive). lenient: strict, or expected 'unknown' and the system said it has no proof / doesn't know. Same rule for every system."
R['scores'] = sc
# ---- Clerk real tokens
def tok(f):
    rows = [json.loads(l) for l in open(p + f + "/state/aradia-lib/artifacts/tokens.jsonl")]
    pi = sum(x['prompt'] for x in rows); co = sum(x['completion'] for x in rows)
    per = [x['prompt'] * 4e-6 + x['completion'] * 20e-6 for x in rows]
    return dict(calls=len(rows), prompt=pi, completion=co, usd=round(sum(per), 4), usd_upper_all_prompt_cache_write=round(pi * 5e-6 + co * 20e-6, 4), max_call_usd=round(max(per), 4))
ct = {"smoke": tok("smoke/clerk_smoke_home"), "run2": tok("clerk_pilot/run2/home"), "run3": tok("clerk_pilot/run3/home")}
maxcall = max(v['max_call_usd'] for v in ct.values())
ct["attempt1"] = dict(calls=1, usd=0.15, usd_upper_all_prompt_cache_write=maxcall, note="no tokens file (turn failed in the response hook); booked at 0.15, upper bound = largest measured Clerk call")
clerk_usd = round(sum(v['usd'] for v in ct.values()), 3); clerk_up = round(sum(v['usd_upper_all_prompt_cache_write'] for v in ct.values()), 3)
led = [json.loads(l) for l in open(p + "spend_ledger.jsonl")]
mh, pl = R['spend']['by_system']['mh'], R['spend']['by_system']['plnrag']
tot = round(mh + pl + clerk_usd, 3); tot_up = round(mh + pl + clerk_up, 3)
R['spend'] = {"rates": "published Opus 5.5: input 4, output 20, cache read 0.20, cache write 5 (5m) USD/MTok",
 "by_system": {"mh": mh, "plnrag": pl, "clerk": clerk_usd}, "total": tot, "total_upper": tot_up, "cap": 22,
 "clerk_detail": ct, "clerk_basis": "Clerk's own state/aradia-lib/artifacts/tokens.jsonl (prompt/completion per call, cached=null: no cache split logged). Priced at base input rate; upper bound prices every prompt token at the cache-write rate. The USD 0.15 'ceiling' is Clerk's book value for non-OpenAI models, NOT a per-call bound: the largest measured call is USD %.4f." % maxcall,
 "clerk_booked_before": 6.9,
 "cap_history": "Ledger row 8 (plnrag_pilot_run1, 2026-11-26 23:30) took my running total from 6.783 to 13.272 at the litellm proxy rates. Row 10 (23:35) called that a USD 10 cap breach; row 11 (23:38) retracted it: cos answer 1 (andy: Raise) had already set the cap to USD 18 before that spend, so no cap was passed. At published rates the same pre-row-12 spend is USD 9.857, under 10 in any case. Rev 2 said the 13.272 came 'before andy's first raise'; that was wrong and contradicted row 11. What did go wrong: I mis-tracked the cap twice (rows 10/11 flip, and again on Nov 27) and priced at the wrong rates."}
# ---- full run (F2)
f = R['full_run_estimate']; C = [json.loads(l) for l in open(S + "corpus/corpus_v1_2.jsonl")]
cr = json.load(open(p + "clerk_pilot/run3/clerk_pilot_result.json"))
cost = {}
for e in cr['events']:
    d = e['data']; a = d.get('arrival_id'); c = d.get('cost_total')
    if c and a: cost[a] = max(cost.get(a, 0), c['microdollars'])
seq = [(a['as'], cost[a['arrival_id']]) for it in cr['items'] for a in it['sentences'] + it['questions'] if a['arrival_id'] in cost]
prev = 0; sc_, qc_ = [], []
for k, c in seq:
    n = round((c - prev) / 150000); prev = c
    if n > 0: (sc_ if k == 'testimony' else qc_).append(n)
per_call = ct['run3']['usd'] / ct['run3']['calls']
cl_s = sum(sc_) / len(sc_) * per_call; cl_q = sum(qc_) / len(qc_) * per_call
NS, NQ = f['corpus']['sentences'], f['corpus']['questions']
f['clerk'] = {"calls_per_sentence": round(sum(sc_) / len(sc_), 2), "calls_per_question": round(sum(qc_) / len(qc_), 2), "usd_per_call_measured": round(per_call, 4),
              "usd": round(NS * cl_s + NQ * cl_q, 2), "basis": "run3 calls per unit (from cost_total deltas / 0.15) x mean measured run3 call cost from tokens.jsonl"}
base = round(f['mh']['usd'] + f['plnrag']['usd'] + f['clerk']['usd'], 2)
extra = round(45 * (f['mh']['usd_per_call_measured'] * 3 + f['plnrag']['usd_per_case_measured'] + cl_q + 2 * cl_s), 2)
f['base_159_usd'] = base; f['extra_45_usd'] = extra; f['total_usd'] = round(base + extra, 2)
f['note'] = ("Headline = the 159 corpus v1_2 questions plus the 45 extra two-or-more-step questions the corpus review recommended (order step 3). "
             "The corpus holds only 15 two-step questions, so the 45 are new items; costed at about 2 sentences each (MH 3 calls, 1 PLN-RAG case, Clerk 2 sentences + 1 question).")
R['schema'] = {"items[]": {"id": "str", "tier": "str", "traps": "list[str]", "sentences": "list[str]", "gold_facts": "list[str]",
   "parses": {"mh": "list[{sent:int,text:str,gloss:str,parse:obj}]", "plnrag": "list[{case:str,sent:int,text:str,status:str,gloss:str,atoms:list[str],error:str|null}]", "clerk": "list[{sent:int,text:str,ok:bool,gloss:str,admitted:list[str],proposed_not_admitted:list[str],glance_status:str,failures:list[str]}] | 'not_run ...'"},
   "checklist[]": {"gold": "str", "mh|plnrag|clerk": {"status": "hit|partial|miss|not_run", "why": "str"}},
   "answers[]": {"system": "mh|plnrag|clerk", "q": "str", "expected": "str", "got": "str", "ok": "bool (= ok_strict)", "ok_strict": "bool", "ok_lenient": "bool", "path": "proof|LLM|none", "note": "str"}},
 "scores.<system>": {"n_questions": "int", "answered": "int", "strict_ok": "int", "lenient_ok": "int", "strict_ok_by_proof": "int"},
 "path_tag_rule": R['schema']['path_tag_rule'], "scoring_rule": sc['rule']}
R['status'] = "pilot result v3 (review 2 fixes); partial: budget exhausted"
json.dump(R, open(p + "results.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({"scores": sc, "spend": {k: R['spend'][k] for k in ('by_system', 'total', 'total_upper')}, "full": {k: f[k] for k in ('base_159_usd', 'extra_45_usd', 'total_usd')}, "clerk_full": f['clerk']}, indent=1))
print("sha", hashlib.sha256(open(p + "results.json", "rb").read()).hexdigest()[:12])
