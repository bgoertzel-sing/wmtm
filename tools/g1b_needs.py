"""G1b: recompute the five needs with g1b_sensors (committed CONST) from g1b_replay snapshot rows
(t-2026-12-22-omega-collapse-g1b-sensor-redesign). It writes rows in g1_replay's format (snapshots dropped, needs
replaced), so the unchanged tools/g1_analyze.py scores them with the same map and pass marks.
Usage: g1b_needs.py SNAP_JSONL OUT_JSONL
"""
import importlib.util as u
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # wmtm package of this checkout
_s = u.spec_from_file_location("g1b_calibrate", Path(__file__).resolve().parent / "g1b_calibrate.py")
cal = u.module_from_spec(_s); _s.loader.exec_module(cal)
m = cal.m


def main(src, dst):
    assert all(m.CONST[n] for n in ("novelty", "relatedness", "uptake", "closure")), "CONST not set: calibrate first"
    content, cache, n = {}, {}, 0
    with open(dst, "w") as fo:
        for l in open(src):
            r = json.loads(l)
            if "item" in r:
                content[r["item"]] = r["content"]
                continue
            S = cal.snaps(r, content, cache)
            needs = m.all_needs(S, r["agent"], r["cycle"])
            assert len(S) == r["n_items"] and all(0.0 <= v <= 1.0 for v in needs.values()), (r["turn"], r["phase"])
            r["g1_needs"], r["needs"] = r["needs"], needs
            del r["snap"], r["gain"]
            fo.write(json.dumps(r) + "\n"); n += 1
    print(json.dumps({"src": Path(src).name, "rows": n, "const": m.CONST}))


if __name__ == "__main__":
    main(*sys.argv[1:3])
