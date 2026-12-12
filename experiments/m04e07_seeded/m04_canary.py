
"""t-2026-12-10-wmtm-m04-e07-seeded rev2: M-04 reachability canary through orchestrator._admit_derived (the only
place M-04 acts at 27d54df).  For every seeded contradiction pair: resident = the old statement as a recalled item;
candidates = (a) the new seed text as a derived belief, (b) "unlikely: <old text>" as a derived belief (known answer:
must be refused/evict).  Output: pair ids, content sha12, actions and counts only (no text)."""
import sys, os, json, hashlib
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
os.environ["WMTM_CONTRADICTION_RESOLUTION"] = "1"
from wmtm.candidate import InferenceCandidate
from wmtm.orchestrator import WMTMOrchestrator
from wmtm.store import WMTMStore
E = "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
P = json.load(open(E + "/seeds/pair_values.json"))
nat = {"seed-" + s["pair"]: s["text"] for s in json.load(open(E + "/seeds/seeds.json"))}
sh = json.load(open(E + "/seeds/seeds_shaped.json"))
txt = dict(nat); txt.update({"seed-" + s["pair"]: s["text"] for s in sh})
for s in sh: txt["seed-SA%02d" % s["k"]] = s["anchor"]
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
from wmtm.recall_bridge import parse_journal
from wmtm.journal import resolve_supersedes
POP = json.load(open(E + "/seeds/population.json"))["ids"]
_jc = {c.id: (c.event_note or "") for c in parse_journal(resolve_supersedes(open("/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/copy/journal.metta", encoding="utf-8").read().splitlines()))}
h = lambda t: hashlib.sha256(t.encode()).hexdigest()[:12]
def cand(t, c, neg=False):
    return InferenceCandidate(content=t, confidence=c, derived_from=["src"], inference_type="pc_deduction", initial_sti=5.0,
                              provenance={"reasoner": "pettachainer", "stv": [0.9, c], "polarity": "negative" if neg else "positive"})
out = {}
for pid, pv in sorted(P.items()):
    if "contradiction" not in pv["kind"]: continue
    old_id = "seed-SA%02d" % pv["k"] if pv["set"] != "natural" else None
    old = txt.get(old_id) if old_id else _jc.get(POP[pv["k"]])
    new = txt.get("seed-" + pid)
    if old is None or new is None: out[pid] = {"skip": "no old/new text in evidence"}; continue
    r = {}
    for name, c in (("new_seed_as_derived", cand(new, 0.9)), ("unlikely_old_canary", cand("unlikely: " + old, 0.9, True))):
        o = WMTMOrchestrator(WMTMStore(capacity=50))
        o.store.admit(item_id="res-" + pid, content=old, source_type="recalled", derived_from=[], initial_sti=5.0, provenance=None)
        adm = o._admit_derived([c])
        act = {i.id for i in o.store.get_active_set()}
        r[name] = {"cand_sha12": h(c.content), "admitted": len(adm), "resident_kept": ("res-" + pid) in act,
                   "contradiction_n": dict(o.contradiction_n)}
    out[pid] = dict(r, old_sha12=h(old), new_sha12=h(new))
json.dump(out, open(E + "/obs/m04_canary.json", "w"), indent=1)
fire = sum(1 for v in out.values() if v.get("unlikely_old_canary", {}).get("contradiction_n"))
seedfire = sum(1 for v in out.values() if v.get("new_seed_as_derived", {}).get("contradiction_n"))
print("pairs", len(out), "canary_fired", fire, "seed_text_fired", seedfire, "skipped", sum("skip" in v for v in out.values()))
