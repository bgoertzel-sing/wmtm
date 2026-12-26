# Applies the 09:09 rule (rule 2 of 08:18, unchanged) to the licensed encoders. Refuses until all counts are in.
import re,os,sys
if 'I33 FULL DONE' not in open('i33_full.log').read(): sys.exit('REFUSED: counts not finished')
def rd(m):
    t=open(f'final_X{m}nolabel.txt').read()
    return {r:(int(n),float(a),float(b)) for r,n,a,b in re.findall(r'(\w+)/(\d+) ([\d.]+) ([\d.]+)',t)}
S=['D2s_1','D2s_2','D3s_1','D3s_2']; V=['R_s0','R_s1']
b=rd('small'); ok=[]
for m in ('small','allmpnet8','bgebase8'):
    d=rd(m); miss=[r for r in S+V if r not in d]
    if miss: sys.exit(f'REFUSED: {m} lacks {miss}')
    assert sum(d[r][0] for r in S)==72 and sum(d[r][0] for r in V)==48
    p=sum(d[r][2] for r in S); q=sum(d[r][2] for r in V); p0=sum(b[r][2] for r in S); q0=sum(b[r][2] for r in V)
    good=m!='small' and p-p0>=5-1e-9 and q>=q0-1e-9
    print(m,'turns short4 %.1f/72 (%+.1f) dev6 %.1f/48 (%+.1f)'%(p,p-p0,q,q-q0),'D5s_1',d.get('D5s_1'),'PASS' if good else '-')
    if good: ok.append((p,m=='allmpnet8',m))
print('ENCODER:',max(ok)[2] if ok else 'bge-small')
