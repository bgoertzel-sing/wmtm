#!/usr/bin/env python3
"""t-2026-12-04-wmtm-manhin-ea005032: admitted wrong/unsupported conclusions by id (no note text).
Same admission path and verdicts as score_ab.py (runpy, one RUNSPEC per run). For each admitted goal judged W or U,
prints note id (from the goal's fact ids), rule, sha256(goal)[:12], and whether its proof uses an improvised instance.
Usage: wrong_ids.py EV REPO label=shadowdir=parsed.jsonl ..."""
import sys, json, re, runpy, io, contextlib, hashlib
EV, REPO = sys.argv[1], sys.argv[2]
FID = re.compile(r"\bs(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z)")
out = {}
for arg in sys.argv[3:]:
    label, D, P = arg.split("=", 2)
    last = {}
    for l in open(P):
        r = json.loads(l); last[(r["doc"], int(r["sent"]))] = r
    imp = {k: {i.get("id") for i in ((r.get("reply") or {}).get("improvised") or []) if isinstance(i, dict)} for k, r in last.items()}
    sys.argv = ["score_ab.py", EV, REPO, label + "=" + D]
    with contextlib.redirect_stdout(io.StringIO()):
        G = runpy.run_path(EV + "/tools/score_ab.py", run_name="__main__")
    ag, gr, q, verdict = G["ag"], G["gr"], G["q"], G["verdict"]
    rows = []
    for g in ag:
        v = verdict(g, gr.get(g, "?"))
        if v not in ("W", "U"): continue
        fids = FID.findall((q.get(g) or {}).get("proof") or "")
        notes = sorted({ts[-7:] for _, _, ts in fids})
        uses = any(iid in imp.get(("ep-note-" + ts, int(s)), ()) for s, iid, ts in fids)
        rows.append({"verdict": v, "notes": notes, "rule": gr.get(g, "?"), "goal_sha12": hashlib.sha256(g.encode()).hexdigest()[:12], "uses_improvised": uses})
    out[label] = sorted(rows, key=lambda r: (r["verdict"], r["rule"], r["goal_sha12"]))
print(json.dumps(out, indent=1, sort_keys=True))
