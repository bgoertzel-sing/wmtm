"""Step 1/3/5 counts with the committed rule v3 (people_rule.classify_v3). Writes ids, classes, hashes and counts only.
Read-only inputs: WP1 freeze, session archive (*.zst), agent sqlite transcript_events, request store (sender ids).
Usage: python3 count_people.py <out_dir> [--draw validation_draw.json] [--wp1-filter filter_counts.json]"""
import json, glob, collections, subprocess, os, re, sys, sqlite3, hashlib, datetime, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_rule as R
E = "/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze"
S = "/home/openclaw/.openclaw/agents/protocosmo2/sessions"
D = "/home/openclaw/.openclaw/agents/protocosmo2/agent/openclaw-agent.sqlite"
IC = "/home/openclaw/.openclaw/protocosmo2-canary-state/iter-channel"
H = re.compile(r"\[message_id=(\d+) user_id=(\d+) sender_is_bot=(true|false)")

def text_of(c):
    return c if isinstance(c, str) else "".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))

REQS = []
def sources():
    src = {}
    for s in ("completed", "late_pending", "quarantine"):
        for f in glob.glob(f"{IC}/{s}/*.json"):
            try: d0 = json.load(open(f)); x = d0.get("source") or {}
            except Exception: continue
            if x.get("message_id"): REQS.append((int(x["chat_id"]), int(x["message_id"]), d0.get("prompt", "")))
            if x.get("message_id"): src[(int(x["chat_id"]), int(x["message_id"]))] = {"user_id": x.get("user_id"), "sender_is_bot": None}
    return src

def archive_turns(bad):
    for fn in sorted(os.listdir(S)):
        p = os.path.join(S, fn)
        try:
            raw = subprocess.run(["zstd", "-dc", p], capture_output=True, timeout=60).stdout if fn.endswith(".zst") else open(p, "rb").read()
        except Exception: bad["archive_unreadable_files"] += 1; continue
        for ln, l in enumerate(raw.decode("utf-8", "replace").splitlines()):
            try: d = json.loads(l)
            except Exception: bad["archive_bad_json_lines"] += 1; continue
            m = d.get("message") or {}
            if m.get("role") == "user": yield ("archive", fn, ln, (d.get("timestamp") or "")[:19], text_of(m.get("content")))

