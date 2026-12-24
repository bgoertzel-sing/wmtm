"""Do 3: up to 25 candidate notes per case, only from notes whose cluster opened BEFORE the message (strict <).
Note store = pre-dedupe backup journal (the freeze source, to 2026-12-01) UNION clusters found only in a copy of the
live journal taken 2026-12-23 (covers Dec 4-5 cases). Same retrieval as needed/candidates.py (BM25 + bge-small, interleaved
K/E, N=25). Case ts treated as UTC (checked: archive ts carry no offset; see ts_note in output). Writes ids only.
Usage: python3 needed/people54/candidates54.py results/needed/people54"""
import sys, os, re, json, collections, numpy as np, argparse
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "..", "people"))
import candidates as CD, read_cases as RC, count_people as C, people_rule as R
PRED = "/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/backups/wmtm-writeback-off-20261201T0112Z/journal.metta.pre-dedupe"
LIVE = os.path.expanduser("~/tmp/redraw/journal_live_copy_20261223.metta")
def clusters(p):
    out, cur = {}, None
    with open(p, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith(";;; BEGIN MemoryCluster"): cur = ln.split()[3].strip(); out.setdefault(cur, dict(t=None, n=[]))
            elif ln.startswith("(ClusterOpenedAt ") and cur:
                out[cur]["t"] = ln.split()[2].rstrip(")").rstrip("Z")
            elif ln.startswith("(EventNote ") and cur:
                m = re.match(r'\(EventNote \S+ "(.*)"\)\s*$', ln)
                if m: out[cur]["n"].append(m.group(1))
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); o = ap.parse_args()
    P = clusters(PRED); L = clusters(LIVE); allc = dict(P)
    for k, v in L.items():
        if k not in allc: allc[k] = v
    ids = sorted(k for k, v in allc.items() if v["t"] and v["n"]); txt = [" ".join(allc[i]["n"])[:2000] for i in ids]
    T = np.array([allc[i]["t"] for i in ids]); print("notes", len(ids), "pred", len(P), "live_only", len(set(L) - set(P)), flush=True)
    NE = CD.note_emb(txt); tk = [CD.toks(t) for t in txt]
    cs = json.load(open(f"{o.out}/cases54.json"))["cases"]
    src = C.sources(); src = R.attribute_sources(src, frozenset()); RIDX = R.request_index(C.REQS, src, frozenset())
    rows, excl = [], []
    for r in cs:
        q = RC.body_of(RC.turn_text(r), r["chat_id"], r["message_id"], RIDX); q = re.sub(r"<[^>]{0,200}>", "", q).strip()
        keep = np.where(T < r["ts"][:19])[0]
        if len(keep) == 0: excl.append(r["case"]); rows.append(dict(case=r["case"], x2_no_note=True, candidates=[])); continue
        kid = [ids[j] for j in keep]; bm = CD.BM25([tk[j] for j in keep]); ne = NE[keep]; qe = CD.embed([q], query=True)[0]
        ks = bm.score(CD.toks(q)); ko = [j for j in np.lexsort((np.array(kid), -ks)) if ks[j] > 0]
        eo = list(np.lexsort((np.array(kid), -(ne @ qe))))
        pick, s = [], {}
        for k in range(len(kid)):
            for lab, lst in (("K", ko), ("E", eo)):
                if k < len(lst) and len(pick) < CD.N:
                    j = lst[k]
                    if j in s: s[j] += lab if lab not in s[j] else ""
                    else: s[j] = lab; pick.append(j)
            if len(pick) >= CD.N: break
        rows.append(dict(case=r["case"], x2_no_note=False, notes_before=len(kid), latest_note_opened=max(T[keep]),
                         candidates=[kid[j] for j in pick], source=[s[j] for j in pick]))
        print("case", r["case"], "before", len(kid), "cands", len(pick), flush=True)
    with open(f"{o.out}/candidates54.jsonl", "w") as f:
        for x in rows: f.write(json.dumps(x) + "\n")
    json.dump(dict(cases=len(rows), x2_excluded=excl, notes_total=len(ids), pred_clusters=len(P),
                   live_only_clusters=len(set(L) - set(P)), N=CD.N,
                   ts_note="case ts compared as UTC to ClusterOpenedAt (Z) on first 19 chars"),
              open(f"{o.out}/candidates54_summary.json", "w"), indent=1)
    print("done", len(rows), "x2", excl)
if __name__ == "__main__": main()
