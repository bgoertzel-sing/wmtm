#!/usr/bin/env python3
"""t-2026-12-09-wmtm-improvise-shadow (Do 2): tag proved goals whose proofs rest on improvised instances.

Reads a sent1 parsed.jsonl (last row per (doc, sent) wins) and a pc_shadow output jsonl (last record's
queries). A proof fact id looks like s<sent>_<instance id>_<suffix>__<doc token>; a goal is tagged when any
such (doc, sent, instance id) is listed in that row's reply.improvised. Prints/writes ids only, never text.
Usage: tag_improvised_goals.py PARSED_JSONL PC_SHADOW_JSONL [--out PATH]
"""
import argparse, json, re, sys

FID = re.compile(r"\bs(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?(ep_note_\d{8}T\d{6}Z(?:_\d+)?|user_[0-9a-f]+|derived_[0-9a-f]+)")


def doc_of(tok):
    for a, b in (("ep_note_", "ep-note-"), ("user_", "user-"), ("derived_", "derived-")):
        if tok.startswith(a):
            return b + tok[len(a):]
    return tok


def improvised_index(parsed_lines):
    last = {}
    for line in parsed_lines:
        if line.strip():
            r = json.loads(line)
            last[(r["doc"], int(r["sent"]))] = r
    idx = set()
    for (doc, s), r in last.items():
        rep = r.get("reply")
        if not isinstance(rep, dict):
            continue
        for im in rep.get("improvised") or []:
            if isinstance(im, dict) and im.get("id"):
                idx.add((doc, s, im["id"]))
    return idx


def proof_instances(proof):
    return sorted({(doc_of(t), int(s), i) for s, i, t in FID.findall(proof or "")})


def tag(parsed_lines, pc_lines):
    idx = improvised_index(parsed_lines)
    recs = [json.loads(l) for l in pc_lines if l.strip()]
    queries = recs[-1].get("queries", []) if recs else []
    out = []
    for q in queries:
        if not q.get("proof"):
            continue
        used = [x for x in proof_instances(q["proof"]) if x in idx]
        if used:
            out.append({"goal": q["goal"], "improvised": ["%s.s%02d#%s" % u for u in used]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("parsed"); ap.add_argument("pc_shadow"); ap.add_argument("--out")
    a = ap.parse_args(argv)
    with open(a.parsed) as p, open(a.pc_shadow) as q:
        res = tag(p, q)
    txt = json.dumps({"tagged": len(res), "goals": res}, indent=1)
    if a.out:
        open(a.out, "w").write(txt + "\n")
    print(txt if not a.out else json.dumps({"tagged": len(res)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
