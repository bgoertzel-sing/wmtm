import sys;from time import perf_counter as pc;sys.path.insert(0,'.')
from selfpln_wmtm import real
real.setup('/home/openclaw/research-agent/projects/omegaclaw/selfpln-wp1r/wt')
for s in ['s-20261028','s-20261103']:
  c=real.conversation_real('/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze/'+s)
  out=[]
  for rep in range(2):
    t=pc();a=real.RealAgent(c);a.replay_gap();tg=pc()-t
    t=pc();r=[a.turn(i) for i in range(10)];tt=(pc()-t)/10
    out.append((r,a.store()));print(s,rep,'gap',len(c['gap']),round(tg,1),'s/turn',round(tt,2),flush=True);a.close()
  print(s,'same shown',out[0][0]==out[1][0],'same store',out[0][1]==out[1][1],[i for i in range(10) if out[0][0][i]!=out[1][0][i]],flush=True)
print('DONE',flush=True)
