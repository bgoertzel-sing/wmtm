#!/usr/bin/env python3
# g01b (from g01 rev2): blinded judge worksheet for the seeded 30-turn sample; arm labels shuffled per turn (key saved separately)
import json, random, sys
tag = sys.argv[1] if len(sys.argv) > 1 else "r1"
S = json.load(open("judge_sample.json")); rng = random.Random(S["seed"] + 1)
arms = {a: {r["k"]: r for r in json.load(open(f"{tag}_{a}.json"))["rows"]} for a in ("off", "feed", "fsug")}
keys = sorted(arms["off"]); sheet = []; key = {}
for i in S["sample"]:
    if i >= len(keys): continue
    k = keys[i]; order = ["off", "feed", "fsug"]; rng.shuffle(order)
    key[str(k)] = order
    sheet.append({"turn": k, "variants": [{"label": "ABC"[j], "goal_block": bool((arms[a][k].get("goal") or {}).get("block")),
                  "n_prop": (arms[a][k].get("goal") or {}).get("n_prop", 0), "ctx10": (arms[a][k]["ctx"] or [])[:10]}
                  for j, a in enumerate(order)]})
json.dump(sheet, open(f"judge_sheet_{tag}.json", "w"), indent=1)
json.dump(key, open(f"judge_key_{tag}.json", "w"), indent=1)
print(len(sheet), "turns in sheet")
