# off-vs-off noise floor: r1_off vs r2_off top-10 ctx Jaccard per turn, plus r1 off-vs-feed for comparison
import json,sys
def load(p): return {r['k']:r for r in json.load(open(p))['rows']}
def jac(a,b):
    a,b=set((a or [])[:10]),set((b or [])[:10]); return 1.0 if not (a|b) else len(a&b)/len(a|b)
o1,o2=load('r1_off.json'),load('r2_off.json')
ks=sorted(set(o1)&set(o2))
J={k:jac(o1[k].get('ctx'),o2[k].get('ctx')) for k in ks}
below=[k for k in ks if J[k]<1]
out={'pair':'r1_off vs r2_off','turns':len(ks),'mean':sum(J.values())/len(ks),'min':min(J.values()),'n_below_1':len(below),'turns_below_1':below}
f1=load('r1_feed.json'); arm_below=[k for k in ks if k in f1 and jac(o1[k].get('ctx'),f1[k].get('ctx'))<1]
out['r1_off_vs_feed_below_1']=arm_below; out['overlap']=sorted(set(below)&set(arm_below))
json.dump(out,open('noise_r1off_r2off.json','w'),indent=1); print(json.dumps(out))
