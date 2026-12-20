# Needed-note labels for the WP10 watch messages, by WP1 freeze label.py's rule (fixed there before outcomes):
# note n is NEEDED by a message iff n is known in the copy (journal cluster or store item) and the agent's reply
# (A) quotes n's id as a whole token. RULE A ONLY (cos answer 1, 2026-12-20: rule B dropped 12-18).
# Replies read read-only from the sqlite transcript. Output: ids and counts only, never text.
import sys, json, re, hashlib, collections, sqlite3, subprocess
copy, msgs, idxs, out = sys.argv[1], sys.argv[2], sys.argv[3].split(','), sys.argv[4]
D='/home/openclaw/.openclaw/agents/protocosmo2/agent/openclaw-agent.sqlite'
tok=re.compile(r"[a-z0-9]+")
def sh(w,k=8): return {hashlib.blake2b(" ".join(w[j:j+k]).encode(),digest_size=8).digest() for j in range(len(w)-k+1)}
notes={}; cur=None
for ln in open(copy+'/_journal/journal.metta',encoding='utf-8',errors='replace'):
    if ln.startswith(";;; BEGIN MemoryCluster"): cur=ln.split()[3].strip(); notes.setdefault(cur,[])
    elif ln.startswith("(EventNote ") and cur:
        m=re.match(r'\(EventNote \S+ "(.*)"\)\s*$',ln)
        if m: notes[cur].append(m.group(1))
st=json.load(open(copy+'/_wmtm_state.json'))
for k,v in (st.get('store',{}).get('items') or {}).items():
    notes.setdefault(k,[]); c=v.get('content') if isinstance(v,dict) else None
    if isinstance(c,str): notes[k].append(c)
owner=collections.defaultdict(set)
for n,t in notes.items():
    for h in sh(tok.findall(" ".join(t).lower())): owner[h].add(n)
owner={h:s for h,s in owner.items() if len(s)<=3}
idre=re.compile(r"(?<![A-Za-z0-9_-])([A-Za-z][A-Za-z0-9_.-]*[0-9A-Za-z])(?![A-Za-z0-9_-])")
byts={}
for p in idxs:
    for x in json.load(open(p)): byts.setdefault(x['ts'][:19],x)
c=sqlite3.connect(f'file:{D}?mode=ro',uri=True,timeout=5)
def reply(sid,seq):
    for s,ej,ez in c.execute('select seq,event_json,event_zstd from transcript_events where session_id=? and seq>? order by seq limit 4',(sid,seq)):
        e=json.loads(ej if ej is not None else subprocess.run(['zstd','-dc'],input=ez,capture_output=True).stdout.decode('utf-8','replace'))
        m=e.get('message') or {}
        if m.get('role')=='assistant':
            ct=m.get('content'); return ct if isinstance(ct,str) else "\n".join(p.get('text','') for p in ct if isinstance(p,dict) and p.get('type')=='text')
        if m.get('role')=='user': return None
    return None
res=[]; kinds=collections.Counter(); empty=0
for l in open(msgs):
    m=json.loads(l); x=byts.get(m['ts'][:19]); t=reply(x['session_id'],x['seq']) if x else None
    if not t: empty+=1; res.append([]); continue
    A={y for y in idre.findall(t) if y in notes and '-' in y}; B=set()
    for n in A|B: kinds['A+B' if n in A and n in B else 'A' if n in A else 'B']+=1
    res.append(sorted(A|B))
json.dump(dict(rule='WP1 label.py rule A only (rule-A baseline, thin)', copy_journal_sha=hashlib.sha256(open(copy+'/_journal/journal.metta','rb').read()).hexdigest(), messages_sha=hashlib.sha256(open(msgs,'rb').read()).hexdigest(), needed=res), open(out,'w'))
print(json.dumps(dict(msgs=msgs.split('work/')[-1], n=len(res), empty_reply=empty, with_label=sum(1 for r in res if r), labels=sum(map(len,res)), kinds=kinds)))
