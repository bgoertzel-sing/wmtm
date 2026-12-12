"""rework 5: why M-04 / E-07 never fired on the 9 real pairs. Text-free output (ids, counts, booleans)."""
import sys, json, re
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
from wmtm.journal import resolve_supersedes
from wmtm.recall_bridge import parse_journal
from wmtm import corrections as C, contradiction as M
from wmtm.semparse_sentence import sentences
cl = parse_journal(resolve_supersedes(open("/tmp/m04s_j_real.metta", encoding="utf-8").read().splitlines()))
by = {c.id: c for c in cl}
P = json.load(open("../seeds/pair_values_real.json"))
out = {}
for pid, p in P.items():
    r = {}
    for side in ("old_ids", "new_ids"):
        for i in p[side]:
            c = by.get(i)
            if c is None: r[i] = {"present": False}; continue
            ss = sentences(c.event_note or "")
            r[i] = {"present": True, "side": side[:3], "n_stmt": len(ss),
                    "e07_keyed": sum(1 for s in ss if C.statement(s)),
                    "e07_make_that": sum(1 for s in ss if C.correction_value(s)),
                    "m04_negative": M.polarity(c.event_note) == "negative"}
    ko = set().union(*[M.keys(by[i].event_note) for i in p["old_ids"] if i in by] or [set()])
    kn = set().union(*[M.keys(by[i].event_note) for i in p["new_ids"] if i in by] or [set()])
    r["m04_shared_key"] = bool(ko & kn)
    out[pid] = r
_, log = C.apply(cl)
out["_e07_log_whole_journal"] = len(log)
out["_e07_keyed_stmts_whole_journal"] = sum(1 for c in cl for s in sentences(c.event_note or "") if C.statement(s))
out["_clusters"] = len(cl)
json.dump(out, open("real_trigger_check.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
