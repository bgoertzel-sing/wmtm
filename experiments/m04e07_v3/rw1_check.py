import json,sys
ref=None
for f in sys.argv[1:]:
    d=json.load(open(f)); rows=d["rows"]; pr=d["probes"]
    ks=[r["k"] for r in rows]; keys=set(pr)
    bad=[p for p,v in pr.items() if not isinstance(v,dict) or "ltm_new" not in v]
    ok=len(rows)==135 and ks==list(range(ks[0],ks[0]+135)) and len(pr)==60 and not bad and (ref is None or keys==ref)
    ref=ref or keys
    print(f.split("/")[-1],d["seed_arm"],len(rows),len(pr),"contig",ks==list(range(ks[0],ks[0]+135)),"bad",len(bad),"OK" if ok else "REFUSE")
