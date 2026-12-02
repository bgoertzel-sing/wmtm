# probe: can a constructed PeTTaChainer be fork()ed and used in the child (fork-server feasibility)?
import sys,os,time,json;t=time.time()
sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b/python');sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/pettachainer-bdae8d7e');os.environ['PETTA_PATH']='/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b'
import petta;from pettachainer.pettachainer import PeTTaChainer
import threading
h=PeTTaChainer();t1=time.time();print('TIMING ctor',round(t1-t,2),'threads',threading.active_count(),flush=True)
CANARY=["(: cf (Member grace pilot) (STV 1.0 0.99))","(: cg (Inheritance pilot person) (STV 1.0 0.99))"]
for i in range(3):
    r,w=os.pipe(); t2=time.time(); pid=os.fork()
    if pid==0:
        os.close(r)
        try:
            for s in CANARY: h.add_atom(s)
            a=h.query("(: $prf (Member grace person) $tv)",steps=200,timeout_sec=0)
            b=h.query("(: $prf (Member grace robot) $tv)",steps=200,timeout_sec=0)
            os.write(w,json.dumps({"pos":[str(x) for x in (a if not isinstance(a,str) else [a])][:2],"neg_n":len(b or [])}).encode())
        except Exception as e: os.write(w,("EXC "+repr(e)).encode())
        os._exit(0)
    os.close(w); out=b''
    while True:
        c=os.read(r,65536)
        if not c: break
        out+=c
    os.waitpid(pid,0); print('TIMING fork',i,round(time.time()-t2,2),out.decode()[:300],flush=True)
# parent still clean? (child atoms must not leak)
a=h.query("(: $prf (Member grace person) $tv)",steps=200,timeout_sec=0)
print('PARENT_LEAK', a, flush=True)
