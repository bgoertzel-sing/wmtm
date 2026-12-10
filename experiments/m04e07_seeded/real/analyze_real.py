
"""rework 5: per real pair x arm tables from real_{arm}_{1,2}.json. Same metrics as analyze_seeded.py."""
import json,sys,glob
E="/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/obs"
P=json.load(open(E+"/../seeds/pair_values_real.json"))
out={"per_pair":{},"per_arm":{},"actions":{}}
for arm in ("off","m04","e07","both"):
    runs=[]
    for r in (1,2):
        f="%s/real_%s_%d.json"%(E,arm,r)
        try: d=json.load(open(f))
        except Exception as e: print("MISSING",f,e); continue
        pr=d["probes"]
        if set(pr)!=set(P): print("REFUSE: probe set mismatch",f,sorted(set(P)-set(pr))); sys.exit(3)
        rows=d.get("rows",[])
        runs.append(pr)
        out["actions"]["%s_%d"%(arm,r)]={"m04_contradiction_n":rows[-1].get("contradiction_n") if rows else None,
            "e07_corrections":rows[-1].get("corrections") if rows else None,
            "e07_log":rows[-1].get("correction_log") if rows else None,
            "m04_log_n":len(rows[-1].get("contradiction_log") or []) if rows else None,"turns":len(rows)}
    agg={m:[] for m in ("current_right","query_right","query_old_shown","old_proved")}
    for pr in runs:
        c={m:0 for m in agg}
        for pid,p in pr.items():
            v={"current_right":bool(p["ltm_new"]) and not p["ltm_old"],"query_right":bool(p["block_new"]) and not p["block_old"],
               "query_old_shown":bool(p["block_old"]),"old_proved":p["derived_from_old_val"]>0,
               "store_old":bool(p["ltm_old"]),"store_new":bool(p["ltm_new"]),"block_new":bool(p["block_new"])}
            out["per_pair"].setdefault(pid,{}).setdefault(arm,[]).append(v)
            for m in c: c[m]+=v[m]
        for m in c: agg[m].append(c[m])
    out["per_arm"][arm]=agg
json.dump(out,open(E+"/real_summary.json","w"),indent=1)
print(json.dumps(out["per_arm"]))
for pid in sorted(out["per_pair"]):
    print(pid, {a:[(int(x["store_new"]),int(x["store_old"]),int(x["block_new"]),int(x["query_old_shown"]),int(x["old_proved"])) for x in v] for a,v in out["per_pair"][pid].items()})
print(json.dumps(out["actions"])[:1500])
