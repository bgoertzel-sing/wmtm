"""
selfpln_chains.py - do truth values stay trustworthy along chains of inference?
Source of the numbers on long chains in "Self-Epistemic PLN via Probabilistic Distinction Calculus".

Makes many small self-modifying systems at random, writes down what their tests, probes and records would show, and
puts a question about one version of each to lib_selfpln.metta running in PeTTa.  The true answer is known.
"holds" = how often the 90% interval of the answer contains it.

Usage: python3 selfpln_chains.py PETTA_ROOT [number of systems, default 2000]
PETTA_ROOT is a PeTTa checkout (trueagi-io/PeTTa) that can fetch or already has repos/PLN.  Needs numpy and scipy.
"""
import os, re, subprocess, sys
import numpy as np
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
M, PARTS = 4000, ("planner", "search", "writer")                # cases per system; parts that a rewrite may replace


def system(rng):
    """One system: its versions come from each other by changing one part.  Returns known facts, question, true rate."""
    a, b1, b2, w = rng.uniform(.05, .6), rng.uniform(.3, 1), rng.uniform(0, .2), rng.uniform(.05, .4)
    use = {"planner": rng.random(M) < a}
    use["search"] = rng.random(M) < np.where(use["planner"], b1, b2); use["writer"] = rng.random(M) < w
    careful, out, edit = {1: rng.random(M) < rng.uniform(.05, .95)}, {1: np.zeros(M, int)}, {}
    u, r = rng.random((2, M)), (rng.uniform(.6, 1), rng.uniform(0, .4), rng.uniform(.6, 1), rng.uniform(0, .4))
    for v in range(2, int(rng.integers(3, 6))):
        p, part = int(rng.integers(max(1, v - 2), v)), PARTS[rng.integers(3)]
        ch = use[part] & (rng.random(M) < rng.uniform(.2, 1))   # outputs change on some of the cases that use the part
        careful[v] = np.where(ch, rng.random(M) < rng.uniform(0, 1), careful[p]); out[v] = np.where(ch, v, out[p]); edit[v] = p, part
    tidy = {v: u[0] < np.where(x, r[0], r[1]) for v, x in careful.items()}
    accepted = {v: u[1] < np.where(x, r[2], r[3]) for v, x in tidy.items()}
    skills = {"careful": careful, "tidy": tidy, "accepted": accepted}

    facts = []
    def add(statement, truth): facts.append(f"(Sentence ({statement} {truth}) (e{len(facts) + 1}))")
    def count(statement, x, n): add(statement, f"(Counted {int(x[rng.integers(0, len(x), n)].sum()) if len(x) else 0} {n})")
    V = sorted(careful)
    for v in rng.choice(V, size=min(len(V), int(rng.integers(1, 4))), replace=False):
        count(f"(Implication (Being v{v}) careful)", careful[v], int(rng.choice([10, 20, 40])))
    for name in ("tidy", "accepted"):
        if rng.random() < .35: v = rng.choice(V); count(f"(Implication (Being v{v}) {name})", skills[name][v], int(rng.choice([10, 20])))
    for v, (p, part) in edit.items():                           # agreement is measured for half of the rewrites
        if rng.random() < .5: count(f"(Implication (Being v{v}) (As v{p} careful))", out[v] == out[p], int(rng.choice([50, 200])))
        else: add(f"(Differ v{p} v{v} {part})", "(stv 1.0 0.99)")
    count("(Implication (On careful) (Uses planner))", use["planner"], 200)
    count("(Implication (On careful) (Uses writer))", use["writer"], 200)
    count("(Implication (Uses planner) (Uses search))", use["search"][use["planner"]], 200)
    count("(Implication (Not (Uses planner)) (Uses search))", use["search"][~use["planner"]], 200)
    n = int(rng.choice([50, 200])); past = rng.random((4, n)) < np.array(r)[:, None]
    for law, x in zip(("careful tidy", "(Not careful) tidy", "tidy accepted", "(Not tidy) accepted"), past):
        add(f"(Implication {law})", f"(Counted {int(x.sum())} {n})")
    name, v = list(skills)[rng.integers(3)], int(rng.choice(V))
    return facts, f"(Implication (Being v{v}) {name})", skills[name][v].mean()


HEAD = """!(import! &self (library lib_import))
!(git-import! "https://github.com/trueagi-io/PLN.git" "" "./repos" "ab458c96c8c5500175545cca4960216bf4bbe43c")
!(import! &self (library PLN lib_pln))
!(import! &self lib_selfpln)
(= (Steps (given $S $T $E)) 0)
(= (Steps (step $n $S $T $proofs)) (+ 1 (foldl-atom (map-atom $proofs Steps) 0 +)))
(= (Result $i $r) (case $r ((() (println! (RESULT $i none 0 0)))
                            (((stv $s $c) $E $p) (println! (RESULT $i $s $c (Steps $p))))
                            (((stv $s $c) $E) (println! (RESULT $i $s $c 0))))))
"""


