# probe: why is a kb-cache hit slower than a fresh run? time ML.apply of the tail ops fresh vs in a forked child
import json, os, sys, time
V="/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor"
P=V+"/petta-3681b9b"; sys.path.insert(0,P+"/python"); sys.path.insert(0,V+"/pettachainer-bdae8d7e"); os.environ["PETTA_PATH"]=P
t=time.time(); import petta; from pettachainer.pettachainer import PeTTaChainer; from wmtm import master_loader as ML
print("import", round(time.time()-t,2), flush=True)
from wmtm.workers import pc_kbcache as K
ops=[tuple(o) for o in json.load(open(sys.argv[1]))["master_ops"]]; cut=K.split_point(ops)
t=time.time(); h=PeTTaChainer(); print("ctor", round(time.time()-t,2), flush=True)
t=time.time(); ML.apply(h, ops[:cut]); print("prefix", cut, round(time.time()-t,2), flush=True)
pid=os.fork()
if pid==0:
    t=time.time(); ML.apply(h, ops[cut:]); print("child tail", len(ops)-cut, round(time.time()-t,2), flush=True); os._exit(0)
os.waitpid(pid,0)
t=time.time(); ML.apply(h, ops[cut:]); print("parent tail (no fork)", len(ops)-cut, round(time.time()-t,2), flush=True)
