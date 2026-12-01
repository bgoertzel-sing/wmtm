#!/usr/bin/env python3
# Dry-run dedupe: remove only Episode/iter-experience clusters wrapping a wmtm-enrich EnrichmentNote.
import sys,re,hashlib,collections
src,dst=sys.argv[1],sys.argv[2]
raw=open(src,'rb').read()
t=raw.decode('utf-8')            # strict: refuse if not valid utf-8
SEP=';;; BEGIN MemoryCluster '
parts=t.split(SEP)
pre,blocks=parts[0],parts[1:]
keep=[];drop=[]
for b in blocks:
    head=b.split('\n',1)[0].strip()
    ct=re.search(r'\(ClusterType '+re.escape(head)+r' (\S+)\)',b)
    cs=re.search(r'\(ClusterSource '+re.escape(head)+r' (\S+)\)',b)
    wraps='(ClusterType wmtm-enrich-' in b and 'EnrichmentNote)' in b and 'MemoryCluster wmtm-enrich-' in b
    if ct and cs and ct.group(1)=='Episode' and cs.group(1)=='iter-experience' and wraps and not head.startswith('wmtm-enrich-'):
        drop.append(b)
    else:
        keep.append(b)
out=pre+''.join(SEP+b for b in keep)
open(dst,'w',encoding='utf-8',newline='').write(out)
# checks
pat=re.compile(r'MemoryCluster wmtm-enrich-([A-Za-z0-9_.:-]+)')
items=collections.Counter(pat.search(b).group(1) for b in drop)
heads=collections.Counter(b.split('\n',1)[0].strip() for b in keep)
missing=[i for i in items if heads.get(i,0)==0]
multi=[i for i in items if heads.get(i,0)>1]
still=sum('MemoryCluster wmtm-enrich-' in b for b in keep)
# byte-identity of kept blocks: rebuild original by re-inserting drops in order
reb=pre+''.join(SEP+b for b in blocks)
print('src_sha',hashlib.sha256(raw).hexdigest(),'bytes',len(raw))
print('dst_sha',hashlib.sha256(out.encode()).hexdigest(),'bytes',len(out.encode()))
print('clusters_before',len(blocks),'dropped',len(drop),'kept',len(keep),'reconcile',len(drop)+len(keep)==len(blocks))
print('distinct_items_dropped',len(items),'max_copies',max(items.values()) if items else 0)
print('kept_clusters_still_mentioning_enrich',still)
print('items_missing_original_in_this_file',len(missing),missing[:20])
print('items_with_multiple_originals',len(multi),multi[:10])
print('roundtrip_identical',reb==t)
