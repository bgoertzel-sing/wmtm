#!/usr/bin/env python3
# g01c: blinded judge worksheet, arms off|fix, on the NEW 30 (judge_sample_new.json, seed 20261214) plus the OLD 30 (g01b seed 20261213).
# Arm labels shuffled per turn (key saved separately). Proposals per turn come from goallogs/<tag>_fix (ids + item ids only).
import json, random, sys, collections
tag = sys.argv[1] if len(sys.argv) > 1 else "r1"
S = json.load(open("judge_sample_new.json")); rng = random.Random(S["seed"] + 1)
arms = {a: json.load(open(f"{tag}_{a}.json"))["rows"] for a in ("off", "fix")}
R = [json.loads(x) for x in open(f"goallogs/{tag}_fix/runs.jsonl") if x.strip()]
P = [json.loads(x) for x in open(f"goallogs/{tag}_fix/proposals.jsonl") if x.strip()]
order = {r["run_id"]: i for i, r in enumerate(R)}; byturn = collections.defaultdict(list)
for p in P: byturn[order.get(p["run_id"], -1)].append({"id": p["id"], "action": p["action"], "who": p["who"], "items": p.get("items")})
sheet, key = [], {}
for set_name, idx in (("new", S["sample"]), ("old", S["old_sample"])):
    for i in idx:
        if i >= len(arms["off"]): continue
        o = ["off", "fix"]; rng.shuffle(o); key[f"{set_name}:{i}"] = o
        sheet.append({"set": set_name, "turn": i, "variants": [{"label": "AB"[j], "n_prop": len(byturn.get(i, [])) if a == "fix" else 0,
                      "proposals": byturn.get(i, []) if a == "fix" else [], "ctx10": (arms[a][i].get("ctx") or [])[:10]} for j, a in enumerate(o)]})
json.dump(sheet, open(f"judge_sheet_{tag}.json", "w"), indent=1); json.dump(key, open(f"judge_key_{tag}.json", "w"), indent=1)
print(len(sheet), "turns in sheet")
