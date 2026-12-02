# is the forked-child apply slowdown COW/GC? compare: child after plain fork, child after parent garbage_collect, 2nd child
import json, os, sys, time
V="/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor"
P=V+"/petta-3681b9b"; sys.path.insert(0,P+"/python"); sys.path.insert(0,V+"/pettachainer-bdae8d7e"); os.environ["PETTA_PATH"]=P
import petta; from pettachainer.pettachainer import PeTTaChainer; from wmtm import master_loader as ML
from wmtm.workers import pc_kbcache as K
ops=[tuple(o) for o in json.load(open(sys.argv[1]))["master_ops"]]; cut=K.split_point(ops)
h=PeTTaChainer(); ML.apply(h, ops[:cut])
import gc
def child(tag, freeze=False):
    if freeze: gc.collect(); gc.freeze()
    pid=os.fork()
    if pid==0:
        if freeze: gc.disable()
        t=time.time(); ML.apply(h, ops[cut:]); print(tag, round(time.time()-t,2), flush=True); os._exit(0)
    os.waitpid(pid,0)
child("child1 plain")
child("child2 plain")
try:
    from janus_swi import query_once; query_once("garbage_collect, garbage_collect_atoms, garbage_collect_clauses"); print("gc done", flush=True)
except Exception as e: print("gc skip", type(e).__name__, e, flush=True)
child("child3 after gc")
child("child4 py gc.freeze", True)
t=time.time(); ML.apply(h, ops[cut:]); print("parent tail", round(time.time()-t,2), flush=True)
