# stay_ids.py CACHE_DIR <replay args>: fast_replay.py plus an R3 check by item id. Reads only; the read log must equal the d14 one (cmp).
# An item recalled `age` turns ago with age < T must still be in the store at the start and at the end of the agent's next read.
import collections, json, os, runpy, sys
sys.path.insert(0, os.getcwd())
from tools.memgen import replay as rp
T = 3                                   # R3: floor((60 - 30) / 10)
C = 20                                  # control: ages 3..19 may leave, so some losses must be seen there
inner = rp.replay; n = collections.Counter(); lost = []; prev = {}; reads = collections.Counter(); gone = {}; ledger = {}
def replay(recs, plants=None, topic=""):
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    from wmtm.store import WMTMStore
    ev, cf = WMTMStore.evict, WMTMMemory.context_for
    def evict(self, item_id):
        f = sys._getframe(1)
        gone[id(self), item_id] = f"{os.path.basename(f.f_code.co_filename)}:{f.f_code.co_name}"
        return ev(self, item_id)
    def context_for(self, agent, *a, **k):
        o = self.mem[agent].orchestrator if agent in self.mem else None
        start, c0 = (set(o.store._items), o._cycle) if o else (set(), 0)
        out = cf(self, agent, *a, **k)
        o = self.mem[agent].orchestrator
        if o is None: return out
        assert o.store.capacity == 60, o.store.capacity
        end, c1 = set(o.store._items), o._cycle
        for i, rc in prev.get(agent, {}).items():       # held at the end of the previous read, recalled at cycle rc
            for when, ids, now in (("start", start, c0), ("end", end, c0)):   # the read ran at cycle c0; the counter moves at its end
                age = now - rc
                if not 0 <= age < C: continue
                band = "" if age < T else "control "
                n[band + "due at " + when] += 1
                if i not in ids:
                    n[band + "lost at " + when] += 1
                    if age < T: lost.append([agent, reads[agent], i, age, when, gone.get((id(o.store), i), "no evict call seen (capacity victim or reload)")])
        led = ledger.setdefault(agent, {})              # own record: WMTM drops its entries at age T
        led.update({i: v[0] for i, v in o.wm_turnover_recalled.items()})
        for i, rc in led.items():                       # recalled in this very read
            if rc == c0:
                n["due same read"] += 1
                if i not in end:
                    n["lost same read"] += 1
                    lost.append([agent, reads[agent], i, 0, "same read", gone.get((id(o.store), i), "no evict call seen (capacity victim or reload)")])
        n["reads"] += 1; n["cycle step %d" % (c1 - c0)] += 1
        prev[agent] = {i: rc for i, rc in led.items() if i in end and 0 <= c1 - rc < C}
        reads[agent] += 1
        return out
    WMTMStore.evict, WMTMMemory.context_for = evict, context_for
    return inner(recs, plants, topic)
rp.replay = replay
out = sys.argv[sys.argv.index("--out") + 1]
s = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fast_replay.py")
sys.argv = [s] + sys.argv[1:]
runpy.run_path(s, run_name="__main__")
json.dump({"counts": dict(n), "lost": lost}, open(out + ".stay.json", "w"))
print("STAYIDS", dict(n), "by path", dict(collections.Counter((x[4], x[5]) for x in lost)))
