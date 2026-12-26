# Runs the UNCHANGED tools/memgen/replay.py main() and records STI after each context_for in <--out>.sti.json.
# Only reads item values (no clock call), so the read log should equal an unwrapped one: check with cmp before trusting it.
import json, math, os, sys
sys.path.insert(0, os.getcwd())
from tools.memgen import replay as rp
rows, places, orig = [], [], rp.replay
def replay(recs, plants=None, topic=""):
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory      # after main() set the paths and the clock
    cf = WMTMMemory.context_for
    def context_for(self, agent, *a, **k):
        out = cf(self, agent, *a, **k)
        orch = self.mem[agent].orchestrator
        v = [float(x) for it in (orch.store._items.values() if orch else ())
             for x in (it.attention.sti, it.attention.ati, it.attention.lti, it.utility)]
        rows.append([agent, max(v[0::4], default=0.0), all(map(math.isfinite, v))])
        if orch:      # planted items: [agent, read no., record, turns since recall, recall rank, place in the display order, items in stay]
            stay = list((orch.context_rel or {}).get("stay") or [])
            rec = getattr(orch, "wm_turnover_recalled", {})
            for pl in {q["item"]: q for q in (plants or [])}.values():
                for i, it in orch.store._items.items():
                    if pl["code"] in it.content and i in rec:
                        places.append([agent, sum(r[0] == agent for r in rows) - 1, pl["item"], orch._cycle - rec[i][0], rec[i][1],
                                       stay.index(i) if i in stay else None, len(stay)])
        return out
    WMTMMemory.context_for = context_for
    return orig(recs, plants, topic)
rp.replay = replay
rp.main()
out = sys.argv[sys.argv.index("--out") + 1]
json.dump({"reads": len(rows), "max_sti": max((r[1] for r in rows), default=None), "finite": all(r[2] for r in rows),
           "places": places,
           "ok": bool(rows) and all(r[2] and r[1] <= 600 for r in rows)}, open(out + ".sti.json", "w"))
