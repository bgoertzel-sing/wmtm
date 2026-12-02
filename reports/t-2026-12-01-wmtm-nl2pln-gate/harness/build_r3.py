"""Review-2 tables (result 3). Published Opus 5.5 rates (Fable PILOT pricing_opus55_published.json): input 4, cache read 0.20,
cache write 5, output 20 USD per M. Ordered-path run = runs/gate_parser. Six clerk-ab runs on the same 2 notes from their
call logs. No note text is read. Writes /srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/runs/r3_tables.json."""
import json, collections, re
EV="/srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate"
D="reports/t-2026-12-01-wmtm-nl2pln-gate"; S="/home/openclaw/work/t-2026-11-18-wmtm-clerk-ab/scratch"; E="/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab"
G=["ep-note-20261028T183317Z","ep-note-20261104T193740Z"]
def usd(inp,cr,cw,out): return round((inp-cr-cw)*4e-6+cr*0.2e-6+cw*5e-6+out*20e-6,6)
o={}
# ordered run
P=[json.loads(l) for l in open(EV+"/runs/gate_parser/parses.jsonl") if l.strip()]
U=[json.loads(l) for l in open(EV+"/runs/gate_parser/usage.jsonl") if l.strip()]
rows=[]
for p,u in zip(P,U):
    i,cr,cw,c=u["prompt_tokens"],u["cache_read_input_tokens"] or 0,u["cache_creation_input_tokens"] or 0,u["completion_tokens"]
    x=usd(i,cr,cw,c); rows.append({"note":p["doc"],"sentences":len(p["ids"]),"input":i,"cache_read":cr,"cache_write":cw,"output":c,"usd":x,"usd_per_sentence":round(x/len(p["ids"]),6)})
o["ordered_per_note"]=rows
cu=[json.loads(l) for l in open(EV+"/runs/canary_parser/usage.jsonl")]
o["ordered_canary"]=[{"input":u["prompt_tokens"],"cache_read":u["cache_read_input_tokens"],"cache_write":u["cache_creation_input_tokens"],"output":u["completion_tokens"],
   "usd":usd(u["prompt_tokens"],u["cache_read_input_tokens"] or 0,u["cache_creation_input_tokens"] or 0,u["completion_tokens"])} for u in cu]
cp=json.load(open(EV+"/runs/cacheprobe.json"))
o["cacheprobe"]={k:{"input":v["prompt_tokens"],"cache_read":v["cache_read_input_tokens"],"cache_write":v["cache_creation_input_tokens"],"output":v["completion_tokens"],
   "usd":usd(v["prompt_tokens"],v["cache_read_input_tokens"] or 0,v["cache_creation_input_tokens"] or 0,v["completion_tokens"])} for k,v in cp.items()}
r2=json.load(open(EV+"/runs/r2_tables.json"))
o["spend"]={"result1_single":1.042644,"result1_canary":0.071556,"result2_batch":r2["batch_total_usd"],
   "result3_canary":sum(x["usd"] for x in o["ordered_canary"]),"result3_cacheprobe":round(sum(x["usd"] for x in o["cacheprobe"].values()),6),
   "result3_ordered":round(sum(r["usd"] for r in rows),6)}
o["spend"]["total"]=round(sum(o["spend"].values()),6)
# atoms: emitted vs loaded, by predicate
em=collections.Counter(); n_em=0
for l in open(EV+"/runs/gate_parser/parses.checked.jsonl"):
    d=json.loads(l); n_em+=len(d["statements"]); em.update(d["in_vocab"]+d["off_vocab"])
g=json.load(open(EV+"/runs/gate_parser/goals.json"))
hd=lambda a:(re.match(r"\(: \S+ \((\S+)",a) or [None,"?"])[1]
ld=collections.Counter(hd(a) for a in g["note_atoms"])
vocab=set(l.split()[0] for l in open(D+"/harness/vocab_context.txt").read().splitlines()[1:] if l.strip())
o["atoms"]={"emitted":n_em,"dropped_rules":len(g["dropped_rules"]),"loaded":len(g["note_atoms"]),"renamed_by_adapter":g["stats"]["renamed"],
  "loaded_by_predicate":ld.most_common(),"loaded_in_61":sorted(k for k in ld if k in vocab),"share_of_61_loaded":f"{len([k for k in ld if k in vocab])}/61",
  "emitted_head_uses_by_predicate":em.most_common()}