def sqlite_turns(bad):
    db = sqlite3.connect(f"file:{D}?mode=ro", uri=True)
    rows = list(db.execute("select session_id,seq,created_at,event_json,event_zstd,event_utf8_bytes from transcript_events order by rowid"))
    out = subprocess.run(["zstd", "-dc"], input=b"".join(r[4] for r in rows if r[3] is None), capture_output=True).stdout
    pos = 0
    for sid, seq, ca, ej, ez, n in rows:
        if ej is None: ej = out[pos:pos + n].decode("utf-8", "replace"); pos += n
        try: d = json.loads(ej)
        except Exception: bad["sqlite_bad_json"] += 1; continue
        m = d.get("message") or {}
        if m.get("role") == "user":
            ts = datetime.datetime.utcfromtimestamp(ca / 1000 if ca > 1e11 else ca).isoformat()[:19]
            yield ("sqlite", sid, seq, ts, text_of(m.get("content")))
    bad["sqlite_decoded_bytes_match"] = int(pos == len(out)); bad["sqlite_events"] = len(rows)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--draw"); ap.add_argument("--wp1-filter"); o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True); src = sources(); bad = collections.Counter()
    known = {k for k, v in src.items() if v["user_id"]}
    # bot ids: every user_id that any Telegram context header marks sender_is_bot=true (collected over all sources first)
    bots = set(); turns = []
    for t in list(archive_turns(bad)) + list(sqlite_turns(bad)):
        for _, uid, b in H.findall(t[4]):
            if b == "true": bots.add(int(uid))
        turns.append(t)
    bots = frozenset(bots)
    src = R.attribute_sources(src, bots); RIDX = R.request_index(REQS, src, bots)
    known = {k for k, v in src.items() if v["user_id"]}
    # 1) frozen 1,440
    fz, seen = [], set()
    for f in sorted(glob.glob(f"{E}/s-*/messages.jsonl")):
        st = f.split("/")[-2]
        for l in open(f):
            r = json.loads(l)
            lines = subprocess.run(["zstd", "-dc", os.path.join(S, r["session_file"])], capture_output=True).stdout.decode("utf-8", "replace").splitlines()
            t = text_of(json.loads(lines[r["line"]])["message"]["content"])
            fz.append(dict(stretch=st, i=r["i"], record_id=r["record_id"], cls=R.classify_v3(t, src, bots, seen, RIDX),
                           person_msgs=[[c, m] for c, m, u in R.person_lines_v3(t, src, bots, RIDX)],
                           sha16_current=hashlib.sha256(R.current_message(t).encode()).hexdigest()[:16]))
    json.dump(fz, open(f"{o.out}/frozen_1440_classes.json", "w"), indent=0)
    key = {(x["stretch"], x["i"]): x["cls"] for x in fz}
    summ = {"frozen_1440": dict(collections.Counter(x["cls"] for x in fz))}
    if o.wp1_filter:
        kept = json.load(open(o.wp1_filter))["kept"]; summ["kept_1108"] = dict(collections.Counter(key[(k["stretch"], k["i"])] for k in kept)); summ["kept_n"] = len(kept)
    if o.draw:
        dr = json.load(open(o.draw))["drawn"]; summ["judge40"] = dict(collections.Counter(key[(k["stretch"], k["i"])] for k in dr)); summ["judge40_n"] = len(dr)
    pop = [json.loads(l) for l in open(f"{E}/labels/population.jsonl")]
    for kind in ("A", "B"):
        P = [p for p in pop if p["kind"] == kind]
        summ[f"labels_{kind}_all"] = dict(collections.Counter(key[(p["stretch"], p["turn"])] for p in P))
        summ[f"labels_{kind}_turn_ge_70"] = dict(collections.Counter(key[(p["stretch"], p["turn"])] for p in P if p["turn"] >= 70))
    # 3) all turns, archive + sqlite; dedup person messages by (chat,msg), dated by first appearance
    seen2, first, cls = set(), {}, collections.Counter()
    for srcname, a, b, ts, t in turns:
        k = R.classify_v3(t, src, bots, seen2, RIDX); cls[(srcname, k)] += 1
        for c, m, u in R.person_lines_v3(t, src, bots, RIDX):
            if (c, m) not in first or ts < first[(c, m)][0]: first[(c, m)] = (ts, srcname, u)
    # person numbers by first appearance in the transcripts (stable, date-ordered); senders never found go last
    fs = {}
    for (c, m), (ts, s_, u) in first.items(): fs[u] = min(fs.get(u, ts), ts)
    users = sorted({v["user_id"] for v in src.values() if v["user_id"]}, key=lambda u: (fs.get(u, "9999"), u))
    pnum = {u: f"person {i + 1}" for i, u in enumerate(users)}
    chats = {c: f"chat {chr(65 + i)} ({'group' if c < 0 else 'direct'})" for i, c in enumerate(sorted({c for c, m in src}))}
    per_day = collections.Counter((ts[:10], s, chats.get(c, "chat ?"), pnum.get(u, "person ?")) for (c, m), (ts, s, u) in first.items())
    summ["all_turns_by_source_class"] = {f"{s}:{k}": v for (s, k), v in sorted(cls.items())}
    summ["people_messages_unique"] = len(first)
    summ["people_per_day"] = [dict(day=d, source=s, chat=ch, person=p, n=n) for (d, s, ch, p), n in sorted(per_day.items())]
    summ["frozen_stretch_people"] = sorted({tuple(pm) for x in fz for pm in x["person_msgs"]}).__len__()
    summ["request_store"] = dict(requests_with_source=len(src), with_person_sender=len(known), found_in_transcripts=len(known & set(first)),
                                 not_found=dict(collections.Counter(f"{pnum[src[k]['user_id']]}, {chats[k[0]]}" for k in known - set(first))))
    summ["bot_ids_n"] = len(bots); summ["read_problems"] = dict(bad); summ["rule"] = "people_rule.classify_v3"
    json.dump(summ, open(f"{o.out}/counts.json", "w"), indent=1); print(json.dumps(summ, indent=1))

if __name__ == "__main__": main()
