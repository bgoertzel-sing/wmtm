"""t-2026-12-10-wmtm-m04-e07-seeded: seeded journal copy.  Seed clusters are inserted right after their real note
(natural C seeds and shaped anchor+follow-up after k; X / SX seeds after note min(k+2,54)).  argv: set(natural|shaped|all) out.metta
Writes out.metta and out.turns.json (turn order: ids).  Text stays in the evidence dir."""
import sys, json, re, datetime
E = "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
J = "/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/copy/journal.metta"
SET, OUT = sys.argv[1], sys.argv[2]
pop = json.load(open(E + "/seeds/population.json")); ids = pop["ids"]
nat = json.load(open(E + "/seeds/seeds.json")); sh = json.load(open(E + "/seeds/seeds_shaped.json"))
after = {}   # real note id -> [(seed_id, text)]
def add(k, sid, text): after.setdefault(ids[k], []).append((sid, text))
if SET in ("natural", "all"):
    for s in nat: add(s["insert_after_k"], "seed-" + s["pair"], s["text"])
if SET in ("shaped", "all"):
    done = set()
    for s in sh:
        if s["k"] not in done:
            add(s["k"], "seed-SA%02d" % s["k"], s["anchor"]); done.add(s["k"])
    for s in sh:   # correction right after the anchor; contradiction two notes later
        add(s["k"] if s["kind"] == "shaped-correction" else min(s["k"] + 2, 54), "seed-" + s["pair"], s["text"])
def esc(t): return t.replace("\\", "\\\\").replace('"', '\\"')
lines = open(J, encoding="utf-8").read().splitlines()
out, cur, turns, n = [], None, [], 0
opened = {}
for ln in lines:
    out.append(ln)
    m = re.match(r";;; BEGIN MemoryCluster (\S+)", ln)
    if m: cur = m.group(1)
    m2 = re.match(r"\(ClusterOpenedAt (\S+) (\S+)\)", ln)
    if m2: opened[m2.group(1)] = m2.group(2)
    m = re.match(r";;; END MemoryCluster (\S+)", ln)
    if m and m.group(1) in ids:
        turns.append(m.group(1))
        base = datetime.datetime.strptime(opened[m.group(1)], "%Y-%m-%dT%H:%M:%SZ")
        for j, (sid, text) in enumerate(after.get(m.group(1), []), 1):
            ts = (base + datetime.timedelta(seconds=j)).strftime("%Y-%m-%dT%H:%M:%SZ")
            out += [";;; BEGIN MemoryCluster %s" % sid, "(MemoryCluster %s)" % sid,
                    "(SchemaVersion %s medium-memory-v1)" % sid, "(ClusterType %s Episode)" % sid,
                    "(ClusterSource %s iter-experience)" % sid, "(ClusterOpenedAt %s %s)" % (sid, ts),
                    "(Contains %s ev-%s)" % (sid, sid), "(ObservedEvent ev-%s)" % sid, "(About %s journal)" % sid,
                    '(EventNote ev-%s "%s")' % (sid, esc(text)), ";;; END MemoryCluster %s" % sid]
            turns.append(sid); n += 1
open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n")
json.dump({"set": SET, "turns": turns, "seeds_inserted": n}, open(OUT + ".turns.json", "w"), indent=1)
print(SET, "turns", len(turns), "seeds", n)
