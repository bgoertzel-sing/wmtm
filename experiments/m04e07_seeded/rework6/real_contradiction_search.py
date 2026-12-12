"""rework 6 (review 5 #1): separate search of the real journal for CONTRADICTION forms (not correction cues).
Output text-free: cluster ids, pattern names, counts."""
import sys, json, re, collections
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
from wmtm.journal import resolve_supersedes
from wmtm.recall_bridge import parse_journal
from wmtm import contradiction as M
cl = parse_journal(resolve_supersedes(open("/tmp/m04s_j_real.metta", encoding="utf-8").read().splitlines()))
PAT = {
 "contradicts": r"\bcontradict\w*", "inconsistent": r"\binconsisten\w*|\bconflict\w* with\b",
 "not_x_but_y": r"\bnot\s+[\w.%$-]+\s+but\s+[\w.%$-]+", "turns_out": r"\bturn(?:s|ed) out\b",
 "no_longer": r"\bno longer\b", "rather_than": r"\brather than\b", "instead_of": r"\binstead of\b",
 "was_wrong": r"\b(?:was|is|were) (?:wrong|incorrect|false|mistaken)\b", "contrary": r"\bcontrary to\b|\bopposite\b",
 "not_true": r"\b(?:isn't|is not|not) (?:true|the case|correct)\b", "disagree": r"\bdisagree\w*\b|\bdisput\w*",
 "claimed_but": r"\b(?:claimed|said|reported|stated)\b[^.]{0,80}\bbut\b", "refuted": r"\brefut\w*|\bdisprov\w*|\bfalsif\w*",
 "actually": r"\bactually\b", "in_fact": r"\bin fact\b",
}
RX = {k: re.compile(v, re.I) for k, v in PAT.items()}
hits = collections.defaultdict(list)
for c in cl:
    t = c.event_note or ""
    for k, r in RX.items():
        if r.search(t): hits[k].append(c.id)
# structural form: same M-04 key with opposite polarity across clusters (the form M-04 itself looks for)
keyed = collections.defaultdict(lambda: {"positive": [], "negative": []})
for c in cl:
    t = c.event_note or ""
    try: ks, pol = M.keys(t), M.polarity(t)
    except Exception: continue
    for k in ks: keyed[k][pol if pol in ("positive", "negative") else "positive"].append(c.id)
opp = {k: v for k, v in keyed.items() if v["positive"] and v["negative"]}
# same subject, different numeric value: "<subject> is/= <number>" across clusters
SV = re.compile(r"\b([a-z][a-z_ -]{3,40}?)\s+(?:is|=|was|set to|now)\s+(\d+(?:\.\d+)?)\b", re.I)
sv = collections.defaultdict(lambda: collections.defaultdict(set))
for c in cl:
    for m in SV.finditer(c.event_note or ""):
        sv[m.group(1).strip().lower()][m.group(2)].add(c.id)
diffval = {s: v for s, v in sv.items() if len(v) > 1 and sum(len(x) for x in v.values()) <= 12}
anyhit = set().union(*hits.values()) if hits else set()
out = {"clusters": len(cl), "per_pattern": {k: len(v) for k, v in sorted(hits.items())},
       "clusters_with_any_form": len(anyhit), "m04_opposite_polarity_keys": len(opp),
       "m04_opposite_polarity_clusters": sorted(set(i for v in opp.values() for x in v.values() for i in x))[:400],
       "same_subject_diff_value_subjects": len(diffval),
       "same_subject_diff_value_clusters": sorted(set(i for v in diffval.values() for x in v.values() for i in x)),
       "hit_ids": {k: v for k, v in sorted(hits.items())}}
json.dump(out, open("real_contradiction_search.json", "w"), indent=1)
print({k: out[k] for k in ("clusters", "per_pattern", "clusters_with_any_form", "m04_opposite_polarity_keys", "same_subject_diff_value_subjects")})
print(len(out["m04_opposite_polarity_clusters"]), len(out["same_subject_diff_value_clusters"]))
