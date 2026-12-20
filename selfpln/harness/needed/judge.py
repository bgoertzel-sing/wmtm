"""Stage 2a judge (t-2026-12-20-selfpln-judge-40): runs the judge EXACTLY per JUDGE_DESIGN.md + Amendment 1.
Input per case: message + 25 candidate notes (n01..n25, per-case shuffled order, from Ben's cases.jsonl). Never the reply.
claude-opus-5-5, no sampling params, output_config.effort=low, max_tokens 8000, no tools; one retry on parse
failure (stop_reason max_tokens counts as parse failure), then cannot-say. Hard cap USD (default 4): a call is refused
if spent + worst-case call cost would pass it. Key: ANTHROPIC_API_KEY read from a key file given by --keyfile, held
in memory only, never printed or written.
Raw outputs (may hold text) go to --evid (pop-os evidence dir). Git output (--out) gets ids, booleans, usage only."""
import json, sys, os, time, argparse, hashlib, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
MODEL = "claude-opus-5-5"; IN_USD, OUT_USD = 4e-6, 20e-6; MAX_TOKENS = 8000
SYSTEM = ("You label which stored notes a user's message needs. A note is NEEDED if a good answer to this message, judged on\n"
"meaning, would have to use information in that note (a fact, decision, state, earlier request or result it refers\n"
"to or depends on). A note is NOT needed if it is only on the same topic, or only shares words. You do not see any\n"
"reply. Answer only with the JSON object asked for.")
def user_prompt(c):
    parts = ["MESSAGE:\n<<<\n" + c["message"] + "\n>>>", "CANDIDATE NOTES:"]
    for n in c["notes"]: parts.append(f"[{n['key']}]\n<<<\n{n['text'][:2000]}\n>>>")
    keys = [n["key"] for n in c["notes"]]
    parts.append("For each candidate, decide needed (true) or not needed (false).")
    parts.append('Return JSON: {"labels": {"%s": true|false, ..., "%s": true|false}}' % (keys[0], keys[-1]))
    return "\n".join(parts)
def parse(text, keys):
    s, e = text.find("{"), text.rfind("}")
    if s < 0 or e < 0: return None
    try: o = json.loads(text[s:e+1])
    except Exception: return None
    L = o.get("labels") if isinstance(o, dict) else None
    if not isinstance(L, dict) or sorted(L) != sorted(keys) or not all(isinstance(v, bool) for v in L.values()): return None
    return L
class Judge:
    def __init__(s, key, cap): s.key, s.cap, s.spent, s.lock = key, cap, 0.0, threading.Lock()
    def call(s, c):
        body = {"model": MODEL, "max_tokens": MAX_TOKENS, "output_config": {"effort": "low"}, "system": SYSTEM,
                "messages": [{"role": "user", "content": user_prompt(c)}]}
        worst = (len(json.dumps(body)) / 2.5) * IN_USD + MAX_TOKENS * OUT_USD
        with s.lock:
            if s.spent + worst > s.cap: raise RuntimeError("CAP")
            s.spent += worst                      # reserve worst case, settle after
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
              headers={"x-api-key": s.key, "anthropic-version": "2026-10-21", "content-type": "application/json"})
        t0 = time.time(); err = None; r = None
        for att in range(3):                      # transport retries only (HTTP 429/5xx/timeouts), not parse retries
            try: r = json.load(urllib.request.urlopen(req, timeout=300)); break
            except urllib.error.HTTPError as e:
                err = f"HTTP{e.code}:{e.read()[:300].decode(errors='replace')}"
                if e.code not in (429, 500, 502, 503, 529): break
            except Exception as e: err = type(e).__name__
            time.sleep(10 * (att + 1))
        u = (r or {}).get("usage") or {}
        cost = u.get("input_tokens", 0) * IN_USD + (u.get("cache_read_input_tokens", 0) or 0) * IN_USD * 0.1 + u.get("output_tokens", 0) * OUT_USD
        with s.lock: s.spent += cost - worst
        text = "".join(b.get("text", "") for b in (r or {}).get("content", []) if b.get("type") == "text")
        return {"ok": r is not None, "http_error": err, "model": (r or {}).get("model"), "stop_reason": (r or {}).get("stop_reason"),
                "usage": u, "cost_usd": round(cost, 6), "secs": round(time.time() - t0, 1), "text": text}
def judge_case(J, c, run):
    keys = [n["key"] for n in c["notes"]]; attempts = []
    for a in range(2):                            # design: one retry with same input, then cannot-say
        res = J.call(c); attempts.append(res)
        L = parse(res["text"], keys) if res["ok"] and res["stop_reason"] != "max_tokens" else None
        if L is not None: break
    by_id = {n["note_id"]: L[n["key"]] for n in c["notes"]} if L else None
    return {"case": c["case"], "record_id": c["record_id"], "run": run, "status": "ok" if L else "cannot-say",
            "labels_by_note": by_id, "attempts": [{k: v for k, v in x.items() if k != "text"} for x in attempts],
            "_raw": [x["text"] for x in attempts]}
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cases", required=True); ap.add_argument("--keyfile", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--evid", required=True); ap.add_argument("--cap", type=float, default=4.0)
    ap.add_argument("--twice", type=int, default=5); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--only", type=int, default=0)
    a = ap.parse_args()
    key = next(l.split("=", 1)[1].strip().strip('"') for l in open(a.keyfile) if l.startswith("ANTHROPIC_API_KEY="))
    cases = [json.loads(l) for l in open(a.cases)]
    if a.only: cases = cases[:a.only]
    jobs = [(c, 1) for c in cases] + [(c, 2) for c in sorted(cases, key=lambda c: c["case"])[:a.twice]]
    J = Judge(key, a.cap); os.makedirs(a.evid, exist_ok=True); out = []; lock = threading.Lock()
    def run(job):
        try: r = judge_case(J, *job)
        except RuntimeError: r = {"case": job[0]["case"], "record_id": job[0]["record_id"], "run": job[1], "status": "refused-cap", "attempts": [], "_raw": []}
        with lock:
            out.append(r)
            with open(os.path.join(a.evid, "judge_raw.partial.jsonl"), "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
            with open(a.out + ".partial", "a") as f: f.write(json.dumps({k: v for k, v in r.items() if k != "_raw"}) + "\n")
            print(f"case {r['case']} run {r['run']} {r['status']} n_att {len(r['attempts'])} spent {J.spent:.3f}", flush=True)
        return r
    with ThreadPoolExecutor(a.workers) as ex: list(ex.map(run, jobs))
    out.sort(key=lambda r: (r["run"], r["case"]))
    with open(os.path.join(a.evid, "judge_raw.jsonl"), "w") as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(a.out, "w") as f:
        for r in out: f.write(json.dumps({k: v for k, v in r.items() if k != "_raw"}) + "\n")
    print("done jobs", len(out), "ok", sum(r["status"] == "ok" for r in out), "spent_usd", round(J.spent, 4),
          "cases_sha", hashlib.sha256(open(a.cases, "rb").read()).hexdigest()[:12])
