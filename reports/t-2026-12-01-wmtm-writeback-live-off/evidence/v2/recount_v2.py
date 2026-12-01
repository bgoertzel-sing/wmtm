#!/usr/bin/env python3
# counts-only recompute (v2): backup journal vs live journal; no note text printed
import re,collections,hashlib,sys
R='/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos'
SEP=';;; BEGIN MemoryCluster '
pat=re.compile(r'MemoryCluster wmtm-enrich-([A-Za-z0-9_.:-]+)')
def load(p):
    raw=open(p,'rb').read(); t=raw.decode('utf-8'); return hashlib.sha256(raw).hexdigest(), len(raw), t.split(SEP)[1:]
def head(b): return b.split('\n',1)[0].strip()
bs,bn,bb=load(R+'/backups/wmtm-writeback-off-20261201T0112Z/journal.metta.pre-dedupe')
ls,ln,lb=load(R+'/memory/_journal/journal.metta')
out=[f"backup sha {bs} bytes {bn} clusters {len(bb)}", f"live   sha {ls} bytes {ln} clusters {len(lb)}"]
items=collections.Counter(); wrapper_heads=set()
for b in bb:
    m=pat.search(b); h=head(b)
    if m and not h.startswith('wmtm-enrich-'): items[m.group(1)]+=1; wrapper_heads.add(h)
bheads=collections.Counter(head(b) for b in bb); lheads=collections.Counter(head(b) for b in lb)
out.append(f"enrich wrappers in backup {sum(items.values())} distinct wrapped source items {len(items)} max_copies {max(items.values())}")
out.append(f"source items as cluster head in backup: once {sum(bheads[i]==1 for i in items)} zero {sum(bheads[i]==0 for i in items)} multi {sum(bheads[i]>1 for i in items)}")
out.append(f"source items as cluster head in live:   once {sum(lheads[i]==1 for i in items)} zero {sum(lheads[i]==0 for i in items)} multi {sum(lheads[i]>1 for i in items)}")
zero=[i for i in items if lheads[i]==0]; out.append(f"items with no head in live (ids only): {zero}")
lost=set(bheads)-set(lheads); new=[h for h in lheads if h not in bheads]
out.append(f"backup heads absent from live {len(lost)}; of which NOT enrich wrappers {len(lost-wrapper_heads)}")
out.append(f"backup clusters minus wrappers = {len(bb)-sum(1 for b in bb if head(b) in wrapper_heads)}")
out.append(f"live clusters mentioning wmtm-enrich {sum('wmtm-enrich-' in b for b in lb)} EnrichmentNote {sum('EnrichmentNote' in b for b in lb)}")
out.append(f"live heads not in backup (post-swap appends) {len(new)}")
for b in lb:
    h=head(b)
    if h in new:
        ct=re.search(r'\(ClusterType \S+ (\S+)\)',b); cs=re.search(r'\(ClusterSource \S+ (\S+)\)',b); oa=re.search(r'\(ClusterOpenedAt \S+ (\S+)\)',b)
        out.append(f"  {h} type={ct and ct.group(1)} source={cs and cs.group(1)} opened={oa and oa.group(1)} bytes={len(b.encode())} nested_MemoryCluster={b.count('MemoryCluster')} EnrichmentNote={b.count('EnrichmentNote')} wraps_known_item={bool(pat.search(b))}")
print('\n'.join(out))
