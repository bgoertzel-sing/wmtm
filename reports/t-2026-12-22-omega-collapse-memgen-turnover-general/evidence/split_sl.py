# used and lowest recency per agent count and message length, from the scorer's per-run rows
import re, collections
R={}
for l in open('b12tab.md'):
    m=re.match(r'\| (D([235])([sl])_[12]) \| (OFF|D10|D11|last-60 window) \| ([\d.]+) \| (\d+)/(\d+) = ',l)
    if m: R[m[4],m[1]]=(m[2],m[3],float(m[5]),int(m[6]),int(m[7]))
for d in ('d0','d12','d13','d14'):
    for l in open(d+'tab.md'):
        m=re.match(r'\| [235] \| (D([235])([sl])_[12]) \| (D\d+) \| ([\d.]+) \| (\d+)/(\d+) \|',l)
        if m and m[4]==d.upper(): R[m[4],m[1]]=(m[2],m[3],float(m[5]),int(m[6]),int(m[7]))
G=collections.defaultdict(list)
for (d,r),v in R.items(): G[d,v[0]+v[1]].append(v[2:])
cols=['2s','2l','3s','3l','5s','5l']
print('| design | '+' | '.join(f"{c[0]} agents {'short' if c[1]=='s' else 'long'}" for c in cols)+' |'); print('|'+'---|'*7)
for d in ('last-60 window','OFF','D0','D10','D11','D12','D13','D14'):
    assert sum(len(G[d,c]) for c in cols)==9,(d,[len(G[d,c]) for c in cols])
    print(f'| {d} | '+' | '.join(f"{sum(x[1] for x in G[d,c])}/{sum(x[2] for x in G[d,c])} ({min(x[0] for x in G[d,c]):.3f})" for c in cols)+' |')
