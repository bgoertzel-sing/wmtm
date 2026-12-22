"""G1c structural check, per-run record and resting values. It computes no gate row (g1_analyze.py does that).
Usage: g1c_check.py struct SNAP_JSONL G1B_NEEDS_JSONL [MAX_ROUND]     exit 1 on any failure
       g1c_check.py record OUT.json G1C_DIR G1B_DIR TRANSCRIPTS_DIR   ids, counts, sha256, flags, resting values
"""
import hashlib
import json
import sys
from pathlib import Path

NEEDS = ["novelty", "relatedness", "uptake", "closure", "coverage"]
KEY = ("run", "agent", "cycle", "phase", "round", "turn", "kind")


def rows(p):
    return [r for r in map(json.loads, open(p)) if "phase" in r]


def struct(snap, base, max_round=10**9):
    """Same reads (run, agent, cycle, phase, round, turn, kind) in the same order as G1b; stores filled and bounded."""
    s, b = rows(snap), [r for r in rows(base) if r["round"] <= int(max_round)]
    fl = json.loads(Path(snap + ".flags.json").read_text())
    c = {"rows": len(s), "rows_g1b": len(b), "same_keys": [[r[k] for k in KEY] for r in s] == [[r[k] for k in KEY] for r in b],
         "empty_snaps": sum(not r["snap"] for r in s), "empty_g1b": sum(r["n_items"] == 0 for r in b),
         "max_items": max(r["n_items"] for r in s), "unparsed_items_last_row": s[-1]["n_items"] - s[-1]["n_parsed"],
         "finite_sti": all(abs(x[1]) < 1e4 for r in s for x in r["snap"]), "wm_turnover_reads": fl["wm_turnover_reads"]}
    ok = c["same_keys"] and c["empty_snaps"] == c["empty_g1b"] and c["max_items"] <= 60 and c["finite_sti"] \
        and list(c["wm_turnover_reads"]) == ["True"]
    print(json.dumps(c)); print("STRUCT", "PASS" if ok else "FAIL")
    return ok


def info(p):
    b = Path(p).read_bytes()
    return {"file": Path(p).name, "lines": b.count(b"\n"), "sha256": hashlib.sha256(b).hexdigest()}


def rest(rs):
    return {n: round(sum(r["needs"][n] for r in rs) / len(rs), 4) for n in NEEDS}


def record(out, d, d0, tdir):
    res, pool = {}, {"g1c": [], "g1b": []}
    for run in ["R_s0", "R_s1", "D2g_s0", "D2g_s1"]:
        new, old = rows(f"{d}/needs_{run}.jsonl"), rows(f"{d0}/needs_{run}.jsonl")
        res[run] = {"agents": sorted({r["agent"] for r in new}), "reads": len(new),
                    "transcript_sha256": hashlib.sha256(Path(f"{tdir}/{run}/transcript.jsonl").read_bytes()).hexdigest(),
                    "snap": info(f"{d}/snap_{run}.jsonl"), "needs": info(f"{d}/needs_{run}.jsonl"),
                    "flags": json.loads(Path(f"{d}/snap_{run}.jsonl.flags.json").read_text()),
                    "resting_g1c": rest(new), "resting_g1b": rest(old)}
        if run.startswith("D2g"):
            pool["g1c"] += new; pool["g1b"] += old
    res["D2g_pooled_resting"] = {k: rest(v) for k, v in pool.items()}
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res["D2g_pooled_resting"]))


if __name__ == "__main__":
    if sys.argv[1] == "struct":
        sys.exit(0 if struct(*sys.argv[2:]) else 1)
    record(*sys.argv[2:])
