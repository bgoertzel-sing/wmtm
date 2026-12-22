"""G1b calibration (t-2026-12-22-omega-collapse-g1b-sensor-redesign): applies g1b_sensors.CALIBRATION_RULE to D2g only.
Usage: g1b_calibrate.py OUT_JSON SNAP_JSONL... (g1b_replay outputs). It refuses any input whose run is not D2g_*.
"""
import importlib.util as u
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # wmtm package of this checkout

_s = u.spec_from_file_location("g1b_sensors", Path(__file__).resolve().parent / "g1b_sensors.py")
m = u.module_from_spec(_s); _s.loader.exec_module(m)


def load(path):
    content, rows = {}, []
    for l in open(path):
        r = json.loads(l)
        if "item" in r:
            content[r["item"]] = r["content"]
        else:
            assert r["run"].startswith("D2g_"), f"calibration is D2g-only, got {r['run']}"
            rows.append(r)
    return content, rows


def snaps(r, content, cache):
    out = []
    for iid, sti, lti, ac in r["snap"]:
        key = (iid, ac)
        if key not in cache:
            cache[key] = m.Snap.make(iid, content[iid], 0.0, lti, ac)
        s = cache[key]
        out.append(m.Snap(s.iid, s.content, sti, lti, ac, s.rnd, s.speaker, s.text, s.toks))
    return out


def main(out, paths):
    reads = []
    for p in paths:
        content, rows = load(p)
        cache = {}
        reads += [(snaps(r, content, cache), r["agent"], r["cycle"], r["run"]) for r in rows]
    fn = {"novelty": lambda S, a, c, k, t: m.novelty(S, c, k, t),
          "relatedness": lambda S, a, c, k, t: m.relatedness(S, a, c, k, t),
          "uptake": lambda S, a, c, k, t: m.uptake(S, a, c, k, t),
          "closure": lambda S, a, c, k, t: m.closure(S, c, k, t)}
    res = {"rule": m.CALIBRATION_RULE, "runs": sorted({x[3] for x in reads}), "n_reads": len(reads), "grid": {}, "chosen": {}}
    for need, f in fn.items():
        g = {}
        for k in m.GRID_K:
            for t in m.GRID_THETA:
                g[f"{k}|{t}"] = sum(f(S, a, c, k, t) for S, a, c, _ in reads) / len(reads)
        res["grid"][need] = {key: round(v, 4) for key, v in g.items()}
        best = min(((abs(v - 0.5), int(key.split("|")[0]), float(key.split("|")[1])) for key, v in g.items()))
        k, t = best[1], best[2]
        mean = g[f"{k}|{t}"]
        res["chosen"][need] = {"K": k, "THETA": t, "mean_deficit": round(mean, 4), "in_band": 0.2 < mean < 0.8}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res["chosen"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
