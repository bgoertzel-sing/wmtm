#!/usr/bin/env python3
"""No note text outside private/ (t-2026-11-30-wmtm-m03-promotion).  Usage: notext_check.py JOURNAL_COPY PRIVDIR FILE...
Collects the journal note text of every note id the shadow touched and the content of every PeTTaChainer conclusion
in the private review file, and fails if any 40-character window (stride 10) of them occurs in a given file."""
import csv, glob, json, os, re, sys
sys.path.insert(0, os.environ.get("WMTM_REPO", "."))
from wmtm.recall_bridge import parse_journal
from wmtm.api import resolve_supersedes
JOURNAL, P, files = sys.argv[1], sys.argv[2], sys.argv[3:]
notes = {c.id: c.event_note for c in parse_journal(resolve_supersedes(
    open(JOURNAL, encoding="utf-8", errors="replace").read().splitlines()))}
texts = set()
for f in glob.glob(os.path.join(P, "*.priv.json")):
    d = json.load(open(f))
    for x in d.get("decisions", []) + d.get("admitted", []):
        texts.add(x.get("content") or "")
        texts.update((x.get("source_text") or {}).values())
        texts.add(notes.get(x.get("id"), ""))
rc = os.path.join(P, "review_candidates.tsv")
if os.path.exists(rc):
    for r in csv.DictReader(open(rc), delimiter="\t"):
        texts.add(r["content"])
        for s in r["sources"].split(","):
            texts.add(notes.get(s, ""))
wins = set()
for t in texts:
    t = " ".join(str(t).split())
    for i in range(0, max(0, len(t) - 40) + 1, 10):
        w = t[i:i + 40]
        if len(w) == 40 and re.search(r"[a-z]{3,} [a-z]{3,}", w):
            wins.add(w)
bad = 0
for f in files:
    s = " ".join(open(f, encoding="utf-8", errors="replace").read().split())
    hits = [w for w in wins if w in s]
    print("%-70s %s" % (f, "OK" if not hits else "TEXT FOUND (%d windows)" % len(hits)))
    bad += bool(hits)
print("texts %d, windows %d, files %d, with text %d" % (len(texts), len(wins), len(files), bad))
sys.exit(1 if bad else 0)
