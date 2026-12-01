# timing split of warm: ctor | note-free master_ops prefix | note ops | canary ; then fork child applies note ops
import sys,os,time,json
sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b/python');sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/pettachainer-bdae8d7e');os.environ['PETTA_PATH']='/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b'
sys.path.insert(0,os.getcwd())
import petta;from pettachainer.pettachainer import PeTTaChainer
from wmtm import master_loader as ML
s=json.load(open('/srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry/precheck3/spec.json'));ops=[tuple(o) for o in s['master_ops']]
cut=next(i for i,o in enumerate(ops) if '__' in str(o[1]))
CANARY=["(: cf (Member grace pilot) (STV 1.0 0.99))","(: cg (Inheritance pilot person) (STV 1.0 0.99))"]
t=time.time();h=PeTTaChainer();t1=time.time()
pf,af=ML.apply(h,ops[:cut]);t2=time.time()
print('TIMING ctor',round(t1-t,2),'prefix',cut,round(t2-t1,2),'fails',pf,af,flush=True)
r,w=os.pipe();t3=time.time();pid=os.fork()
if pid==0:
    os.close(r);a=time.time();pf2,af2=ML.apply(h,ops[cut:]);b=time.time()
    for c in CANARY: h.add_atom(c)
    q=h.query("(: $prf (Member grace person) $tv)",steps=200,timeout_sec=0)
    os.write(w,json.dumps({'note_ops':len(ops)-cut,'apply_s':round(b-a,2),'fails':[pf2,af2],'canary':bool(q)}).encode());os._exit(0)
os.close(w);out=b''
while True:
    c=os.read(r,65536)
    if not c:break
    out+=c
os.waitpid(pid,0);print('TIMING fork_child',round(time.time()-t3,2),out.decode(),flush=True)
