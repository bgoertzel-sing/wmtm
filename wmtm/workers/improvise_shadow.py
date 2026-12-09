"""Improvise shadow worker (t-2026-12-09-wmtm-improvise-shadow):
``python -m wmtm.workers.improvise_shadow [--config C] [--n N] [--store D]``.

Re-parses the notes the live sentence feed has finished (<semparse_dir>/sent1/parsed.jsonl, opened read-only) with
the parser's ``--mode improvise`` into a store of its own (``improvise_shadow_dir``, default
<runtime_dir>/improvise_shadow).  The live path is untouched: the live parsed.jsonl, cache and share are never
written; every call is reserved in the TASK share (parse_budget.ParseBudget("task")), which refuses a store inside
the live semparse dir.  Off unless the flag ``improvise_shadow`` is on.

Per block (one doc): sentence k is parsed only after sentence k-1 has a stored improvise reply, with the earlier
improvise replies as its context (tmpl.blocks.walk / context_section, mode="improvise").  Stops on: STOP file,
a full task share, a limit error (429 / quota), and structural failures (reply mode != improvise, reply prompt sha
!= pin, the first call of a run not a valid catalog reply = canary).
"""
import argparse, json, os, sys, time

from wmtm import runtime_config as rc

MODE = "improvise"
STORE_SUB = "improvise_shadow"


def store_dir(cfg):
    return cfg.get("improvise_shadow_dir") or os.path.join(cfg["runtime_dir"], STORE_SUB)


def check_store(store, cfg):
    """Refuse a store inside the live semparse dir (or the live parse dir): the shadow never writes there."""
    from wmtm.parse_budget import _inside, LiveDirWriteRefused
    for root in (cfg.get("semparse_dir"), cfg.get("parse_live_dir")):
        if root and _inside(store, root):
            raise LiveDirWriteRefused("improvise shadow store %s inside live dir %s" % (store, root))
    return store


def live_rows(path, docs=None):
    """The live feed's finished sentence rows (reply dropped), last row per id; read-only.  docs: keep only the
    docs most recently finished (by last appearance in the file), newest doc first."""
    out = {}
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:          # read-only
        for line in fh:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            rep = r.get("reply")
            if not (rep and not rep.get("error") and isinstance(rep.get("response"), dict)):
                continue
            out.pop(r["id"], None)
            out[r["id"]] = {k: v for k, v in r.items() if k != "reply"}
    rows = list(out.values())
    if docs is None:
        return rows
    order = []
    for r in reversed(rows):
        d = r.get("doc") if r.get("doc") is not None else r["id"]
        if d not in order:
            order.append(d)
    keep = {d: i for i, d in enumerate(order[:max(0, int(docs))])}
    sel = [r for r in rows if (r.get("doc") if r.get("doc") is not None else r["id"]) in keep]
    return sorted(sel, key=lambda r: (keep[r.get("doc") if r.get("doc") is not None else r["id"]], r.get("sent") or 0))


def _jl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


class Stop(Exception):
    pass


