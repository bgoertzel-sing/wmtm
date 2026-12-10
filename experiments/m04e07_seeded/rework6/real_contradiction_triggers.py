"""rework 6 (review 5 #1): would M-04 / E-07 fire on the located real contradiction pairs? Text-free output."""
import sys, json
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
from wmtm.journal import resolve_supersedes
from wmtm.recall_bridge import parse_journal
from wmtm import corrections as C, contradiction as M
from wmtm.semparse_sentence import sentences
cl = parse_journal(resolve_supersedes(open("/tmp/m04s_j_real.metta", encoding="utf-8").read().splitlines()))
by = {c.id: c for c in cl}
P = json.load(open("real_contradiction_pairs.json"))["located"]
def f(i):
    t = by[i].event_note or ""; ss = sentences(t)
    return {"n_stmt": len(ss), "e07_keyed": sum(1 for s in ss if C.statement(s)),
            "e07_make_that": sum(1 for s in ss if C.correction_value(s)), "m04_pol": M.polarity(t), "keys": M.keys(t)}
rows = []
for p in P:
    n = f(p["new"]); os_ = [f(o) for o in p["old"]]
    rows.append({"new": p["new"], "old": p["old"], "how": p["how"],
                 "e07_keyed_new": n["e07_keyed"], "e07_make_that_new": n["e07_make_that"],
                 "e07_keyed_old": sum(o["e07_keyed"] for o in os_),
                 "m04_pol_new": n["m04_pol"], "m04_pol_old": [o["m04_pol"] for o in os_],
                 "m04_shared_key": bool(set(n["keys"]) & set().union(*[set(o["keys"]) for o in os_])),
                 "m04_opposite": any(o["m04_pol"] != n["m04_pol"] for o in os_) and bool(set(n["keys"]) & set().union(*[set(o["keys"]) for o in os_]))})
summ = {"pairs": len(rows), "e07_could_fire": sum(1 for r in rows if r["e07_keyed_new"] and r["e07_keyed_old"] or r["e07_make_that_new"]),
        "m04_shared_key": sum(r["m04_shared_key"] for r in rows), "m04_opposite_polarity_shared_key": sum(r["m04_opposite"] for r in rows),
        "m04_new_negative": sum(r["m04_pol_new"] == "negative" for r in rows)}
json.dump({"summary": summ, "rows": rows}, open("real_contradiction_triggers.json", "w"), indent=1)
print(summ)
