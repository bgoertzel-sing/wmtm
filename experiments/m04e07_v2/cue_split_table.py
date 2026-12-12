"""t-2026-12-12-wmtm-m04-e07-v2: per real cue sentence (id, split, recognised, slot) -- ids and booleans only."""
import sys, json, collections
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04v2/wt")
from wmtm import corrections_v2 as C2
N = "/srv/hive-evidence/t-2026-12-12-wmtm-m04-e07-v2/obs"
d = json.load(open(N + "/real_cues_text.json"))
rows = []
for r in d["rows"]:
    c = C2.cue(r["text"] or "")
    sl = (C2.slot(c["new"] or "") or C2.slot(c["old"] or "")) if c else None
    rows.append({"id": r["id"], "si": r["si"], "sha12": r["sha12"], "split": r["split"], "cue": c["kind"] if c else None,
                 "old_given": bool(c and c.get("old")), "slot": sl})
cnt = collections.Counter((x["split"], x["cue"] is not None, x["slot"] is not None) for x in rows)
json.dump({"seed": d["seed"], "rows": rows, "counts": {"%s|cue=%s|slot=%s" % k: v for k, v in sorted(cnt.items())}},
          open(N + "/cue_split_table.json", "w"), indent=1)
print(sorted(cnt.items()))
