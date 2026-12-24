"""Do 4: Ben's private blind case store for the 54 people messages. TEXT goes ONLY to the private dir given
(ACL ben+openclaw); stdout and git get ids/counts/hashes only. Each case: the message body (read_cases.body_of) and its
25 candidates in per-case shuffled order (seed = int(sha256(record_id)[:16],16)). Blind: no judge answer, no rule-A mark,
no rank, no score, no K/E source. record_id = "telegram:<chat>/<msg>". Case order = sha256(record_id) (hides time/chat).
Usage: python3 needed/people54/build_cases54.py results/needed/people54 <private_dir>"""
import sys, os, re, json, random, hashlib
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "..", "people"))
import read_cases as RC, count_people as C, people_rule as R, candidates54 as C54
res, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
P = C54.clusters(C54.PRED); L = C54.clusters(C54.LIVE); allc = dict(P)
for k, v in L.items(): allc.setdefault(k, v)
cs = {r["case"]: r for r in json.load(open(f"{res}/cases54.json"))["cases"]}
cand = {json.loads(l)["case"]: json.loads(l) for l in open(f"{res}/candidates54.jsonl")}
src = R.attribute_sources(C.sources(), frozenset()); RIDX = R.request_index(C.REQS, src, frozenset())
cases = []
for n, r in sorted(cs.items()):
    rid = f"telegram:{r['chat_id']}/{r['message_id']}"
    q = RC.body_of(RC.turn_text(r), r["chat_id"], r["message_id"], RIDX)
    ids = list(cand[n]["candidates"]); random.Random(int(hashlib.sha256(rid.encode()).hexdigest()[:16], 16)).shuffle(ids)
    cases.append({"case": None, "list_case": n, "record_id": rid, "message": q,
                  "notes": [{"key": f"n{k+1:02d}", "note_id": i, "text": " ".join(allc[i]["n"])[:2000]} for k, i in enumerate(ids)]})
cases.sort(key=lambda x: hashlib.sha256(x["record_id"].encode()).hexdigest())
for k, c in enumerate(cases): c["case"] = k + 1
p = os.path.join(OUT, "cases.jsonl")
with open(p, "w") as f:
    for c in cases: f.write(json.dumps(c, ensure_ascii=False) + "\n")
os.chmod(p, 0o640)
w = [len(c["message"].split()) + sum(len(x["text"].split()) for x in c["notes"]) for c in cases]
bad = [c["list_case"] for c in cases if not c["message"] or len(c["notes"]) != 25 or any(not x["text"] for x in c["notes"])]
print("cases", len(cases), "pairs", sum(len(c["notes"]) for c in cases), "sha", hashlib.sha256(open(p, "rb").read()).hexdigest()[:12],
      "words/case median", sorted(w)[len(w)//2], "mean", sum(w)//len(w), "structural_bad", bad)
json.dump({"order": [[c["case"], c["list_case"], c["record_id"]] for c in cases], "sha12": hashlib.sha256(open(p, "rb").read()).hexdigest()[:12],
           "words_median": sorted(w)[len(w)//2], "words_mean": sum(w)//len(w), "structural_bad": bad}, open(f"{res}/blind_cases54_ids.json", "w"), indent=0)
