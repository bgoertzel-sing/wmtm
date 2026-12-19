import sys,json,numpy as np,importlib
tree,mod,fn=sys.argv[1:4]
sys.path.insert(0,tree+'/selfpln/harness')
f=getattr(importlib.import_module('selfpln_wmtm.'+mod),fn)
r=np.random.default_rng(7);out=[]
for i in range(200):
  g=[(r.random(r.integers(2,30))<r.random()).astype(float) for _ in range(r.integers(2,13))]
  out.append(str(f(g)))
print(json.dumps(out))
