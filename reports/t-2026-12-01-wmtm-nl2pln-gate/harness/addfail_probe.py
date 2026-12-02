import sys,os,json
PETTA="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/petta-3681b9b"; V="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/pettachainer-bdae8d7e"
sys.path.insert(0,PETTA+"/python"); sys.path.insert(0,V); sys.path.insert(0,os.getcwd()); os.environ["PETTA_PATH"]=PETTA
from pettachainer.pettachainer import PeTTaChainer
g=json.load(open(sys.argv[1])); h=PeTTaChainer(); bad=[]
for a in g["note_atoms"]:
    try: h.add_atom(a)
    except Exception as e: bad.append((a[:150],repr(e)[:120]))
print(json.dumps(bad,indent=1))
