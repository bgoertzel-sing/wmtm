"""tools/m03_replay.py - M-03 (ii) / M-11 replay and shadow on a frozen WMTM state (t-2026-11-30-wmtm-m03-promotion).

Usage: python3 tools/m03_replay.py <snapshot.json> <journal.metta> --repo DIR [--turns N] [--auto K] [--seed S]
           [--p-echo P] [--set key=value ...] [--pc-run TURN:ADMIT_JSON ...] [--out FILE] [--private-out FILE]

Same driver as tools/m02_replay.py (real wmtm.api.WMTM of --repo, one fresh instance per turn, N user turns each
followed by K automated fast-path turns, frozen clock 60 s per turn, seeded synthetic turn script, every WMTM_* env
var cleared, reasoner off so no worker is launched and no parse call is made).  The journal is read from a COPY; the
driver's journal object never writes anywhere: append() only records what would have been written (kind, id, sha256).

--pc-run TURN:ADMIT_JSON (shadow): before user turn TURN, a frozen PeTTaChainer run (an admit.json, e.g. from the S1
shadow bundle) is admitted through the production path pc_admit.admit_on_snapshot (gate, trivial filter, caps, known
and forgotten checks) on the persisted state, with spec_ts set to the frozen clock.  Its source notes that are not
resident are first recalled into WMTM from the journal copy (store.admit as 'recalled', as recall would on a turn about
them; capacity overflow is logged as usual).

Output (--out, one JSON object, ids and numbers only): every would-be write (turn, kind, id, sha256 of the MeTTa), the
eviction-time decisions (id, reason, utility, age, source type, reasoner, rules, sources, content sha256), eviction
order, final per-item utility, final writeback state (written ids, pending ids) and the final state sha256.
--private-out (mode 600): the same decisions with item content and the PeTTaChainer goal/proof (note text: keep private).
"""
import argparse, hashlib, json, os, random, re, shutil, sys, tempfile, time as _time

NEUTRAL = "Thanks, that is noted; I will come back to this question a little later today."
_ID = re.compile(r"\(MemoryCluster (wmtm-(?:derived|enrich)-[^\s)]+)\)")


def _text(c):
    """Note text of a recall_bridge.LTMCluster (event_note); '' if none."""
    if c is None:
        return ""
    return str(getattr(c, "event_note", "") or "")


def _sha(s):
    return hashlib.sha256(str(s).encode("utf-8")).hexdigest()


