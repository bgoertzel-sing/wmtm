"""Put beliefs and questions to lib_selfpln.metta, running in PeTTa, and read the answers.

    L = Library('/path/to/PeTTa', '/path/to/lib_selfpln.metta')
    kb = [holds('v0', 'in-view', 36, 200, 'old-1'), link('v1', 'v0', 'in-view', 178, 200, 'side-1')]
    L.ask([(kb, being('v1', 'in-view'))])          # -> [Answer(truth=(0.18, 0.97), evidence=['old-1', 'side-1'], steps=1)]

Every question gets an Atomspace of its own.  Starting PeTTa takes a few seconds, a question some hundredths of one, so ask
many at a time.
"""
import os, re, subprocess
from collections import namedtuple

Answer = namedtuple('Answer', 'truth evidence steps')
NAME, EVIDENCE = re.compile(r'[A-Za-z][A-Za-z0-9_-]*'), re.compile(r'[a-z][a-z0-9_-]*-\d+')

HEAD = """!(import! &self (library lib_import))
!(git-import! "https://github.com/trueagi-io/PLN.git" "" "./repos" "ab458c96c8c5500175545cca4960216bf4bbe43c")
!(import! &self (library PLN lib_pln))
!(import! &self lib_selfpln)
(= (Steps (given $S $T $E)) 0)
(= (Steps (step $n $S $T $proofs)) (+ 1 (foldl-atom (map-atom $proofs Steps) 0 +)))
(= (Result $i $r) (case $r ((() (println! (RESULT $i none)))
                            (((stv $s $c) $E $p) (println! (RESULT $i $s $c (Steps $p) $E))))))
"""


# ------------------------------------------------------------------------------------------------- writing beliefs
def being(version, statement): return f'(Implication (Being {name(version)}) {statement})'


def sentence(statement, k, n, *evidence):
    """statement was the case in k of n cases.  Evidence identifiers end in a number, as in old-1: a list of identifiers is
    an expression, and PeTTa would evaluate it if its first element were the name of a function."""
    assert evidence and all(EVIDENCE.fullmatch(e) for e in evidence), evidence
    assert 0 <= k <= n and n > 0, (k, n)
    return f'(Sentence ({statement} (Counted {k} {n})) ({" ".join(sorted(evidence))}))'


def holds(version, s, k, n, *evidence): return sentence(being(version, s), k, n, *evidence)
def link(new, old, s, same, n, *evidence): return sentence(being(new, f'(As {name(old)} {s})'), same, n, *evidence)
def on_changed(version, other, s, k, n, *evidence):
    """s holds of `version` in k of n cases, all of them cases on which the two versions differ."""
    return sentence(being(version, f'(Implication (Not (As {name(other)} {s})) {s})'), k, n, *evidence)


def name(x):
    assert NAME.fullmatch(x), x
    return x


# ------------------------------------------------------------------------------------------------- asking
class Library:
    def __init__(self, petta, library):
        self.petta = os.path.abspath(petta)
        with open(library) as f: self.text = f.read()

    def run(self, program, timeout=1800):
        folder = os.path.join(self.petta, 'repos', f'selfpln_run_{os.getpid()}'); os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, 'lib_selfpln.metta'), 'w') as f: f.write(self.text)
        with open(os.path.join(folder, 'questions.metta'), 'w') as f: f.write(program)
        out = subprocess.run(['sh', 'run.sh', f'repos/{os.path.basename(folder)}/questions.metta'], cwd=self.petta, timeout=timeout,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, LANG='C.UTF-8')).stdout.decode('utf8', 'replace')
        for f in os.listdir(folder): os.remove(os.path.join(folder, f))
        os.rmdir(folder)
        return re.sub(r'\x1b\[[0-9;]*m', '', out)

    def ask(self, questions, batch=100, depth=None):
        """questions: a list of (beliefs, question).  Returns an Answer for each, or None where nothing can be concluded.
        depth: how many rules deep a proof may be, 40 if not given.  One step from a version to the next takes one rule."""
        answers = {}
        for lo in range(0, len(questions), batch):
            program = HEAD
            for i, (kb, q) in list(enumerate(questions))[lo:lo + batch]:
                program += f"!(SelfPLN.Tell &kb{i} ({' '.join(kb)}))\n!(Result {i} (SelfPLN.Ask &kb{i} {q}{'' if depth is None else f' {depth}'}))\n"
            out = self.run(program)
            for line in re.findall(r'^\(RESULT (.*)\)\s*$', out, re.M):
                i, rest = line.split(' ', 1)
                if rest == 'none': answers[int(i)] = None; continue
                s, c, steps, evidence = re.fullmatch(r'(\S+) (\S+) (\S+) \((.*)\)', rest).groups()
                answers[int(i)] = Answer((float(s), min(float(c), 1.0)), evidence.split(), int(steps))
            missing = [i for i in range(lo, min(lo + batch, len(questions))) if i not in answers]
            if missing: raise RuntimeError(f'no result for questions {missing[:5]}; the end of the output was:\n{out[-2000:]}')
        return [answers[i] for i in range(len(questions))]
