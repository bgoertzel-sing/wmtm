"""tools/t3_agenda_compare.py - A3/A4 numbers from t3_agenda_replay.py flag-on outputs.

Usage: python3 tools/t3_agenda_compare.py <on.json> [<on.json> ...]
Credited item: got a boost > 0 at round r (its first boost).  Matched uncredited items: same speaker, same
type, in the agenda by round r and present in the store at r, never boosted.  Compares STI at r+5 (0 if
evicted) and rounds survived after r (until eviction or the last round).
"""
import json, math, statistics, sys


def compare(d):
    last = d["rounds"]
    first = {}
    for e in d["events"]:
        for k in e["boosted"]:
            key = e["speaker"] + "/" + k.split(":", 1)[1]
            first.setdefault(key, e["round"])
    rows = []
    for key, r in sorted(first.items()):
        sp, typ = key.split("/")[0], d["types"][key]
        if r + 5 > last:
            continue
        pool = [k for k, t in d["types"].items() if t == typ and k.split("/")[0] == sp and k not in first
                and d["born"].get(k, 10**9) <= r and str(r) in d["sti"].get(k, {}) and d["sti"][k][str(r)] > 0]
        if not pool:
            continue

        def at(k, rr):
            return d["sti"].get(k, {}).get(str(rr), 0.0)

        def life(k):
            g = d["gone"].get(k)
            return (g if g is not None else last) - r
        rows.append({"item": key, "round": r, "sti_c": at(key, r + 5), "sti_u": statistics.mean(at(k, r + 5) for k in pool),
                     "life_c": life(key), "life_u": statistics.mean(life(k) for k in pool), "n_pool": len(pool)})
    allv = [v for s in d["sti"].values() for v in s.values()]
    return rows, max(allv) if allv else 0.0, all(math.isfinite(x) for x in allv)


def main(paths):
    for p in paths:
        d = json.load(open(p))
        rows, mx, fin = compare(d)
        n = len(rows)
        if not n:
            print(json.dumps({"run": d["run"], "pairs": 0}))
            continue
        out = {"run": d["run"], "pairs": n,
               "sti_r5_credited_mean": round(statistics.mean(r["sti_c"] for r in rows), 4),
               "sti_r5_uncredited_mean": round(statistics.mean(r["sti_u"] for r in rows), 4),
               "sti_r5_credited_higher": sum(r["sti_c"] > r["sti_u"] for r in rows),
               "life_credited_mean": round(statistics.mean(r["life_c"] for r in rows), 2),
               "life_uncredited_mean": round(statistics.mean(r["life_u"] for r in rows), 2),
               "life_credited_longer": sum(r["life_c"] > r["life_u"] for r in rows),
               "sti_max": round(mx, 4), "sti_all_finite": fin,
               "paid": sum(e["amount"] > 0 for e in d["events"]), "missed": sum(e["amount"] == 0 for e in d["events"])}
        print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