def main(argv=None):
    if os.environ.get("PYTHONHASHSEED") != "0":
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot"); ap.add_argument("journal"); ap.add_argument("--repo", required=True)
    ap.add_argument("--turns", type=int, default=40); ap.add_argument("--auto", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--p-echo", type=float, default=0.4)
    ap.add_argument("--set", action="append", default=[]); ap.add_argument("--pc-run", action="append", default=[])
    ap.add_argument("--out"); ap.add_argument("--private-out")
    a = ap.parse_args(argv)

    for k in list(os.environ):
        if k.startswith("WMTM_"):
            del os.environ[k]
    work = tempfile.mkdtemp(prefix="m03replay-")
    os.chmod(work, 0o700)
    os.environ["WMTM_PARSE_BUDGET_DIR"] = os.path.join(work, "parse_budget")
    sys.path.insert(0, os.path.abspath(a.repo))
    import wmtm
    assert os.path.abspath(wmtm.__file__).startswith(os.path.abspath(a.repo)), wmtm.__file__

    snap_bytes = open(a.snapshot, "rb").read()
    snap = json.loads(snap_bytes)
    items0 = (snap.get("store") or {}).get("items") or {}
    t0 = max([float(v.get("created_at") or 0) for v in items0.values()] + [0.0]) + 60.0
    clock = [t0]
    _time.time = lambda: clock[0]

    from wmtm import context as _ctx
    from wmtm import pc_admit as _pca
    from wmtm import runtime_config as _rc
    from wmtm.api import WMTM, WMTMConfig, resolve_supersedes
    from wmtm.forgetting_log import ForgettingLog
    from wmtm.recall_bridge import parse_journal, RecallBridge
    from wmtm.orchestrator import WMTMOrchestrator
    from wmtm.store import WMTMStore
    from wmtm import writeback as _wb

    state = os.path.join(work, "state"); os.makedirs(state)
    sfile = os.path.join(state, "_wmtm_state.json")
    shutil.copyfile(a.snapshot, sfile)
    flags = {"reasoner": "off"}
    for kv in a.set:
        k, v = kv.split("=", 1)
        flags[k] = json.loads(v)
    json.dump(flags, open(os.path.join(state, "_wmtm_flags.json"), "w"))

    lines = open(a.journal, encoding="utf-8", errors="replace").read().splitlines()
    turn_now = [-1]
    writes = []

    class ListJournal:
        """Read-only view of the journal copy; append() records the would-be write and writes nothing."""
        def read_lines(self):
            return list(lines)

        def append(self, note, supersedes=None, about=None):
            m = _ID.search(str(note))
            writes.append({"turn": turn_now[0], "id": m.group(1) if m else None,
                           "kind": ("promotion" if m and m.group(1).startswith("wmtm-derived-") else
                                    "enrichment" if m else "other"), "sha256": _sha(note)})
            return {"ok": True}

    clusters = parse_journal(resolve_supersedes(lines))
    cl_by_id = clusters if isinstance(clusters, dict) else {getattr(c, "id", None): c for c in clusters}
    bridge = RecallBridge(clusters)
    notes = sorted({_text(c) for c in cl_by_id.values()} - {""})

    evictions, decisions, private = [], [], []
    _orig_record = ForgettingLog.record

    def _rec(self, item, tick):
        evictions.append({"id": item.id, "tick": tick, "src": item.source_type,
                          "utility": round(float(item.utility), 6), "age": item.age})
        return _orig_record(self, item, tick)
    ForgettingLog.record = _rec

    if hasattr(_wb.WritebackManager, "queue_evicted"):           # branch only (M-03); absent on base
        _orig_q = _wb.WritebackManager.queue_evicted

        def _q(self, items, ecfg, cycle):
            out = _orig_q(self, items, ecfg, cycle)
            for c in out:
                it = c.item
                prov = getattr(it, "provenance", None) or {}
                d = {"turn": turn_now[0], "cycle": cycle, "id": it.id, "reason": c.reason,
                     "source_type": it.source_type, "reasoner": prov.get("reasoner"),
                     "utility": round(float(it.utility), 6), "age": int(it.age),
                     "rules": sorted((prov.get("rules") or {}).keys()) if isinstance(prov.get("rules"), dict)
                     else prov.get("rules"),
                     "sources": list(it.derived_from or []), "content_sha256": _sha(it.content),
                     "stv": prov.get("stv"), "run_ts": prov.get("run_ts")}
                decisions.append(d)
                private.append(dict(d, content=it.content, goal=prov.get("goal"), proof=prov.get("proof"),
                                    source_text={s: _text(cl_by_id.get(s))
                                                 for s in (it.derived_from or [])}))
            return out
        _wb.WritebackManager.queue_evicted = _q

    shown_last = []
    _orig_fc = _ctx.format_context

    def _fc(*args, **kw):
        text, shown = _orig_fc(*args, **kw)
        shown_last[:] = list(shown)
        return text, shown
    _ctx.format_context = _fc

    pc_runs = {}
    for spec in a.pc_run:
        t, p = spec.split(":", 1)
        pc_runs.setdefault(int(t), []).append(p)
    pc_info = []
    admitted, admitted_priv = [], []
    shown_derived = {}          # derived id -> number of user turns it was displayed in
    life = {}                   # derived id -> max age / max utility seen after a user turn while resident

    def inject(path, turn):
        doc = json.load(open(path))
        doc["spec_ts"] = doc["ts"] = clock[0] - 10.0
        sdir = os.path.join(work, "shadow_%d_%d" % (turn, len(pc_info))); os.makedirs(sdir)
        json.dump(doc, open(os.path.join(sdir, _pca.ADMIT_FILE), "w"))
        sn = json.load(open(sfile))
        cfg = dict(_rc.resolve(state), shadow_dir=sdir)
        srcs = sorted({s for r in doc.get("results") or [] for s in (r.get("sources") or [])})
        o = WMTMOrchestrator(WMTMStore(capacity=int((sn.get("store") or {}).get("capacity") or 60)),
                             use_goalchainer=False)
        o.restore_state(sn)
        o._sync_eviction_cfg(cfg)
        recalled = 0
        for s in srcs:
            c = cl_by_id.get(s)
            if c is not None and s not in o.store:
                o.store.admit(s, _text(c), source_type="recalled", initial_sti=10.0)
                recalled += 1
        o._log_capacity_evictions()
        new = o.snapshot_state()
        for k in ("store", "utility", "forgetting_log", "writeback"):
            if k in new:
                sn[k] = new[k]
        before = set((sn.get("store") or {}).get("items") or {})
        info = _pca.admit_on_snapshot(sn, cfg, now=clock[0])
        json.dump(sn, open(sfile, "w"))
        for iid, it in ((sn.get("store") or {}).get("items") or {}).items():
            if iid in before or it.get("source_type") != "derived":
                continue
            prov = it.get("provenance") or {}
            rec = {"turn": turn, "id": iid, "content_sha256": _sha(it.get("content", "")),
                   "rules": sorted(prov["rules"].keys()) if isinstance(prov.get("rules"), dict) else prov.get("rules"),
                   "sources": list(it.get("derived_from") or []), "stv": prov.get("stv"),
                   "sti": round(float((it.get("attention") or {}).get("sti") or 0), 4)}
            admitted.append(rec)
            admitted_priv.append(dict(rec, content=it.get("content", ""), goal=prov.get("goal"), proof=prov.get("proof"),
                                      source_text={s: _text(cl_by_id.get(s)) for s in (it.get("derived_from") or [])}))
        pc_info.append({"turn": turn, "run": os.path.relpath(path, os.path.dirname(os.path.dirname(os.path.dirname(path))))
                        if path.count("/") >= 3 else path, "admit_sha256": _sha(open(path).read()),
                        "sources": len(srcs), "recalled": recalled, "admitted": info.get("admitted"),
                        "skipped": info.get("skipped"), "dropped": info.get("dropped")})

    rnd = random.Random(a.seed)
    reply = None
    cap = int((snap.get("store") or {}).get("capacity") or 60)
    for t in range(a.turns):
        turn_now[0] = t
        for p in pc_runs.get(t, []):
            inject(p, t)
        m = WMTM(WMTMConfig(state_dir=state, journal=ListJournal(), reasoner="off", use_pln=False, capacity=cap,
                            journal_refresh_interval=1e12))
        m._recall_bridge, m._journal_clusters, m._last_refresh = bridge, clusters, clock[0]
        m._ensure_store_ready()
        res = [i.content for i in sorted(m.orchestrator.store.get_active_set(), key=lambda i: i.id)]
        pool = res if (res and rnd.random() < 0.5) else notes
        user = str(rnd.choice(pool))[:300] if pool else "what do you remember?"
        m.observe({"user": user, "assistant": reply})
        shown_last[:] = []
        m.context_for(user)
        by_id = {i.id: i for i in m.orchestrator.store.get_active_set()}
        for iid in shown_last:
            if iid in by_id and by_id[iid].source_type == "derived":
                shown_derived[iid] = shown_derived.get(iid, 0) + 1
        for iid, it in by_id.items():
            if it.source_type == "derived":
                lf = life.setdefault(iid, {"max_age": 0, "max_utility": 0.0})
                lf["max_age"] = max(lf["max_age"], int(it.age)); lf["max_utility"] = max(lf["max_utility"], round(float(it.utility), 4))
        echo = [i for i in shown_last if i in by_id]
        reply = by_id[rnd.choice(echo)].content if (echo and rnd.random() < a.p_echo) else NEUTRAL
        clock[0] += 60.0
        for _ in range(a.auto):
            WMTM(WMTMConfig(state_dir=state, journal=ListJournal(), reasoner="off", use_pln=False)).context_for("")
            clock[0] += 60.0

    final_bytes = open(sfile, "rb").read()
    fin = json.loads(final_bytes)
    o = WMTMOrchestrator(WMTMStore(capacity=cap), use_goalchainer=False)
    o.restore_state(fin)
    recs = fin.get("utility", {}).get("records", {})
    final = {}
    for it in sorted(o.store.get_active_set(), key=lambda i: i.id):
        r = recs.get(it.id, {})
        final[it.id] = {"src": it.source_type, "age": it.age, "utility": round(float(it.utility), 6),
                        "sti": round(float(it.attention.sti), 6), "use": r.get("use_count", 0),
                        "miss": r.get("miss_count", 0), "reasoner": (it.provenance or {}).get("reasoner")}
    wbs = fin.get("writeback") or {}
    pb = os.environ["WMTM_PARSE_BUDGET_DIR"]
    n_parse = sum(len(f) for _r, _d, f in os.walk(pb)) if os.path.isdir(pb) else 0
    out = {"snapshot_sha256": hashlib.sha256(snap_bytes).hexdigest(), "flags": flags, "turns": a.turns,
           "auto": a.auto, "seed": a.seed, "p_echo": a.p_echo, "start_cycle": snap.get("cycle"),
           "end_cycle": fin.get("cycle"), "pc_runs": pc_info, "admitted": admitted,
           "shown_derived": shown_derived, "derived_life": life, "writes": writes, "decisions": decisions,
           "eviction_order": evictions, "final": final,
           "final_writeback": {"written": wbs.get("written"), "pending": [p.get("id") for p in wbs.get("pending") or []]}
           if wbs else None,
           "state_has_writeback_key": "writeback" in fin,
           "final_state_sha256": hashlib.sha256(final_bytes).hexdigest(),
           "final_utility_records_sha256": hashlib.sha256(json.dumps(recs, sort_keys=True).encode()).hexdigest(),
           "parse_budget_files": n_parse}
    # structural check (sanity gate): every turn persisted and advanced the cycle; every write has an id
    if not isinstance(fin.get("cycle"), int) or fin["cycle"] - int(snap.get("cycle") or 0) != a.turns * (1 + a.auto):
        print("m03_replay: REFUSED: cycle %r -> %r, expected +%d" % (snap.get("cycle"), fin.get("cycle"),
                                                                    a.turns * (1 + a.auto)), file=sys.stderr)
        return 3
    if any(w["id"] is None for w in writes):
        print("m03_replay: REFUSED: a write without a wmtm-derived/enrich id", file=sys.stderr)
        return 4
    s = json.dumps(out, sort_keys=True)
    if a.out:
        open(a.out, "w").write(s + "\n")
    else:
        print(s)
    if a.private_out:
        fd = os.open(a.private_out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            json.dump({"decisions": private, "admitted": admitted_priv}, fh)
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
