#!/usr/bin/env python3
"""Templates the seeded rule file reads (its ";; <rule>: ... (reads: a, b)" comments) and premise predicate heads
(heads inside the Implication's first argument). Writes rule_reads.json. Usage: rule_reads.py RULES OUT"""
import sys, re, json, hashlib
P, OUT = sys.argv[1:3]; txt = open(P).read()
reads = {}
for m in re.finditer(r"^;; (\S+?): .*\(reads: ([^)]*)\)", txt, re.M):
    reads[m.group(1)] = [x.strip() for x in m.group(2).split(",") if x.strip()]
prem = {}
for m in re.finditer(r"^\(: (\S+) \(Implication (.*)$", txt, re.M):
    body = m.group(2); depth = 0; end = 0
    for i, ch in enumerate(body):
        depth += ch == "("; depth -= ch == ")"
        if depth == 0 and ch == ")": end = i + 1; break
    prem[m.group(1)] = sorted(set(re.findall(r"\(([A-Z][A-Za-z]*)\b", body[:end])) - {"And", "Not", "Or"})
json.dump({"sha256": hashlib.sha256(txt.encode()).hexdigest(), "reads": reads, "templates_read": sorted({t for v in reads.values() for t in v}),
           "premise_heads": prem, "premise_heads_all": sorted({h for v in prem.values() for h in v})}, open(OUT, "w"), indent=1)
print(len(reads), len(prem), sorted({t for v in reads.values() for t in v})[:80])
