"""rework 6 (review 5 #2): old_proved = ANY derived assertion carrying the pair's old value, regardless of derived_from.
Sources checked per run: (a) final store items with source_type derived (content), (b) every admitted/asked reasoner
result goal in admit.json (goal + proof), (c) journal DerivedBelief/BeliefContent atoms. Output: ids/counts/booleans only."""
import json, glob, re, sys
def _rx(vals): return re.compile(r"(?<![\w./:])(?:%s)(?![\w/:]|\.\d)" % "|".join(re.escape(v) for v in vals), re.I)
SE = "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
out = {}
for f in sorted(glob.glob("real_*_[12].json") + glob.glob("v2_*_[12].json")):
    d = json.load(open(f)); D = d["dir"]
    P = json.load(open(SE + "/seeds/" + ("pair_values_real.json" if f.startswith("real") else "pair_values.json")))
    s = json.load(open(D + "/_wmtm_state.json"))
    der = [v for v in s["store"]["items"].values() if v.get("source_type") == "derived"]
    try: adm = json.load(open(D + "/_wmtm_shadow/pc_shadow/admit.json")).get("results") or []
    except Exception: adm = []
    jl = [l for l in open(D + "/_journal/journal.metta", encoding="utf-8") if l.startswith("(BeliefContent") or l.startswith("(DerivedBelief")]
    res = {}
    for pid, pv in P.items():
        if pid not in d["probes"]: continue
        oldv = list(pv["old"])
        cp = None if pv["set"] == "real" else (("C%02d" if pv["set"] == "natural" else "SC%02d") % pv["k"])
        if "contradiction" in pv["kind"] and cp in P: oldv += [v for v in P[cp]["new"] if v not in pv["new"]]
        ro = _rx(oldv)
        res[pid] = {"store_derived_old": sum(1 for v in der if ro.search(v.get("content") or "")),
                    "reasoner_results_old": sum(1 for r in adm if ro.search((r.get("goal") or "") + " " + (r.get("proof") or ""))),
                    "journal_belief_old": sum(1 for l in jl if ro.search(l))}
        res[pid]["old_proved_any"] = any(res[pid].values())
    out[f] = {"n_store_derived": len(der), "n_reasoner_results": len(adm), "n_journal_belief_lines": len(jl),
              "pairs_old_proved_any": sum(r["old_proved_any"] for r in res.values()), "n_pairs": len(res), "per_pair": res}
json.dump(out, open("old_proved_any.json", "w"), indent=1)
for f, v in out.items(): print(f, {k: v[k] for k in v if k != "per_pair"}, [p for p, r in v["per_pair"].items() if r["old_proved_any"]][:12])
