
import json,sys,glob,os
# Per-pair / per-arm tables (text-free: ids, counts, flags only) from analyze_seeded output + v2 jsons.
summ=json.load(open(sys.argv[1])); E=os.path.dirname(os.path.abspath(__file__))
P=summ['pairs']; out=[]
out.append("| arm | "+" | ".join(m+" (per run)" for m in ('current_right','query_right','query_old_shown','old_proved'))+" |")
out.append("|---"*5+"|")
for a in ('off','m04','e07','both'):
    if a in P: out.append("| %s | "%a+" | ".join(str(P[a][m]['per_run']) for m in ('current_right','query_right','query_old_shown','old_proved') if m in P[a])+" |")
out.append("\n| run | journal lines | DerivedBelief | WMTMLTI | worker_runs | turns_with_admits |\n|---|---|---|---|---|---|")
for f in sorted(glob.glob(E+'/v2_*_[12].json')):
    d=json.load(open(f)); j=d['journal_new']
    out.append("| %s | %s | %s | %s | %s | %s |"%(os.path.basename(f)[3:-5],j['lines'],j['DerivedBelief'],j['WMTMLTI'],d['worker_runs'],d['turns_with_admits']))
def pd(a,b):
    A,B=a['probes'],b['probes']
    return (sum(A[k].get('block_ids')!=B[k].get('block_ids') for k in A),
            sum(any(A[k][x]!=B[k].get(x) for x in A[k] if x!='block_ids') for k in A), len(A))
L=lambda n:json.load(open(E+'/v2_%s.json'%n)) if os.path.exists(E+'/v2_%s.json'%n) else None
out.append("\n| comparison | block_ids differ | flag rows differ | probes |\n|---|---|---|---|")
for x,y in [('off_1','m04_1'),('off_2','m04_2'),('e07_1','both_1'),('e07_2','both_2'),('off_1','off_2'),('m04_1','m04_2'),('e07_1','e07_2'),('both_1','both_2'),('off_1','e07_1'),('off_2','e07_2')]:
    a,b=L(x),L(y)
    if a and b: i,f,n=pd(a,b); out.append("| %s vs %s | %d | %d | %d |"%(x,y,i,f,n))
print("\n".join(out))
