#!/usr/bin/env python3
"""t-2026-12-04-wmtm-manhin-ea005032: proof-level improvised share (ids/counts only).
For each run: the admitted goals judged correct (same admission path and verdicts as score_ab.py, run through runpy
with one RUNSPEC), and of those, how many have a proof that uses a fact lowered from an instance the parser listed in
reply.improvised (fact id s<sent>_<instance id>_<rel>__ep_note_<ts> -> doc ep-note-<ts>, sentence <sent>, instance id).
Structural check: every fact id in the proofs must resolve to an instance of its sentence's reply; the resolve rate is
printed and the script exits 2 if it is under 99%.
Usage: proof_improv.py EV REPO label=shadowdir=parsed.jsonl ..."""
import sys, json, re, runpy, io, contextlib, collections
EV, REPO = sys.argv[1], sys.argv[2]
FID = re.compile(r"\bs(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z)")
out = {}; bad = 0
for arg in sys.argv[3:]:
    label, D, P = arg.split("=", 2)
    last = {}
    for l in open(P):
        r = json.loads(l); last[(r["doc"], int(r["sent"]))] = r
    inst = {k: {i.get("id") for i in ((r.get("reply") or {}).get("response") or {}).get("instances") or [] if isinstance(i, dict)} for k, r in last.items()}
    imp = {k: {i.get("id") for i in ((r.get("reply") or {}).get("improvised") or []) if isinstance(i, dict)} for k, r in last.items()}
    sys.argv = ["score_ab.py", EV, REPO, label + "=" + D]
    with contextlib.redirect_stdout(io.StringIO()):
        G = runpy.run_path(EV + "/tools/score_ab.py", run_name="__main__")
    ag, gr, q, verdict = G["ag"], G["gr"], G["q"], G["verdict"]
    c = collections.Counter(); rules = collections.Counter(); tot = res = 0
    for g in ag:
        v = verdict(g, gr.get(g, "?")); c["admitted_" + v] += 1
        fids = FID.findall((q.get(g) or {}).get("proof") or "")
        uses = False
        for s, iid, ts in fids:
            k = ("ep-note-" + ts, int(s)); tot += 1
            if iid in inst.get(k, ()): res += 1
            if iid in imp.get(k, ()): uses = True
        if uses:
            c["admitted_%s_improvised" % v] += 1; rules[(v, gr.get(g, "?"))] += 1
    out[label] = dict(c, fact_refs=tot, fact_refs_resolved=res,
                      improvised_by_verdict_rule={"%s %s" % k: n for k, n in sorted(rules.items())})
    if tot and res / tot < 0.99: bad += 1
print(json.dumps(out, indent=1, sort_keys=True))
sys.exit(2 if bad else 0)
