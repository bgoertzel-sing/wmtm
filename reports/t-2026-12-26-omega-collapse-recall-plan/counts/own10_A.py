# Fact in the callback cue's own top 10 (diagnosis: the most any fair sharing of 10 places could keep). Usage: own10_A.py TAG|stored
import json,glob,sys,collections
t=sys.argv[1]; H=collections.Counter(); N=collections.Counter()
for f in glob.glob('/home/omegarunner/work/m3_scratch/cenlists2_D*.json' if t=='stored' else f'i9_{t}_D*.json'):
    g=f[:-5][-5:-2]
    for x in json.load(open(f)):
        N[g]+=1; l=x['cen'][x['back'].index(0)] if 0 in x['back'] else None; H[g]+=bool(l and set(x['ids'])&{e[0] for e in l[:10]})
print(t,' '.join(f'{g} {H[g]}/{N[g]}' for g in sorted(N)),'| all',sum(H.values()),'/',sum(N.values()))
