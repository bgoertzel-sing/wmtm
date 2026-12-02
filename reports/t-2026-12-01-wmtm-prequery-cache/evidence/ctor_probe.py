import sys,os,time;t=time.time()
sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b/python');sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/pettachainer-bdae8d7e');os.environ['PETTA_PATH']='/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b'
import petta;from pettachainer.pettachainer import PeTTaChainer;t1=time.time()
h=PeTTaChainer();t2=time.time();print('TIMING import',round(t1-t,2),'ctor',round(t2-t1,2),flush=True)
