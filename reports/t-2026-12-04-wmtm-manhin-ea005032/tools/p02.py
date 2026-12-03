#!/usr/bin/env python3
"""P-02 missing premises: of the reader_expect rows whose status is premise_not_parsed / premise_loaded_not_derived,
is the premise predicate present among that note's loaded atoms?  Same rule as clerk-ab prows_score.py, read from the
shadow spec (master_ops + atom_src) instead of atoms-*.jsonl.  Prints per-run counts and the per-row list (ids only).
Usage: p02.py label=spec.json ..."""
import sys, json, re, csv
RE = list(csv.DictReader(open("/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab/review3/refs/reader_expect.tsv"), delimiter="\t"))
prem = [r for r in RE if r["status"] in ("premise_not_parsed", "premise_loaded_not_derived")]
def nid(doc): return re.search(r"T(\d+Z)", doc).group(1)
out = {"rows": ["%s|%s|%s" % (r["note"], r["rule"], r["premise_pred"]) for r in prem], "runs": {}}
for arg in sys.argv[1:]:
    label, p = arg.split("=", 1)
    sp = json.load(open(p)); src = sp["atom_src"]; by = {}
    for k, a in sp["master_ops"]:
        if k != "atom": continue
        m = re.match(r"\(:\s+(\S+)\s", a)
        if m and m.group(1) in src: by.setdefault(nid(src[m.group(1)]), []).append(a)
    hits = [any(re.search(r"\(" + re.escape(r["premise_pred"]) + r" ", a) for a in by.get(r["note"], [])) for r in prem]
    allat = [a for v in by.values() for a in v]
    out["runs"][label] = {"premise_pred_present": sum(hits), "of": len(prem), "present_rows": [i for i, h in enumerate(hits) if h],
                          "var_implications": sum(1 for a in allat if "(Implication" in a and "$" in a), "note_atoms": len(allat)}
print(json.dumps(out, indent=1))
