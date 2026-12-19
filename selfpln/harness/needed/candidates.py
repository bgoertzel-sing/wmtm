"""Candidates per kept message (CANDIDATES.md). Writes ids only; never prints text."""
import json, os, re, sys, hashlib, collections, numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
FREEZE = "/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze"
CACHE = os.path.expanduser("~/tmp/needed/emb"); N = 25
sys.path.insert(0, FREEZE); import filter_copy as fc
tok = re.compile(r"[a-z0-9]+")
def toks(t): return [w for w in tok.findall(t.lower()) if w not in ENGLISH_STOP_WORDS]
def notes_of(d):
    notes, cur = {}, None
    with open(d + "/journal/journal.metta", encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith(";;; BEGIN MemoryCluster"): cur = ln.split()[3].strip(); notes.setdefault(cur, [])
            elif ln.startswith("(EventNote ") and cur:
                m = re.match(r'\(EventNote \S+ "(.*)"\)\s*$', ln)
                if m: notes[cur].append(m.group(1))
    st = json.load(open(d + "/state/_wmtm_state.json"))
    for k, v in (st.get("store", {}).get("items") or {}).items():
        notes.setdefault(k, []); c = v.get("content") if isinstance(v, dict) else None
        if isinstance(c, str): notes[k].append(c)
    ids = sorted(notes); return ids, [" ".join(notes[i])[:2000] for i in ids]
class BM25:
    def __init__(s, docs, k1=1.5, b=0.75):
        s.k1, s.b = k1, b; s.tf = [collections.Counter(d) for d in docs]
        s.dl = np.array([len(d) for d in docs], float); s.avg = s.dl.mean() or 1
        df = collections.Counter(w for t in s.tf for w in t); n = len(docs)
        s.idf = {w: np.log(1 + (n - c + .5) / (c + .5)) for w, c in df.items()}
        s.post = collections.defaultdict(list)
        for j, t in enumerate(s.tf):
            for w, c in t.items(): s.post[w].append((j, c))
    def score(s, q):
        sc = np.zeros(len(s.tf))
        for w in set(q):
            if w not in s.post: continue
            for j, c in s.post[w]: sc[j] += s.idf[w] * c * (s.k1 + 1) / (c + s.k1 * (1 - s.b + s.b * s.dl[j] / s.avg))
        return sc
_model = None
def embed(texts, query=False):
    global _model
    from sentence_transformers import SentenceTransformer
    if _model is None: _model = SentenceTransformer("BAAI/bge-small-en-v1.5", device="cpu"); _model.max_seq_length = 512
    if query: texts = ["Represent this sentence for searching relevant passages: " + t for t in texts]
    return _model.encode(texts, batch_size=64, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
def note_emb(texts):
    os.makedirs(CACHE, exist_ok=True); hs = [hashlib.sha256(t.encode()).hexdigest() for t in texts]
    out = np.zeros((len(texts), 384), np.float32); miss = []
    for j, h in enumerate(hs):
        p = f"{CACHE}/{h[:2]}/{h}.npy"
        if os.path.exists(p): out[j] = np.load(p)
        else: miss.append(j)
    for a in range(0, len(miss), 2048):
        js = miss[a:a + 2048]; E = embed([texts[j] for j in js])
        for j, e in zip(js, E):
            p = f"{CACHE}/{hs[j][:2]}/{hs[j]}.npy"; os.makedirs(os.path.dirname(p), exist_ok=True); np.save(p, e); out[j] = e
        print("embedded", a + len(js), "of", len(miss), flush=True)
    return out
def main(out, only=None):
    kept = json.load(open("results/needed/filter_counts.json"))["kept"]
    by = collections.defaultdict(set)
    for k in kept: by[k["stretch"]].add(k["i"])
    pop = [json.loads(l) for l in open(FREEZE + "/labels/population.jsonl")]
    A = collections.defaultdict(set)
    for p in pop:
        if p["kind"] in ("A", "A+B"): A[(p["stretch"], p["turn"])].add(p["note_id"])
    rec = collections.Counter(); rows = []
    for s in sorted(by):
        if only and s not in only: continue
        ids, txt = notes_of(f"{FREEZE}/{s}"); bm = BM25([toks(t) for t in txt]); NE = note_emb(txt)
        msgs = [json.loads(l) for l in open(f"{FREEZE}/{s}/messages.jsonl")]
        msgs = [m for m in msgs if m["i"] in by[s]]
        Q = [fc._extract_direct_request(m["text"]) for m in msgs]; QE = embed(Q, query=True)
        for m, q, qe in zip(msgs, Q, QE):
            ks = bm.score(toks(q)); ko = [j for j in np.lexsort((np.array(ids), -ks)) if ks[j] > 0]
            es = NE @ qe; eo = list(np.lexsort((np.array(ids), -es)))
            pick, src = [], {}
            for r in range(len(ids)):
                for lab, lst in (("K", ko), ("E", eo)):
                    if r < len(lst) and len(pick) < N:
                        j = lst[r]
                        if j in src: src[j] += lab if lab not in src[j] else ""
                        else: src[j] = lab; pick.append(j)
                if len(pick) >= N: break
            cand = [ids[j] for j in pick]
            gold = A.get((s, m["i"]), set())
            rec["A_labels"] += len(gold); rec["A_in_candidates"] += len(gold & set(cand))
            rows.append({"stretch": s, "i": m["i"], "record_id": m["record_id"], "candidates": cand,
                         "source": [src[j] for j in pick], "rule_A": sorted(gold), "rule_A_in": sorted(gold & set(cand))})
        print(s, "notes", len(ids), "messages", len(msgs), dict(rec), flush=True)
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    json.dump(dict(rec, recall=rec["A_in_candidates"] / max(1, rec["A_labels"]), n_messages=len(rows)),
              open(out.replace(".jsonl", "_summary.json"), "w"), indent=1)
    print("done", dict(rec))
if __name__ == "__main__":
    main(sys.argv[1], set(sys.argv[2:]) or None)
