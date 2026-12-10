"""rework 6 (review 5 #1): locate the OLD note of each explicit real contradiction (CONTRADICTS/SUPERSEDES <ref>).
ref forms: explicit ep-note id; or 'HH:MM' (same local day, America/Vancouver) matched to a cluster whose note starts
with that time or whose id timestamp (UTC) converts to it. Text-free output."""
import sys, json, re, datetime, zoneinfo
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
from wmtm.journal import resolve_supersedes
from wmtm.recall_bridge import parse_journal
cl = parse_journal(resolve_supersedes(open("/tmp/m04s_j_real.metta", encoding="utf-8").read().splitlines()))
by = {c.id: c for c in cl}; TZ = zoneinfo.ZoneInfo("America/Vancouver")
def loc(i):
    m = re.match(r"ep-note-(\d{8}T\d{6})Z", i)
    if not m: return None
    return datetime.datetime.strptime(m.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=datetime.timezone.utc).astimezone(TZ)
idx = {}
for c in cl:
    t = loc(c.id)
    if t: idx.setdefault((t.date(), t.strftime("%H:%M")), []).append(c.id)
    m = re.match(r"\s*(?:\w{3}\d{1,2}\s+)?(\d{1,2}:\d{2})\b", c.event_note or "")
    if t and m: idx.setdefault((t.date(), m.group(1).zfill(5)), []).append(c.id)
RX = re.compile(r"CONTRADICTS?\b([^.]{0,160})", re.I)
pairs, unloc = [], []
for c in cl:
    for m in RX.finditer(c.event_note or ""):
        ref = m.group(1); olds = re.findall(r"ep-note-\d{8}T\d{6}Z", ref)
        how = "explicit_id"
        if not olds:
            t = loc(c.id); hm = re.findall(r"\b(\d{1,2}:\d{2})\b", ref)
            if t and hm:
                for h in hm:
                    for d in (t.date(), t.date() - datetime.timedelta(days=1)):
                        olds += idx.get((d, h.zfill(5)), [])
                how = "time_ref"
        olds = sorted(set(o for o in olds if o in by and o != c.id))
        (pairs if olds else unloc).append({"new": c.id, "old": olds, "how": how})
json.dump({"n_contradicts_mentions": len(pairs) + len(unloc), "located": pairs, "unlocated_n": len(unloc),
           "unlocated_new_ids": sorted(set(x["new"] for x in unloc))}, open("real_contradiction_pairs.json", "w"), indent=1)
print(len(pairs), len(unloc)); [print(p) for p in pairs]
