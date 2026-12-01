
import subprocess,collections,sys
def lines(a,b,f=None):
    cmd=['git','diff','-U0',a,b]+(['--',f] if f else [])
    out=subprocess.run(cmd,capture_output=True,text=True).stdout.splitlines()
    c=collections.Counter()
    for l in out:
        if (l.startswith('+') and not l.startswith('+++')) or (l.startswith('-') and not l.startswith('---')):
            c[l]+=1
    return c
files=subprocess.run(['git','diff','--name-only','7c53db1','HEAD'],capture_output=True,text=True).stdout.split()
ofiles=subprocess.run(['git','diff','--name-only','9ae53b4','be2a272'],capture_output=True,text=True).stdout.split()
print('files rebased vs main:',len(files)); print('files PR69 vs its base:',len(ofiles)); print('same file set:',sorted(files)==sorted(ofiles))
for f in sorted(set(files)|set(ofiles)):
    a=lines('7c53db1','HEAD',f); b=lines('9ae53b4','be2a272',f)
    if a==b: print('  %-55s identical added/removed lines (%d)'%(f,sum(a.values())))
    else:
        print('  %-55s DIFFERS: only in rebased %d, only in PR69 %d'%(f,sum((a-b).values()),sum((b-a).values())))
        for l,n in sorted((a-b).items()): print('      rebased-only x%d: %s'%(n,l[:150]))
        for l,n in sorted((b-a).items()): print('      pr69-only    x%d: %s'%(n,l[:150]))