o["hook_inputs"]=json.load(open(EV+"/runs/gate_parser/hook_inputs.json"))
# conclusions
PRIV=json.load(open(EV+"/private/evidence_strings_r3.json"))  # note-derived evidence wording, not in the repo
V=json.load(open(EV+"/private/token_names_r3.json"))  # note-derived names: kept in evidence, not in the repo
nd=json.load(open(EV+"/runs/gate_parser/goals_note_dependent.json"))["note_dependent"]; e=json.load(open(EV+"/runs/gate_parser/engine_confirm.json"))["q"]
cs=[]
for i,(goal,rule) in enumerate(nd.items(),1):
    if rule=="part_located":
        f=goal.split()[1]; v,kind,ev="C","inference (2 premises)",PRIV["part_located_ev_format"].format(name=V.get(f,f))  # note-derived wording kept in evidence private/ (review 4, finding 1)
    else:
        v,kind,ev="C",PRIV["other_kind"],PRIV["other_ev"]
    cs.append({"id":f"P{i:02d}","goal":goal,"rule":rule,"proved":"(by " in str(e.get(goal,"")),"verdict":v,"kind":kind,"evidence":ev})
o["conclusions"]=cs
# six clerk-ab runs on the same 2 notes
six={"A0 (t-2026-11-12 sentence_parse s1)":"/srv/hive-evidence/t-2026-11-12-wmtm-parser-master-adopt-v2/sentence_parse/calls.jsonl",
     "A1 official (a1frozen)":S+"/a1frozen/run/calls.jsonl","r1":S+"/a1varfull/r1/calls.jsonl","r2":S+"/a1varfull/r2/calls.jsonl","r3":S+"/a1varfull/r3/calls.jsonl"}
sx={}
for name,f in six.items():
    per=[]
    for l in open(f):
        r=json.loads(l)
        if r.get("doc") in G and r.get("run","s1")=="s1":
            u=r["usage"]; per.append({"id":r["id"],"input":u["prompt_tokens"],"cache_read":u["cached"],"cache_write":None,"output":u["output"],
               "usd":usd(u["prompt_tokens"],u["cached"],0,u["output"])})
    sx[name]={"source":f,"per_sentence":per,"per_note":{n:{"sentences":sum(1 for x in per if x["id"].startswith(n)),
        "input":sum(x["input"] for x in per if x["id"].startswith(n)),"cache_read":sum(x["cache_read"] for x in per if x["id"].startswith(n)),
        "output":sum(x["output"] for x in per if x["id"].startswith(n)),"usd":round(sum(x["usd"] for x in per if x["id"].startswith(n)),6)} for n in G},
        "total_usd":round(sum(x["usd"] for x in per),6)}
bt=json.load(open(E+"/bfixed/retention/per_note_tokens.json"))
sx["B fixed (Clerk, bfixed)"]={"source":E+"/bfixed/retention/per_note_tokens.json","per_sentence":None,
    "per_note":{x["id"]:{"calls":x["calls"],"input":x["prompt"],"cache_read":x["cached"],"output":x["completion"],"usd":usd(x["prompt"],x["cached"],0,x["completion"])} for x in bt if x["id"] in G}}
sx["B fixed (Clerk, bfixed)"]["total_usd"]=round(sum(v["usd"] for v in sx["B fixed (Clerk, bfixed)"]["per_note"].values()),6)
o["six_runs"]=sx
o["six_runs_scored_on_these_notes"]={"r1/r2/r3 non-restatement goals":{k:r2["manhin"][k].get("non_restatement_goals") for k in ["r1","r2","r3"]},
    "verdicts":r2.get("manhin_verdicts")}
json.dump(o,open(EV+"/runs/r3_tables.json","w"),indent=1,default=str)
print(json.dumps({k:o[k] for k in ["ordered_per_note","spend"]},indent=0))
print({k:v for k,v in o["atoms"].items() if k!="emitted_head_uses_by_predicate"})
for c in cs: print(c["id"],c["goal"],c["rule"],c["proved"],c["verdict"],c["kind"])
for k,v in sx.items(): print(k,v["total_usd"],{n[-7:]:(x["input"],x["cache_read"],x["output"],x["usd"]) for n,x in v["per_note"].items()})
print(o["six_runs_scored_on_these_notes"])