def run(rows, parse_fn, B, store, n=None, prompt_sha=None, prompt_body_sha=None, manifest_id=None,
        max_attempts=2, limit_re=None, clock=time.time, log=None):
    """Parse up to n calls of the shadow's backlog.  -> {"calls": [...], "stop": reason or None, "done": bool}."""
    from wmtm.parse_budget import ShareFull
    if limit_re is None:
        from wmtm.semparse_sentence import LIMIT as limit_re
    os.makedirs(store, exist_ok=True)
    out, calls_path = os.path.join(store, "parsed.jsonl"), os.path.join(store, "calls.jsonl")
    log = log or (lambda m: None)
    calls, made = [], 0

    def stop(why):
        raise Stop(why)

    try:
        for block in B.blocks_of(rows):
            while True:
                replies = B.read_replies(out)
                prior, row = B.walk(block, replies, mode=MODE)
                if row is None:
                    break
                tried = sum(1 for c in _jl(calls_path) if c["id"] == row["id"])
                if tried >= max_attempts:
                    log("%s gave up after %d attempts" % (row["id"], tried)); break
                if n is not None and made >= n:
                    stop("n=%d calls made" % n)
                if os.path.exists(os.path.join(store, "STOP")):
                    stop("STOP file present")
                k = len(prior) + 1
                context = B.context_section([{"k": p["k"], "text": p["text"], "instances": p["instances"]}
                                             for p in prior])
                parse_fn.call_ids[:] = []
                t0 = clock(); err = None
                try:
                    rec = parse_fn(row["text"], row["id"], context or None)
                except ShareFull as exc:
                    stop("share_full: %s" % str(exc)[:160])
                except Exception as exc:
                    err = (str(exc).splitlines() or [type(exc).__name__])[0][:300]
                    rec = {"item": {"id": row["id"], "text": row["text"]}, "response": None,
                           "error": "request failed: " + err, "mode": MODE}
                made += 1
                rec["prompt_body_sha256"] = prompt_body_sha; rec["manifest_id"] = manifest_id
                rec["block"] = {"doc": row.get("doc"), "k": k, "available_from": k}
                with open(out, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({**row, "reply": rec}, ensure_ascii=False) + "\n")
                ok = B._good(rec)
                c = {"ts": t0, "doc": row.get("doc"), "id": row["id"], "k": k, "call_ids": list(parse_fn.call_ids),
                     "secs": round(clock() - t0, 1), "ok": ok, "mode": rec.get("mode"),
                     "context_chars": len(context), "n_improvised": len(rec.get("improvised") or []),
                     "error": (rec.get("error") or "")[:160] if not ok else None}
                with open(calls_path, "a") as fh:
                    fh.write(json.dumps(c) + "\n")
                calls.append(c)
                log("%s k=%d ok=%s mode=%s impro=%d err=%s" % (row["id"], k, ok, c["mode"], c["n_improvised"], c["error"]))
                if limit_re.search(str(err or "")) or limit_re.search(str(rec.get("error") or "")):
                    stop("limit error: " + str(err or rec.get("error"))[:160])
                if ok and (rec.get("mode") or "default") != MODE:
                    stop("structural: reply mode %r != %r" % (rec.get("mode"), MODE))
                if ok and prompt_sha and rec.get("prompt_sha256") and rec["prompt_sha256"] != prompt_sha:
                    stop("structural: reply prompt sha %s != pin" % rec["prompt_sha256"][:12])
                if len(calls) == 1 and not (ok and (rec.get("response") or {}).get("instances") is not None):
                    stop("canary: first call not a valid catalog reply (%s)" % c["error"])
    except Stop as s:
        return {"calls": calls, "stop": str(s), "done": False}
    return {"calls": calls, "stop": None, "done": True}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--state-dir", default=None, help="bot memory dir: read its _wmtm_flags.json (the live switch)")
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--store", default=None)
    ap.add_argument("--docs", type=int, default=None, help="only the N docs the live feed finished most recently")
    ap.add_argument("--baseline", default=None, help="JSON list of docs to skip (the docs already finished at shadow start)")
    a = ap.parse_args(argv)
    cfg = rc.load_worker_config(a.config) if a.config else rc.resolve(a.state_dir)
    status = {"ts": time.time(), "pid": os.getpid(), "mode": MODE}
    if not cfg.get("improvise_shadow"):
        print(json.dumps(dict(status, status="off"))); return 0
    store = check_store(os.path.abspath(a.store or store_dir(cfg)), cfg)
    os.makedirs(store, exist_ok=True)
    try:
        from wmtm import semparse_catalog as SC, semparse_sentence as SS
        from wmtm.parse_budget import ParseBudget
        hitl = SS.require_pin(SC.hitl_root(cfg.get("semparse_hitl") or None))
        prompt = SC.prompt_path(hitl)
        if not os.path.exists(os.path.join(hitl, "templates", "modes", MODE + ".txt")):
            raise FileNotFoundError("hitl checkout has no templates/modes/%s.txt" % MODE)
        B, S, MF = SS.upstream(hitl)
        stale = S.stale_prompt(prompt)
        if stale:
            raise RuntimeError("prompt stale: %s" % str(stale)[:200])
        with open(prompt, encoding="utf-8") as fh:
            body_sha = S.prompt_body_sha(fh.read())
        budget = ParseBudget("task", cfg=cfg, own_log=os.path.join(store, "parse_log.jsonl"), cache_dir=store)
        if budget.remaining() <= 0:
            status.update(status="share_full", share=budget.status()); return _finish(store, status, cfg, 0)
        parse_fn = SS.gateway_parse_fn(hitl, prompt, budget, env_file=cfg.get("llm_env_file") or None,
                                       workdir=os.path.join(store, "provider"),
                                       meta={"tool": "improvise_shadow", "mode": MODE})
        parse_fn.args.mode = MODE          # this worker's own args; the live parse_fn never sees it
        rows = live_rows(SS.parsed_path(cfg), docs=a.docs)
        if a.baseline:
            with open(a.baseline, encoding="utf-8") as fh:
                skip = set(json.load(fh))
            rows = [r for r in rows if (r.get("doc") if r.get("doc") is not None else r["id"]) not in skip]
        res = run(rows, parse_fn, B, store, n=a.n, prompt_body_sha=body_sha, manifest_id=MF.current_id(),
                  log=lambda m: print(m, flush=True))
        status.update(status="stopped" if res["stop"] else "done", stop=res["stop"], calls=len(res["calls"]),
                      ok=sum(1 for c in res["calls"] if c["ok"]), live_rows=len(rows), share=budget.status(),
                      model=parse_fn.model)
        return _finish(store, status, cfg, 0)
    except Exception as e:
        status.update(status="error", error=("%s: %s" % (type(e).__name__, e))[:300])
        return _finish(store, status, cfg, 5)


def _finish(store, status, cfg, code):
    status["end_ts"] = time.time()
    rc.append_jsonl(os.path.join(store, "worker_runs.jsonl"), status, cfg.get("jsonl_max_bytes"))
    print(json.dumps(status)); return code


if __name__ == "__main__":
    sys.exit(main())
