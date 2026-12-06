#!/usr/bin/env python3
"""Drop lists for the measured filters (written before the filtered runs). Usage: mkdrops.py OUT"""
import sys, json
OUT = sys.argv[1]; I = json.load(open(OUT + "/instances.json")); L = json.load(open(OUT + "/labels.json"))
R = set(json.load(open(OUT + "/rule_reads.json"))["templates_read"])
ALLOW = {"time", "part-whole", "portion"}   # the improvised heads the order names (month_class, partof_trans, subset_is_part read these)
d = {"F2_faithful_only": [s for s in I if L.get(s, {}).get("final") != "faithful"],
     "F2b_drop_judged_bad": [s for s in I if s in L and L[s]["final"] != "faithful"],
     "F3_allow_time_partwhole_portion": [s for s in I if I[s]["t"] not in ALLOW],
     "F4_rule_read_templates": [s for s in I if I[s]["t"] not in R],
     "F5_discount_all": list(I)}
for k, v in d.items(): json.dump(sorted(v), open(f"{OUT}/drop_{k}.json", "w"))
print({k: len(v) for k, v in d.items()})
