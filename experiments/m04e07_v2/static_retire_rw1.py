"""t-2026-12-12-wmtm-m04-e07-v2: static (no reasoner) retirements of E-07 v2 and value supersession on the full seeded
journal; split by retiring cluster: natural seed / shaped seed / real cue (fit|heldout) / other real. ids+counts only."""
import sys, json, collections
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04v2/wt")
from wmtm.recall_bridge import parse_journal
from wmtm import api, corrections_v2 as C2, supersession as S
N = "/srv/hive-evidence/t-2026-12-12-wmtm-m04-e07-v2/obs"
SPLIT = {r["id"]: r["split"] for r in json.load(open(N + "/real_cues_text.json"))["rows"]}
cl = parse_journal(api.resolve_supersedes(open("/tmp/m04s_j_all.metta", encoding="utf-8", errors="replace").read().splitlines(True)))
def grp(b):
    if b is None: return "none"
    if b.startswith("seed-S"): return "shaped"
    if b.startswith("seed-"): return "natural"
    return "realcue_" + SPLIT[b] if b in SPLIT else "real_other"
out = {}
for name, mod in (("e07v2", C2), ("sup", S)):
    _, log = mod._apply(cl)
    rows = [{"retired": r["cluster"], "stmt": r["stmt"], "by": r["by_cluster"], "reason": r["reason"], "group": grp(r["by_cluster"])} for r in log]
    out[name] = {"rows": rows, "counts": dict(collections.Counter((x["group"], x["reason"]) for x in rows).most_common())}
    out[name]["counts"] = {"%s|%s" % k: v for k, v in collections.Counter((x["group"], x["reason"]) for x in rows).items()}
    print(name, out[name]["counts"])
json.dump(out, open(N + "/rw1/static_retire_rw1.json", "w"), indent=1)
