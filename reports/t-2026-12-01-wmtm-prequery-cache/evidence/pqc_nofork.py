import json,sys,time,os
P,VD,F=sys.argv[1:4]
sys.path.insert(0,os.path.join(P,"python")); sys.path.insert(0,VD); os.environ["PETTA_PATH"]=P
from pettachainer.pettachainer import PeTTaChainer
from wmtm import master_loader as ML
from wmtm.workers import pc_kbcache as K
ops=[tuple(o) for o in json.load(open(F))["master_ops"]]; cut=K.split_point([list(o) for o in ops])
r={"cut":cut}
t=time.time(); h=PeTTaChainer(); ML.apply(h,ops[:cut]); r["base_build"]=round(time.time()-t,2)
t=time.time(); ML.apply(h,ops[cut:]); r["same_proc_rest"]=round(time.time()-t,2)
t=time.time(); h2=PeTTaChainer(); ML.apply(h2,ops); r["fresh_full"]=round(time.time()-t,2)
print("RES "+json.dumps(r))
