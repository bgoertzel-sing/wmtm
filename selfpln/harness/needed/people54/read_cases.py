"""Do 2: read every listed case (prints to the terminal on pop-os only; never written to the repo).
Checks X1 (no body text left once wrappers are removed) per case and writes only ids, lengths and verdict flags.
Usage: python3 needed/people54/read_cases.py results/needed/people54 [--show]"""
import sys, os, json, re, sqlite3, subprocess, hashlib, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "people"))
import count_people as C, people_rule as R

def turn_text(r):
    if r["source"] == "archive":
        out = subprocess.run(["zstd", "-dc", os.path.join(C.S, r["where"])], capture_output=True).stdout if r["where"].endswith(".zst") else open(os.path.join(C.S, r["where"]), "rb").read()
        d = json.loads(out.decode("utf-8", "replace").splitlines()[r["pos"]]); return C.text_of(d["message"]["content"])
    db = sqlite3.connect(f"file:{C.D}?mode=ro", uri=True)
    ej, ez = db.execute("select event_json,event_zstd from transcript_events where session_id=? and seq=?", (r["where"], r["pos"])).fetchone()
    if ej is None: ej = subprocess.run(["zstd", "-dc"], input=ez, capture_output=True).stdout.decode("utf-8", "replace")
    return C.text_of(json.loads(ej)["message"]["content"])

STOP = re.compile(r"^(User|Assistant|Tool[^:]*):|^<|^\[(?!reply to your message \d+\])|^Step \d{4}-\d\d-\d\d ")

def _until_stop(L, start):
    """Review 1 F1: the person's message ends at the next turn marker, wrapper/attachment tag ('<...'), runtime
    block ('[...', e.g. [Current message], PDF receipts) or Step line. Attachments are not the person's words."""
    body = []
    for k in range(start, len(L)):
        if STOP.match(L[k]): break
        body.append(L[k])
    return "\n".join(body).strip()

def body_of(t, c, m, rindex=()):
    """The person's line for this (chat,msg) in the turn, wrappers removed. Cite line first (person_lines);
    else the 'Step ... [channel] body' line that the request index maps to (c,m) (person_lines_v3). '' if neither."""
    t2 = R.OTHER.sub("", t or "")
    for ln in t2.splitlines():
        if f"telegram:{c}/{m})" in ln:
            rest = re.sub(r"^.*?\(cite as telegram:-?\d+/\d+\)\s*", "", ln).strip()
            if rest.startswith("<external_untrusted_telegram_group_context>"):
                # group turn: the person's words follow the closing context tag, up to the next turn marker
                L = t2.splitlines(); i = L.index(ln)
                j = next((k for k in range(i, len(L)) if "</external_untrusted_telegram_group_context>" in L[k]), None)
                if j is None: return ""
                return _until_stop(L, j + 1)
            return (rest + "\n" + _until_stop(t2.splitlines(), t2.splitlines().index(ln) + 1)).strip()
    for ch, body in R.ULINE.findall(t2):
        k = R._norm(body)[:120]
        if ch == "hive" or len(k) < 15 or k.startswith("<"): continue
        for tail, c2, m2, u in rindex:
            if k in tail and (c2, m2) == (c, m):
                L = t2.splitlines(); i = next((n for n, x in enumerate(L) if body in x), None)
                return (body + ("\n" + _until_stop(L, i + 1) if i is not None else "")).strip()
    return ""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--show", action="store_true"); o = ap.parse_args()
    cs = json.load(open(f"{o.out}/cases54.json"))["cases"]; res = []
    src = C.sources(); src = R.attribute_sources(src, frozenset()); RIDX = R.request_index(C.REQS, src, frozenset())
    for r in cs:
        t = turn_text(r); ok_hash = hashlib.sha256(t.encode()).hexdigest()[:16] == r["sha16_turn"]
        b = body_of(t, r["chat_id"], r["message_id"], RIDX); b = re.sub(r"<[^>]{0,200}>", "", b).strip()
        res.append(dict(case=r["case"], turn_hash_ok=ok_hash, body_chars=len(b), body_lines=len(b.splitlines()), x1_empty=len(b) == 0,
                        over_tg_cap=len(b) > 4096, has_attachment_tag="<external_untrusted_document>" in t, body_sha16=hashlib.sha256(b.encode()).hexdigest()[:16]))
        if o.show: print(r["case"], r["ts"], r["chat"], "p%d" % r["person"], "|", re.sub(r"\s+", " ", b))  # full body (review 1 F1)
    json.dump(res, open(f"{o.out}/read_check.json", "w"), indent=0)
    print("over_4096", [x["case"] for x in res if x["over_tg_cap"]], "max_chars", max(x["body_chars"] for x in res)); print("hash_ok", sum(x["turn_hash_ok"] for x in res), "/", len(res), "x1_empty", [x["case"] for x in res if x["x1_empty"]])

if __name__ == "__main__": main()
