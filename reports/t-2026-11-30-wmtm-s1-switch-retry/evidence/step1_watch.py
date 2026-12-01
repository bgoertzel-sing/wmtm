#!/usr/bin/env python3
# Step-1 watcher, attempt 2, for t-2026-11-30-wmtm-s1-switch-retry (triggers per cos answer 3, replacing answers 1+2).
import json,time,os,subprocess,shutil,hashlib
R="/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos"
E="/srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry"
BK=R+"/../backups/wmtm-s1-switch-20261130T2237Z/_wmtm_pin.py"
OLD="7acf09f1a2c648059f21a70c8a3ae6056572186da67d19cbb3e87aff5b50fbee"
def log(f,s): open(E+"/"+f,"a").write(s+"\n")
def now(): return time.strftime("%FT%TZ",time.gmtime())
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
    log("ROLLBACK.txt",now()+" ROLLED BACK ("+why+") pin sha now "+sha(R+"/_wmtm_pin.py")+" waited_workers_s "+str(round(time.time()-t0)))
# wait for the guarded switch (switch_watch.sh window is 25 min)
w0=time.time()
while not os.path.exists(E+"/step1_switch_time.txt"):
    if time.time()-w0>1800: log("monitor.log",now()+" no switch within 30 min, watcher exit"); raise SystemExit
    time.sleep(5)
import calendar
ts=open(E+"/step1_switch_time.txt").read().strip().split("=")[1]
T=calendar.timegm(time.strptime(ts,"%Y-%m-%dT%H:%M:%SZ"))
END=T+6*3600+1800
log("monitor.log",now()+" attempt2 watcher start, switch T=%s (%d), END=%d, triggers=answer3"%(ts,T,END))
seen=set(); L={}; trend_reported=False
while time.time()<END and not os.path.exists(E+"/ROLLBACK.txt"):
    load1=float(open("/proc/loadavg").read().split()[0])
    rows=[]
    for l in open(R+"/memory/_wmtm_shadow/pc_shadow/shadow.jsonl"):
        try: r=json.loads(l)
        except Exception: continue
        if float(r.get("start_ts") or 0)>=T: rows.append(r)
    rows.sort(key=lambda r:r.get("cycle") or 0)
    for r in rows:
        c=r.get("cycle")
        if c not in seen:
            seen.add(c); L[c]=load1
            log("rows_post_switch.jsonl",json.dumps({k:r.get(k) for k in ["cycle","start_ts","status","add_fail","pred_fail","timeouts","skipped_budget","prequery_s","warm_s","build_error","canary","neg"]}|{"_load1_at_seen":load1}))
    trig=[]
    af=[r.get("add_fail") or 0 for r in rows]
    if any(a>=3 for a in af): trig.append("T3 row add_fail>=3")
    if len(rows)>=12 and sum(a>0 for a in af)/len(rows)>0.35: trig.append("T3 share>35%")
    to=[r for r in rows if (r.get("timeouts") or 0)>0]
    if len(to)>=2: trig.append("timeouts 2nd post-switch row")
    if any(L.get(r.get("cycle"),99)<4 for r in to): trig.append("timeouts with load1<4")
    if any((r.get("pred_fail") or 0)>0 for r in rows): trig.append("pred_fail")
    if any(r.get("build_error") for r in rows): trig.append("build_error")
    prev_to=False
    for r in rows:
        c=r.get("canary") or {}; n=r.get("neg") or {}
        if (not c.get("timeout") and c.get("ok") is False) or (not n.get("timeout") and n.get("ok") is True):
            trig.append("canary WRONG answer c%s"%r.get("cycle"))
        cto=[q for q in (c,n) if q.get("timeout")]
        if any((q.get("s") or 0)>2.5 for q in cto): trig.append("canary timeout >2.5s c%s"%r.get("cycle"))
        if cto and prev_to: trig.append("canary timeout 2 consecutive rows c%s"%r.get("cycle"))
        prev_to=bool(cto)
    trig=sorted(set(trig))
    ns=[((r.get("neg") or {}).get("s"),L.get(r.get("cycle"))) for r in rows]
    slow=[s for s,l in ns if s is not None and s>1.5 and (l or 99)<4]
    if len(slow)>=3 and not trend_reported:
        log("NEG_TREND.txt",now()+" neg_s>1.5s on %d rows with load1<4: %s -> likely fd48815 regression (report, no rollback)"%(len(slow),slow)); trend_reported=True
    last=rows[-1] if rows else {}
    log("monitor.log",now()+" rows %d add_fail>0 %d max %s load1 %.2f last_c %s neg_s %s can_s %s TRIGGERS %s"%(len(rows),sum(a>0 for a in af),max(af) if af else None,load1,last.get("cycle"),(last.get("neg") or {}).get("s"),(last.get("canary") or {}).get("s"),trig or "none"))
    if trig: rollback(";".join(trig)); break
    time.sleep(60)
log("monitor.log",now()+" watcher exit")
