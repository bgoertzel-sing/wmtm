#!/usr/bin/env python3
# Step-1 watcher for t-2026-11-30-wmtm-s1-switch-retry (triggers per cos answer 1).
import json,time,os,subprocess,shutil,hashlib
R="/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos"
E="/srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry"
BK=R+"/../backups/wmtm-s1-switch-20261130T2237Z/_wmtm_pin.py"
OLD="7acf09f1a2c648059f21a70c8a3ae6056572186da67d19cbb3e87aff5b50fbee"
T=1796084225  # 2026-12-01T00:17:05Z
END=T+6*3600+1800
seen=set(); L={}
def log(f,s):
    open(E+"/"+f,"a").write(s+"\n")
def sha(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
def workers():
    o=subprocess.run(["pgrep","-af",r"wmtm\.workers\."],capture_output=True,text=True).stdout
    return [l for l in o.splitlines() if "pgrep" not in l]
def rollback(why):
    if os.path.exists(E+"/ROLLBACK.txt"): return
    t0=time.time()
    while workers() and time.time()-t0<300: time.sleep(2)
    if sha(BK)!=OLD: log("ROLLBACK.txt","BACKUP SHA MISMATCH, rollback NOT done: "+why); return
    shutil.copy2(BK,R+"/_wmtm_pin.py.rb"); os.replace(R+"/_wmtm_pin.py.rb",R+"/_wmtm_pin.py")
    log("ROLLBACK.txt",time.strftime("%FT%TZ",time.gmtime())+" ROLLED BACK ("+why+") pin sha now "+sha(R+"/_wmtm_pin.py")+" waited_workers_s "+str(round(time.time()-t0)))
while time.time()<END and not os.path.exists(E+"/ROLLBACK.txt"):
    load1=float(open("/proc/loadavg").read().split()[0])
    rows=[]
    for l in open(R+"/memory/_wmtm_shadow/pc_shadow/shadow.jsonl"):
        try: r=json.loads(l)
        except Exception: continue
        if float(r.get("start_ts") or 0)>=T: rows.append(r)
    for r in rows:
        if r.get("cycle") not in seen:
            seen.add(r.get("cycle"))
            L[r.get("cycle")]=load1
            log("rows_post_switch.jsonl",json.dumps({k:r.get(k) for k in ["cycle","start_ts","status","add_fail","pred_fail","timeouts","skipped_budget","prequery_s","warm_s","build_error","canary","neg","cycle"]}|{"_load1_at_seen":L.get(r.get("cycle"))}))
    trig=[]
    af=[r.get("add_fail") or 0 for r in rows]
    if any(a>=3 for a in af): trig.append("T3 row add_fail>=3")
    if len(rows)>=12 and sum(a>0 for a in af)/len(rows)>0.63: trig.append("T3 share>63%")
    to=[r for r in rows if (r.get("timeouts") or 0)>0]
    if len(to)>=2: trig.append("timeouts 2nd post-switch row")
    if any(L.get(r.get("cycle"),99)<4 for r in to): trig.append("timeouts with load1<4")
    if any((r.get("pred_fail") or 0)>0 for r in rows): trig.append("pred_fail")
    if any(r.get("build_error") for r in rows): trig.append("build_error")
    if any(r.get("status")=="canary_fail" or not (r.get("canary") or {}).get("ok",True) for r in rows): trig.append("canary")
    log("monitor.log",time.strftime("%FT%TZ",time.gmtime())+" rows %d add_fail>0 %d max %s load1 %.2f TRIGGERS %s"%(len(rows),sum(a>0 for a in af),max(af) if af else None,load1,trig or "none"))
    if trig: rollback(";".join(trig)); break
    time.sleep(60)
log("monitor.log",time.strftime("%FT%TZ",time.gmtime())+" watcher exit")
