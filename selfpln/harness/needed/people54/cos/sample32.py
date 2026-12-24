import json,glob,subprocess,os,random,re,sys
sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/people-audit/wt/selfpln/harness/people')
import people_rule as R
E="/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze"; S="/home/openclaw/.openclaw/agents/protocosmo2/sessions"
cl={(x['stretch'],x['i']):x['cls'] for x in json.load(open('/home/openclaw/research-agent/projects/omegaclaw/people-audit/wt/selfpln/harness/results/people/frozen_1440_classes.json'))}
rows={}
for f in glob.glob(E+'/s-*/messages.jsonl'):
    for l in open(f): r=json.loads(l); rows[(f.split('/')[-2],r['i'])]=r
random.seed(20261223)
by={}
for k,c in cl.items(): by.setdefault(c,[]).append(k)
for c,ks in sorted(by.items()):
    smp=random.sample(sorted(ks),min(8,len(ks)))
    print('=====',c,len(ks),'sample',len(smp))
    for k in smp:
        r=rows[k]
        out=subprocess.run(["zstd","-dc",os.path.join(S,r['session_file'])],capture_output=True).stdout.decode('utf-8','replace').splitlines()
        m=json.loads(out[r['line']])['message']; ct=m['content']
        t=ct if isinstance(ct,str) else ''.join(x.get('text','') for x in ct if isinstance(x,dict))
        cur=R.current_message(t).strip()
        print(' ',k,'|',re.sub(r'\s+',' ',cur[:110]))
