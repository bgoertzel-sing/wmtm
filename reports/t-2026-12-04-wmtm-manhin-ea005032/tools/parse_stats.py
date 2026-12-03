#!/usr/bin/env python3
"""Parse-level counts per run (ids/counts only): sentences with a good reply, instances, unmapped items and sentences
with any, improvise notes (rec.improvised), reply-declared templates (response.templates), mode, prompt sha.
Usage: parse_stats.py label=parsed.jsonl ..."""
import sys, json, collections
out = {}
for arg in sys.argv[1:]:
    label, p = arg.split("=", 1)
    last = {}
    for l in open(p):
        r = json.loads(l); last[r["id"]] = r          # the last row per sentence id is the one the walk uses
    c = collections.Counter(); prompts = collections.Counter(); modes = collections.Counter(); ut = collections.Counter()
    for r in last.values():
        rec = r.get("reply") or {}; resp = rec.get("response") or {}
        if not isinstance(resp, dict) or resp.get("instances") is None:
            c["bad"] += 1; continue
        c["ok"] += 1; c["instances"] += len(resp.get("instances") or [])
        u = resp.get("unmapped") or []; c["unmapped"] += len(u); c["sent_with_unmapped"] += bool(u)
        for x in u: ut[(x.get("code") if isinstance(x, dict) else "?") or "?"] += 1
        c["improvised"] += len(rec.get("improvised") or []); c["sent_with_improvised"] += bool(rec.get("improvised"))
        t = resp.get("templates") or []; c["declared_templates"] += len(t); c["sent_with_declared"] += bool(t)
        prompts[(rec.get("prompt_sha256") or "")[:8]] += 1; modes[rec.get("mode") or "default"] += 1
    out[label] = dict(c, sentences=len(last), prompts=dict(prompts), modes=dict(modes), unmapped_codes=dict(ut.most_common()))
print(json.dumps(out, indent=1, sort_keys=True))
