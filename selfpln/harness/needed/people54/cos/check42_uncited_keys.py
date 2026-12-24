# Which v3 uncited matches (under the real attributed index) come from wrapper-tag bodies or canary text? Counts + (chat,msg) only.
import json,glob,os,re,subprocess,sys,collections
sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/people-audit/wt/selfpln/harness/people')
import people_rule as R
IC="/home/openclaw/.openclaw/protocosmo2-canary-state/iter-channel"; S="/home/openclaw/.openclaw/agents/protocosmo2/sessions"
src={}; reqs=[]
for s in ('completed','late_pending','quarantine'):
    for f in glob.glob(IC+'/'+s+'/*.json'):
        try: d=json.load(open(f)); x=d.get('source') or {}
        except: continue
        if x.get('message_id'):
            k=(int(x['chat_id']),int(x['message_id'])); reqs.append(k+(d.get('prompt',''),)); src[k]={'user_id':x.get('user_id'),'sender_is_bot':x.get('sender_is_bot')}
src=R.attribute_sources(src); idx=R.request_index(reqs,src)
hit=collections.defaultdict(set)
for fn in sorted(os.listdir(S)):
    p=os.path.join(S,fn)
    try: raw=subprocess.run(["zstd","-dc",p],capture_output=True,timeout=60).stdout if fn.endswith('.zst') else open(p,'rb').read()
    except Exception: continue
    for l in raw.decode('utf-8','replace').splitlines():
        try: d=json.loads(l)
        except: continue
        m=d.get('message') or {}
        if m.get('role')!='user': continue
        c=m.get('content'); t=c if isinstance(c,str) else ''.join(x.get('text','') for x in (c or []) if isinstance(x,dict))
        for ch,b in R.ULINE.findall(R.OTHER.sub('',t)):
            if ch=='hive': continue
            k=R._norm(b)[:120]
            if len(k)<15: continue
            for tail,c0,m0,u in idx:
                if k in tail:
                    kind='tag' if k.startswith('<') else 'canary' if 'canary' in k.lower() else 'text'
                    hit[(c0,m0)].add(kind); break
c=collections.Counter(tuple(sorted(v)) for v in hit.values())
print('attributed request keys hit by uncited lines',len(hit)); print(dict(c))
print('tag-only keys',[k for k,v in hit.items() if v=={'tag'}]); print('canary keys',[k for k,v in hit.items() if 'canary' in v])
