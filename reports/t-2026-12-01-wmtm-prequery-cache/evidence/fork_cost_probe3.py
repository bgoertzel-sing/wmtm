# sibling hypothesis check: swipl gc_thread does not survive fork -> child slow. set gc_thread false before fork.
import json, os, sys, time
V="/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor"
P=V+"/petta-3681b9b"; sys.path.insert(0,P+"/python"); sys.path.insert(0,V+"/pettachainer-bdae8d7e"); os.environ["PETTA_PATH"]=P
import petta; from pettachainer.pettachainer import PeTTaChainer; from wmtm import master_loader as ML
from wmtm.workers import pc_kbcache as K
from janus_swi import query_once
ops=[tuple(o) for o in json.load(open(sys.argv[1]))["master_ops"]]; cut=K.split_point(ops)
h=PeTTaChainer(); ML.apply(h, ops[:cut])
def child(tag):
    pid=os.fork()
    if pid==0:
        t=time.time(); ML.apply(h, ops[cut:]); print(tag, round(time.time()-t,2), flush=True); os._exit(0)
    os.waitpid(pid,0)
print("gc_thread before", query_once("current_prolog_flag(gc_thread, X)"), flush=True)
child("child1 gc_thread default")
query_once("set_prolog_flag(gc_thread, false)")
print("gc_thread after", query_once("current_prolog_flag(gc_thread, X)"), flush=True)
child("child2 gc_thread false")
child("child3 gc_thread false")
t=time.time(); ML.apply(h, ops[cut:]); print("parent tail", round(time.time()-t,2), flush=True)
