"""t-2026-12-23-selfpln-redraw-cases, Do 1 (cos note: no draw; take all 54 messages from people, in time order).
Fixed BEFORE any case is read. Reuses the merged people rule v3.2 (people/people_rule.py) and the audit's
readers (people/count_people.py). Writes ids, hashes, dates and counts only; never text.

Population: every (chat, msg) that person_lines_v3 attributes to a non-bot sender in any user turn of the
session archive (*.zst) or the agent sqlite transcript_events; each message at its FIRST appearance (earliest ts).
Order: by first-appearance timestamp, ties by (chat, msg).
Technical exclusions, fixed now, applied without reading:
  X1 no body text left once wrapper/machine blocks are removed (the cited line's body is empty);
  X2 no WMTM note existed yet at the message time (checked in Do 3 against the note store; listed, not silently dropped).
No seed: nothing is sampled. Usage: python3 needed/people54/list_cases.py results/needed/people54"""
import sys, os, json, hashlib, collections, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "people"))
import count_people as C, people_rule as R

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); o = ap.parse_args(); os.makedirs(o.out, exist_ok=True)
    src = C.sources(); bad = collections.Counter(); bots = set(); turns = []
    for t in list(C.archive_turns(bad)) + list(C.sqlite_turns(bad)):
        for _, uid, b in C.H.findall(t[4]):
            if b == "true": bots.add(int(uid))
        turns.append(t)
    bots = frozenset(bots); src = R.attribute_sources(src, bots); RIDX = R.request_index(C.REQS, src, bots)
    first, nturns = {}, collections.Counter()
    for srcname, a, b, ts, t in turns:
        for c, m, u in R.person_lines_v3(t, src, bots, RIDX):
            nturns[(c, m)] += 1
            if (c, m) not in first or ts < first[(c, m)]["ts"]:
                first[(c, m)] = dict(ts=ts, source=srcname, where=str(a), pos=b, user=u,
                                     sha16_turn=hashlib.sha256(t.encode()).hexdigest()[:16],
                                     sha16_current=hashlib.sha256(R.current_message(t).encode()).hexdigest()[:16])
    users = sorted({v["user"] for v in first.values()}, key=lambda u: min(v["ts"] for v in first.values() if v["user"] == u))
    pnum = {u: i + 1 for i, u in enumerate(users)}
    chats = {c: f"chat {chr(65 + i)} ({'group' if c < 0 else 'direct'})" for i, c in enumerate(sorted({c for c, m in src}))}
    rows = []
    for (c, m), v in sorted(first.items(), key=lambda kv: (kv[1]["ts"], kv[0])):
        rows.append(dict(case=len(rows) + 1, chat_id=c, message_id=m, chat=chats.get(c, "chat ?"), person=pnum[v["user"]],
                         ts=v["ts"], source=v["source"], where=v["where"], pos=v["pos"], turns_showing=nturns[(c, m)],
                         sha16_turn=v["sha16_turn"], sha16_current=v["sha16_current"]))
    lst = json.dumps([[r["chat_id"], r["message_id"]] for r in rows]).encode()
    json.dump(dict(n=len(rows), list_sha256=hashlib.sha256(lst).hexdigest(), read_problems=dict(bad), bot_ids_n=len(bots),
                   rule="people_rule.classify_v3 (v3.2)", cases=rows), open(f"{o.out}/cases54.json", "w"), indent=1)
    print("n", len(rows), "list sha", hashlib.sha256(lst).hexdigest()[:12], dict(bad))

if __name__ == "__main__": main()
