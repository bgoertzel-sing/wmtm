"""STEP 2 upper bound, a measuring aid and NOT a design: D10 with perfect recall at the callback. At the first read that has heard the
callback (t1) the planted item is put first in recall_cues' result (score 1.0, by keyword); same length, so the recall budget, the 60-item cap
and the shown lines are the normal ones. No help at t2. Usage: oracle_replay.py REF_LOG CACHE_DIR <replay args>."""
import collections, json, os, runpy, sys
sys.path.insert(0, os.getcwd())
from tools.memgen import replay as rp
ref = json.load(open(sys.argv[1])); out = sys.argv[sys.argv.index("--out") + 1]
by = collections.defaultdict(list)
for r in sorted(ref["reads"], key=lambda r: r["turn"]): by[r["agent"]].append(r)
orig = rp.replay
def replay(recs, plants=None, topic=""):
    import wmtm.recall_bridge as rb
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    P = collections.defaultdict(list)
    for p in plants:
        k = next(j for j, r in enumerate(by[p["agent"]]) if p["callback"] in r["heard"])
        P[p["agent"], k].append(p)
    cur = [None, -1]; cnt = collections.Counter(); ev = []
    cf = WMTMMemory.context_for
    def context_for(self, agent, *a, **kw):
        cur[:] = [agent, cnt[agent]]; cnt[agent] += 1
        return cf(self, agent, *a, **kw)
    WMTMMemory.context_for = context_for
    f = rb.RecallBridge.recall_cues
    def recall_cues(self, cues, store, top_k, *a, **kw):
        res = f(self, cues, store, top_k, *a, **kw); front = []
        for p in P.get(tuple(cur), []):
            cl = next((c for c in self._clusters if p["code"] in (c.event_note or c.text or "")), None)
            ev.append(dict(p, read=cur[1], in_ltm=cl is not None, top_k=top_k))
            if cl is not None:
                front.append(rb.RecallCandidate(cluster_id=cl.id, content=cl.event_note or cl.text, score=1.0, source_cluster=cl.id, about_tags=cl.about_tags))
        ids = {c.cluster_id for c in front}
        return (front + [c for c in res if c.cluster_id not in ids])[:top_k]
    rb.RecallBridge.recall_cues = recall_cues
    r = orig(recs, plants, topic)
    json.dump(ev, open(out + ".oracle.json", "w"))
    return r
rp.replay = replay
fast = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fast_replay.py")
sys.argv = [fast] + sys.argv[2:]
runpy.run_path(fast, run_name="__main__")