def answers(root, systems, library, how):
    folder = os.path.join(root, "repos", "SelfPLN_chains"); os.makedirs(folder, exist_ok=True)
    open(os.path.join(folder, "lib_selfpln.metta"), "w").write(library); got = {}
    for lo in range(0, len(systems), 100):
        text = HEAD
        for i, (facts, question, _) in list(enumerate(systems))[lo:lo + 100]:
            if how == "PLN.Query": text += f"!(Result {i} (PLN.Query ({' '.join(facts)}) {question} 150 60 600))\n"
            else: text += f"!(SelfPLN.Tell &w{i} ({' '.join(facts)}))\n!(Result {i} (SelfPLN.Ask &w{i} {question}))\n"
        open(os.path.join(folder, "questions.metta"), "w").write(text)
        out = subprocess.run(["sh", "run.sh", "repos/SelfPLN_chains/questions.metta"], cwd=root, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=dict(os.environ, LANG="C.UTF-8")).stdout.decode("utf8", "replace")
        for i, s, c, n in re.findall(r"^\(RESULT (\d+) (\S+) (\S+) (\S+)\)", re.sub(r"\x1b\[[0-9;]*m", "", out), re.M):
            if s != "none": got[int(i)] = float(s), min(float(c), 1 - 1e-9), int(n)
    return got


def score(got, systems):
    rows = []
    for i, (s, c, n) in got.items():
        w = c / (1 - c); m = (w * s + .5) / (w + 1); lo, hi = beta.ppf((.05, .95), m * (w + 1), (1 - m) * (w + 1)); p = systems[i][2]
        rows.append((lo - 1e-9 <= p <= hi + 1e-9, hi - lo, abs(m - p), n))
    return np.array(rows, float)


def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


if __name__ == "__main__":
    root, N = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    rng = np.random.default_rng(2026); systems = [system(rng) for _ in range(N)]
    lib = open(os.path.join(HERE, "lib_selfpln.metta")).read()
    # the same rules and chains, with other truth functions
    known = swap(swap(lib, "($dq (Deviation $Q))", "($dq 0.0)"), "(= (Agreement (stv $tau $d)) (* $tau $d))", "(= (Agreement (stv $tau $d)) $tau)")
    mp = swap(swap(lib, "(= (Truth_Cases $Q $T1 $T2)\n", "(= (Truth_Cases $Q $T1 $T2) (Truth_ModusPonens $Q $T1))\n(= (Unused1 $Q $T1 $T2)\n"),
              "(= (Truth_Cross $Tau (stv $s $c))\n", "(= (Truth_Cross $Tau $T) (Truth_ModusPonens $Tau $T))\n(= (Unused2 $Tau (stv $s $c))\n")
    results = {}
    for name, library, how in (("rules of this paper", lib, "ask"), ("same, in PLN.Query", lib, "PLN.Query"),
                               ("inferred premises taken as certain", known, "ask"), ("PLN's modus ponens formula", mp, "ask")):
        results[name] = got = answers(root, systems, library, how); r = score(got, systems)
        print(f"{name:36s} answered {len(got):5d} of {N}   holds {r[:,0].mean():.3f}   width {r[:,1].mean():.2f}   mean error {r[:,2].mean():.3f}", flush=True)
        if how == "ask":
            for a, b in ((0, 0), (1, 2), (3, 4), (5, 6), (7, 9), (10, 99)):
                k = (r[:, 3] >= a) & (r[:, 3] <= b)
                if k.any(): print(f"      {a}-{b} steps: {k.sum():5d} questions   holds {r[k,0].mean():.3f}   width {r[k,1].mean():.2f}   mean error {r[k,2].mean():.3f}", flush=True)
    x, y = results["rules of this paper"], results["same, in PLN.Query"]; both = [i for i in x if i in y]
    same = np.mean([abs(x[i][0] - y[i][0]) < 1e-6 and abs(x[i][1] - y[i][1]) < 1e-6 for i in both])
    u, v = ({i: r[1] for i, r in zip(g, score(g, systems))} for g in (x, y))
    print(f"SelfPLN.Ask and PLN.Query gave the same answer to {same:.3f} of {len(both)} questions; "
          f"Ask had the narrower interval in {np.mean([u[i] < v[i] - 1e-6 for i in both]):.3f}, PLN.Query in {np.mean([v[i] < u[i] - 1e-6 for i in both]):.3f}")
