"""G1b correction, information only (t-2026-12-22-omega-collapse-g1c-rerun-fixed-memory, answer 1). No verdict changes.

G1b's driver stored one text per item id and run, but ids of notes are write times that agents can share. This rewrites a
stored snapshot file so that every read has the reading agent's own text; g1b_needs.py and g1_analyze.py then score it
unchanged. Text source per (agent, id): "user-" ids are md5(text), so the stored text is right by construction (checked);
other ids are looked up in that agent's own journal with wmtm's parse_journal. An id found in neither keeps the stored
text and is counted as approximate.
Check: the first agent to read an id wrote its stored text, so its journal text must equal it exactly.
Usage: g1b_rescore.py SNAP_JSONL REPLAY_STATE_DIR OUT_SNAP_JSONL    (prints the counts as json)
"""
import collections
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wmtm.recall_bridge import parse_journal  # noqa: E402


def journal(state, agent):
    p = Path(state) / "agents" / agent / "wmtm" / "_journal" / "journal.metta"
    return {c.id: (c.event_note or c.text) for c in parse_journal(p.read_text().split("\n"))}


def main(snap, state, out):
    J, stored, pending, owner, written = {}, {}, [], {}, set()
    n = collections.Counter()
    with open(out, "w") as fo:
        for r in map(json.loads, open(snap)):
            if "item" in r:
                stored[r["item"]] = r["content"]
                pending.append(r["item"])
                continue
            a = r["agent"]
            if a not in J:
                J[a] = journal(state, a)
            owner.update((i, a) for i in pending)
            pending = []
            touched = False
            for x in r["snap"]:
                iid = x[0]
                n["item_reads"] += 1
                if iid.startswith("user-"):
                    assert hashlib.md5(stored[iid].encode()).hexdigest()[:12] == iid[5:], iid
                    text = stored[iid]
                    n["from_hash_id"] += 1
                elif iid in J[a]:
                    text = J[a][iid]
                    n["from_own_journal"] += 1
                    assert owner[iid] != a or text == stored[iid], f"journal text differs for its writer: {a} {iid}"
                else:
                    text = stored[iid]
                    n["approximate"] += 1
                n["text_corrected"] += text != stored[iid]
                touched |= text != stored[iid]
                x[0] = f"{a}|{iid}"
                if x[0] not in written:
                    written.add(x[0])
                    fo.write(json.dumps({"item": x[0], "content": text}) + "\n")
            n["reads"] += 1
            n["reads_with_a_corrected_text"] += touched
            fo.write(json.dumps(r) + "\n")
    print(json.dumps({"src": Path(snap).name, **{k: n[k] for k in (
        "reads", "reads_with_a_corrected_text", "item_reads", "text_corrected", "from_hash_id", "from_own_journal",
        "approximate")}}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
