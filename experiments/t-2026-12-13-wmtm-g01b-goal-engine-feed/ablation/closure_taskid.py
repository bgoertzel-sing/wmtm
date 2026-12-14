# Offline ablation: for every open-marker note in the seeded journal, which journal notes close it (closed_by_note etc),
# and how many of those closures join two notes that name DIFFERENT task ids (t-YYYY-MM-DD-...).
import sys,json,time,re,tempfile,shutil,collections
sys.path.insert(0,'.')
from wmtm.goals import needs, notes
S='/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev2/inputs/m04s_j_all.metta'
d=tempfile.mkdtemp(); shutil.copy(S,d+'/j.metta')
cfg={'state_dir':d,'goal_journal_path':d+'/j.metta'}
now=time.time(); N=notes.load(cfg,now,{})
TXT=open(S,errors='ignore').read()
TID=re.compile(r't-20\d\d-\d\d-\d\d-[0-9a-z-]+')
body={m.group(1):m.group(3) for m in notes._NOTE.finditer(TXT)}
tids=lambda s:set(TID.findall(s or ''))
thr=needs.TOPIC_OVERLAP
res=collections.Counter(); rows=[]
for nid,txt in body.items():
    ss=[s for s in needs.sentences(txt) if needs.marker(s) and needs.classify(s)]
    if not ss: continue
    ts=time.mktime(time.strptime(nid[8:23],'%Y%m%dT%H%M%S'))
    try: sigs=needs.extract([{'id':nid,'content':txt,'source_type':'recalled','origin_ts':ts}],now)
    except Exception as e: res['extract_err']+=1; continue
    for sig in sigs:
        res['signals']+=1
        mine=tids(txt)
        first=None
        for cid,cts,ds in N:
            if cts<=sig['ts_last']: continue
            for dd in ds:
                r=needs._note_closes(sig,dd,thr) if dd else None
                if r: first=(cid,r); break
            if first: break
        if not first: res['open']+=1; continue
        res['closed']+=1
        theirs=tids(body.get(first[0],''))
        kind='same_task' if mine&theirs else ('diff_task' if mine and theirs else 'no_task_id')
        res['closed_'+kind]+=1
        rows.append({'item':nid,'closer':first[0],'why':first[1],'kind':kind})
print(json.dumps(res))
json.dump({'counts':res,'rows':rows},open('/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed/ablation/closure_taskid.json','w'),indent=1)
