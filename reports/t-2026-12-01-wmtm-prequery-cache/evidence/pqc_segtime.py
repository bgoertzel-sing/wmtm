import json,sys,time,os
P,VD,F=sys.argv[1:4]
sys.path.insert(0,os.path.join(P,"python")); sys.path.insert(0,VD); os.environ["PETTA_PATH"]=P
from pettachainer.pettachainer import PeTTaChainer
from wmtm import master_loader as ML
ops=[tuple(o) for o in json.load(open(F))["master_ops"]]
t=time.time(); h=PeTTaChainer(); t0=time.time()-t
note=[o for o in ops[447:] if "__" in str(o[1])]; shared=[o for o in ops[447:] if "__" not in str(o[1])]
r={"init":round(t0,2)}
for name,seg in (("prefix447",ops[:447]),("shared_after",shared),("note",note)):
    t=time.time(); ML.apply(h,seg); r[name]=round(time.time()-t,2)
print(json.dumps(r))
