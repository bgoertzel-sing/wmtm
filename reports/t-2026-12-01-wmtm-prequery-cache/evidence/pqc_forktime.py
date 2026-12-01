import json,sys,time,os
P,VD,F=sys.argv[1:4]
sys.path.insert(0,os.path.join(P,"python")); sys.path.insert(0,VD); os.environ["PETTA_PATH"]=P
from pettachainer.pettachainer import PeTTaChainer
from wmtm import master_loader as ML
from wmtm.workers import pc_kbcache as K
ops=[tuple(o) for o in json.load(open(F))["master_ops"]]; cut=K.split_point([list(o) for o in ops])
r={"cut":cut}
for rep in range(2):
    t=time.time(); h=PeTTaChainer(); ML.apply(h,ops); r["fresh_full_%d"%rep]=round(time.time()-t,2); del h
t=time.time(); h=PeTTaChainer(); ML.apply(h,ops[:cut]); r["base_build"]=round(time.time()-t,2)
for rep in range(2):
    rd,wr=os.pipe(); t=time.time(); pid=os.fork()
    if pid==0:
        t1=time.time(); ML.apply(h,ops[cut:]); os.write(wr,json.dumps([round(t1-t,3),round(time.time()-t1,2)]).encode()); os._exit(0)
    os.waitpid(pid,0); x=json.loads(os.read(rd,200)); r["fork_%d"%rep]=x[0]; r["child_apply_%d"%rep]=x[1]
print("RES "+json.dumps(r))
