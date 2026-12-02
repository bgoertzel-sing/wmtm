"""BATCH variant (review 1): rows keyed by doc; model-invented rules (any statement containing Implication)
are DROPPED deliberately before loading and listed in dropped_rules (order policy: drop or low confidence; we drop).
Apply adapter_map.md (fixed before model calls) to gate parses, then build one-step rule goals with
wmtm.master_loader.rule_goals over the pinned seeded rules (sph-660127d9). Args: <parses.checked.jsonl> <rules.metta> <out.json>"""
import json, re, sys, os
sys.path.insert(0, os.getcwd())
from wmtm import master_loader as ML
from wmtm.semparse_adapter import to_str
P, R, OUT = sys.argv[1:4]
rules = [l.strip() for l in open(R) if l.strip().startswith("(:")]
STRICT = os.environ.get("ADAPTER_STRICT") == "1"
def inst(t):
    """Committed mapping (adapter_map.md, c750bd4): sk_*, quoted, or bound by Name (checked by the caller).
    The digit test below was ADDED in code at 19:41:50, after the first model calls, and is not in the mapping
    (review 3, finding 4). ADAPTER_STRICT=1 applies the committed mapping only."""
    if not isinstance(t, str): return False
    if t.startswith("sk_") or t.startswith('"'): return True
    return (not STRICT) and re.search(r"\d", t) is not None
def m(e, names):
    if not isinstance(e, list) or not e: return e
    e = [m(c, names) for c in e]; h = e[0]
    if h in ("IsA", "Inheritance") and len(e) == 3:
        return ["Member" if (inst(e[1]) or e[1] in names) else "SubsetOf", e[1], e[2]]
    if h == "AtLocation" and len(e) == 3: return ["LocatedIn", e[1], e[2]]
    if h == "HasA" and len(e) == 3: return ["PartOf", e[2], e[1]]
    return e
ops = [("atom", r) for r in rules]; stats = {"atoms": 0, "renamed": 0, "unparsable": 0, "dropped_rules": 0}; dropped = []
for l in open(P):
    d = json.loads(l)
    if d.get("status") != "OK": continue
    names = set()
    for s in d["statements"]:
        n = ML._node(s)
        if isinstance(n, list) and len(n) == 4 and isinstance(n[2], list) and n[2][0] == "Name": names.add(n[2][1])
    for s in d["statements"]:
        if "Implication" in s: stats["dropped_rules"] += 1; dropped.append(s); continue
        n = ML._node(s)
        if not (isinstance(n, list) and len(n) == 4): stats["unparsable"] += 1; continue
        n2 = list(n); n2[1] = n[1] + "__" + d.get("id", d.get("doc")).replace(".", "_").replace("-", "_"); n2[2] = m(n[2], names)
        stats["renamed"] += n2[2] != n[2]; stats["atoms"] += 1
        ops.append(("atom", to_str(n2)))
goals, per = ML.rule_goals(ops, rules)
json.dump({"stats": stats, "n_goals": len(goals), "per_rule": per, "goals": goals,
           "note_atoms": [o[1] for o in ops[len(rules):]], "dropped_rules": dropped}, open(OUT, "w"), indent=1)
print(stats, "goals", len(goals)); print(json.dumps(per)); [print(g, "<-", r) for g, r in list(goals.items())[:40]]
