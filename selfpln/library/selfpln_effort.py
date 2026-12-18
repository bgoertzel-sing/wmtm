#!/usr/bin/env python3
"""How much searching does SelfPLN.Ask do for a history of many versions?

    python3 selfpln_effort.py PETTA_ROOT [LIBRARY] [numbers of versions, default 2 4 8 16 30]

Each version has been compared with the one before on 200 cases, tested on 5, and judged with it on 10 changed cases.  For
each length the question is how often the newest version does careful work.  Prints the answer, how many questions came up
on the way, and the time.  The effort should grow in proportion to the number of versions.
"""
import os, random, re, subprocess, sys

HEAD = """!(import! &self (library lib_import))
!(git-import! "https://github.com/trueagi-io/PLN.git" "" "./repos" "ab458c96c8c5500175545cca4960216bf4bbe43c")
!(import! &self (library PLN lib_pln))
!(import! &self lib_selfpln)
(= (Clock) (let $x (translatePredicate (statistics cputime $t)) $t))
"""


def history(last, seed=1):
    R = random.Random(seed); kb = ['(Sentence ((Implication (Being v0) careful) (Counted 36 200)) (old-0))']
    for v in range(1, last + 1):
        kb += [f'(Sentence ((Implication (Being v{v}) (As v{v - 1} careful)) (Counted {R.randint(170, 198)} 200)) (side-{v}))',
               f'(Sentence ((Implication (Being v{v}) careful) (Counted {R.randint(0, 2)} 5)) (tests-{v}))',
               f'(Sentence ((Implication (Being v{v}) (Implication (Not (As v{v - 1} careful)) careful)) (Counted {R.randint(2, 8)} 10)) (new-{v}))',
               f'(Sentence ((Implication (Being v{v - 1}) (Implication (Not (As v{v} careful)) careful)) (Counted {R.randint(2, 8)} 10)) (old-{v}))']
    return kb


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1]); rest = sys.argv[2:]
    library = rest.pop(0) if rest and not rest[0].isdigit() else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib_selfpln.metta')
    lengths = [int(x) for x in rest] or [2, 4, 8, 16, 30]
    folder = os.path.join(root, 'repos', 'SelfPLN_effort'); os.makedirs(folder, exist_ok=True)
    with open(library) as f, open(os.path.join(folder, 'lib_selfpln.metta'), 'w') as g: g.write(f.read())
    print(f'{"versions":>8s}  {"strength":>8s} {"confidence":>10s} {"evidence":>8s} {"questions":>9s} {"seconds":>8s}')
    for k in lengths:
        with open(os.path.join(folder, 'q.metta'), 'w') as f:
            f.write(HEAD + '!(SelfPLN.Tell &kb (' + ' '.join(history(k)) + '))\n')
            f.write(f'!(let* (($t0 (Clock)) ($r (SelfPLN.Ask &kb (Implication (Being v{k}) careful))) ($t1 (Clock))) '
                    f'(case $r ((() (println! (EFFORT none 0 0 (SelfPLN.Count) (- $t1 $t0)))) '
                    f'(((stv $s $c) $E $p) (println! (EFFORT $s $c (length $E) (SelfPLN.Count) (- $t1 $t0)))))))\n')
        try:
            out = subprocess.run(['sh', 'run.sh', 'repos/SelfPLN_effort/q.metta'], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 env=dict(os.environ, LANG='C.UTF-8'), timeout=600).stdout.decode('utf8', 'replace')
        except subprocess.TimeoutExpired:
            print(f'{k:8d}  more than ten minutes'); continue
        m = re.search(r'^\(EFFORT (\S+) (\S+) (\S+) (\S+) (\S+)\)', re.sub(r'\x1b\[[0-9;]*m', '', out), re.M)
        if not m: print(f'{k:8d}  no answer; the end of the output was\n{out[-1500:]}'); continue
        s, c, n, q, t = m.groups()
        print(f'{k:8d}  {float(s) if s != "none" else 0:8.3f} {float(c):10.3f} {int(n):8d} {int(q):9d} {float(t):8.2f}')
    for f in os.listdir(folder): os.remove(os.path.join(folder, f))
    os.rmdir(folder)
