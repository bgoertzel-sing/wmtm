#!/usr/bin/env python3
# Fresh d506783 baseline after write-back off + dedupe (cos answer 2): rows with start_ts >= 01:14:56Z swap.
import json,time,os
R="/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos"
S="/srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry"
T=1796087696; END=time.time()+4*3600
while time.time()<END:
    rows=[]
    for l in open(R+"/memory/_wmtm_shadow/pc_shadow/shadow.jsonl"):
        try: r=json.loads(l)
        except Exception: continue
        if float(r.get("start_ts") or 0)>=T: rows.append(r)
    n=len(rows); af=[r.get("add_fail") or 0 for r in rows]
    share=sum(a>0 for a in af)/n if n else 0
    trig=max(share+0.10,0.35) if share>=0.25 else 0.35
    out=["baseline2 %s n=%d add_fail>0_share=%.3f max_add_fail=%s timeouts_rows=%d canary_fail_rows=%d T3_trigger=%.3f"%(time.strftime("%FT%TZ",time.gmtime()),n,share,max(af) if af else None,sum((r.get("timeouts") or 0)>0 for r in rows),sum(r.get("status")=="canary_fail" for r in rows),trig)]
    for r in rows: out.append("%s %s add_fail=%s timeouts=%s prequery_s=%s canary_s=%s neg_s=%s neg_timeout=%s"%(r.get("cycle"),r.get("status"),r.get("add_fail"),r.get("timeouts"),r.get("prequery_s"),(r.get("canary") or {}).get("s"),(r.get("neg") or {}).get("s"),(r.get("neg") or {}).get("timeout")))
    open(S+"/baseline_postdedupe.txt","w").write("\n".join(out)+"\n")
    if n>=12 and not os.path.exists(S+"/BASELINE2_READY.txt"):
        open(S+"/BASELINE2_READY.txt","w").write(out[0]+"\n")
    time.sleep(300)
