"""Draw Ben's 40 validation cases (was 100; cut by cos answer 1) (Do 4). Fixed before running. Ids/hashes only in output.
Population = the 1108 kept messages in results/needed/candidates.jsonl, in file order (stretch, i).
Sampler: random.Random(20261219).sample(range(N), K) with K=40, then sorted by (stretch, i)."""
import json, random, hashlib, sys
SEED, K = 20261219, 40   # cut from 100 to 40 by cos answer 1 (2026-12-19)
R = [json.loads(l) for l in open("results/needed/candidates.jsonl")]
pop = [{"stretch": r["stretch"], "i": r["i"], "record_id": r["record_id"]} for r in R]
ph = hashlib.sha256(json.dumps(pop, sort_keys=True).encode()).hexdigest()
idx = sorted(random.Random(SEED).sample(range(len(pop)), K))
json.dump({"seed": SEED, "k": K, "sampler": "random.Random(seed).sample(range(N),k), Python " + sys.version.split()[0],
           "population_size": len(pop), "population_sha256": ph, "population": pop,
           "drawn_index": idx, "drawn": [pop[j] for j in idx]}, open("results/needed/validation_draw.json", "w"), indent=1)
print("N", len(pop), "drawn", len(idx), "pop sha", ph[:12])
