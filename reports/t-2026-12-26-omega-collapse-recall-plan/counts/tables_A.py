# Builds the label-free tables for the plan from final_X*.txt and i27_X*.txt, and applies encoder rule 2 (written 08:18) as it stands. Refuses incomplete input. Writes tables_A.md.
import re,sys
def fin(t):
    s=open(f'final_{t}.txt').read(); return {r:(int(n),float(o),float(q)) for r,n,o,q in re.findall(r'(\w+_\w+)/(\d+) ([\d.]+) ([\d.]+)',s)}
F={k:fin(t) for k,t in (('small','Xsmallnolabel'),('int8','Xint8pcnolabel'),('nophrase','Xsmallnophrase'))}
SH=('D2s_1','D2s_2','D3s_1','D3s_2','D5s_1'); LONG=('D2l_1','D2l_2','D3l_2','D5l_1'); DEV=('R_s0','R_s1')
need={'small':SH+LONG+DEV,'int8':SH+DEV,'nophrase':SH}
miss=[(k,r) for k,v in need.items() for r in v if r not in F[k]]
if miss: print('REFUSED, missing',miss); sys.exit(1)
o=['| Run (pairs) | bge-small, one score | bge-small, turns | int8 mpnet, one score | int8 mpnet, turns |','|---|---|---|---|---|']
g=lambda k,r,i: f'{F[k][r][i]:g}' if r in F[k] else 'not counted'
for r in SH+LONG+DEV: o.append(f"| {'dev6 ' if r in DEV else ''}{r} ({F['small'][r][0]}) | {g('small',r,1)} | {g('small',r,2)} | {g('int8',r,1)} | {g('int8',r,2)} |")
S=lambda k,rs,i: round(sum(F[k][r][i] for r in rs),1)
R2=SH[:4]; a,b=S('small',R2,2),S('int8',R2,2); c,d=S('small',DEV,2),S('int8',DEV,2)
o+=['',f'Rule 2, neutral turns, first 10 places: four short runs bge-small {a}, int8 mpnet {b} of 72 (needs +5); dev6 bge-small {c}, int8 mpnet {d} of 48 (must not be worse).',f"RULE 2 DECISION: {'int8 mpnet' if b-a>=5 and d>=c else 'bge-small stays'}"]
for k in ('small','int8'):
    rs=[r for r in SH+LONG if r in F[k]]; o.append(f"Sharing, {k}, {sum(F[k][r][0] for r in rs)} pairs: one score {S(k,rs,1)}, turns {S(k,rs,2)}")
o.append(f"Moderator wording (diagnosis), bge-small, one score, five short runs, 120 pairs: kept {S('small',SH,1)}, removed {S('nophrase',SH,1)}")
for t in ('Xsmallnolabel','Xint8pcnolabel'):
    s=open(f'i27_{t}.txt').read(); o+=['',f'Ceilings {t}: '+re.search(r'^groups (.*)$',s,re.M)[1]]+[l for l in s.splitlines() if l.startswith('one score')]
open('tables_A.md','w').write('\n'.join(o)+'\n'); print('TABLES OK'); print('\n'.join(l for l in o if l[:4] in ('Rule','RULE','Shar','Mode')))
