"""Real-user filter (FILTER_RULE.md). Prints/writes ids and counts only, never text."""
import json, re, sys, os, collections
FREEZE = "/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze"
REPLY = re.compile(r"^\s*\[reply to your message \d+\]\s*")
STEP = re.compile(r"^\s*Step \d{4}-\d\d-\d\d[ T][\d:]+:\s*")
T1 = [re.compile(p, re.M) for p in (r"tool_call id=", r"^Tool:\s*\S+:", r"SUCCESS, RETURN:", r"\[PROGRESS CHECKPOINT")]
H1 = ["hive_task", "New task t-20", "[hive] OK:", "[hive] FAILED:", "QUEUED:", "is closed after a passed review"]
I1 = ["[OTHER THREADS", "[WMTM Active Working Memory", "[NEW USER MESSAGE(S)"]

def classify(text):
    t = REPLY.sub("", text or "")
    if re.match(r"^\s*Step 20", t) or any(p.search(t) for p in T1): return "T1"
    s = STEP.sub("", t)
    if s.lstrip().startswith("[hive]") or any(h in t for h in H1): return "H1"
    if any(x in t for x in I1): return "I1"
    if len(re.findall(r"\w", t)) < 3: return "E1"
    return "keep"

def main(out):
    res, kept = {}, []
    for s in sorted(d for d in os.listdir(FREEZE) if d.startswith("s-")):
        c = collections.Counter()
        for l in open(f"{FREEZE}/{s}/messages.jsonl"):
            r = json.loads(l); k = classify(r["text"]); c[k] += 1
            if k == "keep": kept.append({"stretch": s, "i": r["i"], "record_id": r["record_id"], "sha256_text": r["sha256_text"]})
        res[s] = dict(c)
    tot = collections.Counter()
    for v in res.values(): tot.update(v)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump({"per_stretch": res, "total": dict(tot), "kept": kept}, open(out, "w"), indent=1)
    print(json.dumps(res)); print("total", dict(tot))

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "results/needed/filter_counts.json")
