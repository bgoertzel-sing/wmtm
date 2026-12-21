# Cut a journal copy at a switch time T. The journal is append-ordered; keep every cluster before the
# first cluster whose ClusterOpenedAt >= T (untimestamped legacy clusters before that point are kept).
# REFUSE if any cluster after the cut has ts < T or lacks ts (would mean order is not append order there).
import sys, re, hashlib
src, T, out = sys.argv[1], sys.argv[2], sys.argv[3]
d = open(src,'rb').read()
parts = re.split(rb'(?=^;;; BEGIN MemoryCluster )', d, flags=re.M)
ts = []
for p in parts:
    m = re.search(rb'\(ClusterOpenedAt \S+ (\S+?)\)', p)
    ts.append(m.group(1).decode() if m else None)
first = next(i for i,t in enumerate(ts) if t and t >= T)
bad = [i for i in range(first, len(parts)) if ts[i] is None or ts[i] < T]
if bad: sys.exit(f"REFUSE T={T}: {len(bad)} clusters after cut are untimed or earlier than T")
b = b''.join(parts[:first]); open(out,'wb').write(b)
mx = max(t for t in ts[:first] if t)
print(f"T={T} kept={first} refused={len(parts)-first} max_kept={mx} sha={hashlib.sha256(b).hexdigest()} bytes={len(b)}")
