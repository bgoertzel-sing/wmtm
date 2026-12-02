"""Review-1 tables: per-sentence/per-note tokens+cost at published Opus 5.5 rates (USD 4/20 per M), predicate
counts and 61-head share, conclusion IDs with C/W/U, Man Hin comparison on the same 2 notes. No note text is read
into any output. Writes /srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/runs/r2_tables.json."""
import json, collections, re, csv
EV="/srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate"
D="reports/t-2026-12-01-wmtm-nl2pln-gate"; MH="/home/openclaw/work/t-2026-11-18-wmtm-clerk-ab/scratch"
pub=lambda p,c: p*4e-6+c*20e-6
G=["ep-note-20261028T183317Z","ep-note-20261104T193740Z"]
out={}
# single-sentence run: usage rows are in call order = parses order
P=[json.loads(l) for l in open(EV+"/runs/gate/parses.jsonl") if l.strip()]
U=[json.loads(l) for l in open(EV+"/runs/gate/usage.jsonl") if l.strip()]
assert len(P)==len(U)==12, (len(P),len(U))
ps=[{"id":p["id"],"prompt":u["prompt_tokens"],"output":u["completion_tokens"],"cache_read":None,"cache_write":None,
     "usd":round(pub(u["prompt_tokens"],u["completion_tokens"]),6)} for p,u in zip(P,U)]
out["single_per_sentence"]=ps
out["single_per_note"]={g:round(sum(r["usd"] for r in ps if r["id"].startswith(g)),6) for g in G}
out["single_total"]={"prompt":sum(r["prompt"] for r in ps),"output":sum(r["output"] for r in ps),"usd":round(sum(r["usd"] for r in ps),6)}
CU=[json.loads(l) for l in open(EV+"/runs/canary/usage.jsonl") if l.strip() and "prompt_tokens" in l]
out["canary"]=[{"prompt":u["prompt_tokens"],"output":u["completion_tokens"],"usd":round(pub(u["prompt_tokens"] or 0,u["completion_tokens"] or 0),6)} for u in CU]
# batch run
BP=[json.loads(l) for l in open(EV+"/runs/gate_batch/parses.jsonl") if l.strip()]
BU=[json.loads(l) for l in open(EV+"/runs/gate_batch/usage.jsonl") if l.strip()]
out["batch_per_note"]=[{"doc":p["doc"],"sentences":len(p["ids"]),"prompt":u["prompt_tokens"],"output":u["completion_tokens"],
   "cache_read":(u["usage_raw"].get("prompt_tokens_details") or {}).get("cached_tokens"),"cache_write":None,
   "usd":round(pub(u["prompt_tokens"],u["completion_tokens"]),6),"usd_per_sentence":round(pub(u["prompt_tokens"],u["completion_tokens"])/len(p["ids"]),6)} for p,u in zip(BP,BU)]
out["batch_total_usd"]=round(sum(r["usd"] for r in out["batch_per_note"]),6)
out["grand_total_usd"]=round(out["single_total"]["usd"]+out["batch_total_usd"]+sum(c["usd"] for c in out["canary"]),6)
# predicate counts
STRUCT={"STV","CTV","Implication","And","Or","Not","BiImplication",":"}
for run,f in [("single","gate"),("batch","gate_batch")]:
    C=collections.Counter(); iv=set(); n=0
    for l in open(f"{EV}/runs/{f}/parses.checked.jsonl"):
        d=json.loads(l); n+=len(d.get("statements",[]))
        C.update(d["in_vocab"]+d["off_vocab"]); iv|=set(d["in_vocab"])
    out[f"{run}_heads"]={"atoms":n,"distinct_content_heads":len(C),"rule_predicates_used":sorted(iv),
        "share_of_61":f"{len(iv)}/61 = {100*len(iv)/61:.1f}%","counts":C.most_common()}
# conclusions with IDs and verdicts (judged by me against the private note text; evidence = sentence id only)
V={k:tuple(v) for k,v in json.load(open(EV+"/private/verdicts_r2.json")).items()}  # note-derived goal atoms: kept in evidence, not in the repo
for run,f,pre in [("single","gate","S"),("batch","gate_batch","B")]:
    nd=json.load(open(f"{EV}/runs/{f}/goals_note_dependent.json"))["note_dependent"]
    e=json.load(open(f"{EV}/runs/{f}/engine_confirm.json"))["q"]
    rows=[]
    for i,(g,r) in enumerate(nd.items(),1):
        v,ev=V[g]; rows.append({"id":f"{pre}{i:02d}","goal":g,"rule":r,"proved":"(by " in e.get(g,""),"verdict":v,"evidence":ev})
    out[f"{run}_conclusions"]=rows
    out[f"{run}_cwu"]=dict(collections.Counter(r["verdict"] for r in rows))
# Man Hin runs on the same 2 notes: tokens per sentence/per note, non-restatement goals (same R set as narrow_score.py)
R={"same_coref","coref_bearer","so_sym","coref_sym","between_sym"}
docs=[]
for l in open(MH+"/a1frozen/sel.jsonl"):
    d=json.loads(l); k=d.get("doc") or d["id"].split(".")[0]
    if k not in docs: docs.append(k)
mh={}
for name,path,gf in [("A1 official (a1frozen)","a1frozen/run",None),("r1","a1varfull/r1","a1varload/goals-r1.jsonl"),
                     ("r2","a1varfull/r2","a1varload/goals-r2.jsonl"),("r3","a1varfull/r3","a1varload/goals-r3.jsonl")]:
    rows=[json.loads(l) for l in open(f"{MH}/{path}/calls.jsonl") if any(g in l for g in G)]
    per=[{"id":r["id"],"prompt":r["usage"]["prompt_tokens"],"cached":r["usage"]["cached"],"output":r["usage"]["output"],
          "usd":round(pub(r["usage"]["prompt_tokens"],r["usage"]["output"]),6)} for r in rows]
    ent={"per_sentence":per,"per_note_usd":{g:round(sum(x["usd"] for x in per if x["id"].startswith(g)),6) for g in G},
         "total_usd":round(sum(x["usd"] for x in per),6)}
    if gf:
        gs=[json.loads(l) for l in open(f"{MH}/{gf}")]
        ent["non_restatement_goals"]=sorted({(docs[x["doc"]][-7:],x["rule"],x["goal"]) for x in gs if docs[x["doc"]] in G and x["rule"] not in R})
    mh[name]=ent
out["manhin"]=mh
for t in [MH+"/a1varload/score/verdicts_new_varruns.tsv","/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab/armload/verdicts_unmatched.tsv"]:
    try: out.setdefault("manhin_verdicts",[]).extend([{k:r[k] for k in ("run","note","rule","goal","verdict")} if "run" in r else {k:r[k] for k in ("note","rule","goal","verdict")} for r in csv.DictReader(open(t),delimiter="\t") if r["note"] in ("183317Z","193740Z")])
    except Exception as ex: out.setdefault("manhin_verdicts_err",[]).append(repr(ex)[:100])
json.dump(out,open(EV+"/runs/r2_tables.json","w"),indent=1)
print(json.dumps({k:out[k] for k in ["single_per_note","single_total","canary","batch_per_note","batch_total_usd","grand_total_usd","single_cwu","batch_cwu"]},indent=0))
for r in ["single","batch"]: h=out[r+"_heads"]; print(r,h["atoms"],h["distinct_content_heads"],h["share_of_61"],h["counts"][:12])
for k,v in mh.items(): print(k,v["total_usd"],v["per_note_usd"],v.get("non_restatement_goals"))
print(out.get("manhin_verdicts"),out.get("manhin_verdicts_err"))
