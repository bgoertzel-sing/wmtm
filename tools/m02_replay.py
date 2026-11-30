"""tools/m02_replay.py - M-02 usefulness replay on a frozen WMTM state (t-2026-11-30-wmtm-m02-usefulness).

Usage: python3 tools/m02_replay.py <snapshot.json> <journal.metta> <flag 0|1> --repo DIR [--turns N] [--auto K]
                                   [--seed S] [--p-echo P] [--set key=value ...] [--out FILE]

Restores <snapshot.json> (an orchestrator snapshot_state(), e.g. _wmtm_state.json) into a scratch state dir and
drives the real wmtm.api.WMTM of --repo (base or branch checkout) through N user turns, each followed by K automated
fast-path turns, one fresh WMTM instance per turn (how Iter runs a transform).  The flags file holds
usefulness_signal=<flag>, reasoner=off (no reasoner, no parse calls) and any --set key=value; every WMTM_* env var
is cleared.  time.time() is a frozen clock (60 s per turn), so runs are deterministic.

The turn script is seeded: the user message is the text of a resident item or of a journal note (seeded choice); the
assistant reply passed to the next observe() is, with probability P, the text of one item shown in the previous
turn (an echo), else a fixed neutral sentence.  This is a synthetic driver over a real frozen state, not a recorded
conversation.

Output (one JSON object): eviction order (forgetting-log records written during the replay), final utility records,
items crossing each writeback / promotion threshold (final and ever, after any user turn), sha256 of the final state
file, and the number of parse-budget files written.  Ids and numbers only: no note text is ever written.
"""
import argparse, hashlib, json, os, random, shutil, sys, tempfile, time as _time

THRESHOLDS = {   # name: (source types, min age, min utility)
    "code_writeback_recalled": (("recalled",), 30, 2.0),            # WritebackManager min_age/min_utility
    "code_promotion_derived": (("derived", "asserted"), 15, 1.5),   # WritebackManager derived_min_*
    "s10_writeback_M03": (("recalled",), 10, 3.0),                  # s10 writeback_utility_threshold / survival
    "s10_promotion_M11": (("derived", "asserted"), 20, 5.0),        # s10 promotion_utility_threshold / survival
    "s7_1b_min_utility_2": (None, 0, 2.0),                          # s10 min_utility (M-05 eviction_min_utility)
    "forgetting_min_utility_0_5": (None, 0, 0.5),                   # ForgettingPolicy.min_utility (pre-M-05)
}
NEUTRAL = "Thanks, that is noted; I will come back to this question a little later today."


def _crossing(items):
    out = {}
    for name, (types, age, util) in THRESHOLDS.items():
        out[name] = sorted(i.id for i in items
                           if (types is None or i.source_type in types) and i.age >= age and i.utility >= util)
    return out


def main(argv=None):
    if os.environ.get("PYTHONHASHSEED") != "0":     # set iteration order feeds float sums: pin it
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot"); ap.add_argument("journal"); ap.add_argument("flag", type=int, choices=(0, 1))
    ap.add_argument("--repo", required=True)
    ap.add_argument("--turns", type=int, default=40); ap.add_argument("--auto", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--p-echo", type=float, default=0.4)
    ap.add_argument("--set", action="append", default=[]); ap.add_argument("--out")
    ap.add_argument("--state-out", help="copy the final state file here (holds note text: keep it private)")
    ap.add_argument("--reset-legacy", action="store_true",
                    help="analysis only: zero use/miss/inferred counts in the restored snapshot first (what the "
                         "flag-on scores look like without pre-M-02 display-uses carried over)")
    a = ap.parse_args(argv)

    for k in list(os.environ):
        if k.startswith("WMTM_"):
            del os.environ[k]
    work = tempfile.mkdtemp(prefix="m02replay-")
    os.environ["WMTM_PARSE_BUDGET_DIR"] = os.path.join(work, "parse_budget")
    sys.path.insert(0, os.path.abspath(a.repo))
    import wmtm
    assert os.path.abspath(wmtm.__file__).startswith(os.path.abspath(a.repo)), wmtm.__file__

    snap_bytes = open(a.snapshot, "rb").read()
    snap = json.loads(snap_bytes)
    items = (snap.get("store") or {}).get("items") or {}
    t0 = max([float(v.get("created_at") or 0) for v in items.values()] + [0.0]) + 60.0
    clock = [t0]
    _time.time = lambda: clock[0]

    from wmtm import context as _ctx
    from wmtm.api import WMTM, WMTMConfig
    from wmtm.forgetting_log import ForgettingLog
    from wmtm.recall_bridge import parse_journal, RecallBridge
    from wmtm.api import resolve_supersedes

    state = os.path.join(work, "state"); os.makedirs(state)
    shutil.copyfile(a.snapshot, os.path.join(state, "_wmtm_state.json"))     # not the source's mode (may be 0400)
    if a.reset_legacy:
        s2 = json.loads(snap_bytes)
        for r in ((s2.get("utility") or {}).get("records") or {}).values():
            r.update(use_count=0, miss_count=0, inferred_from_count=0, last_use_tick=0)
        for it in ((s2.get("store") or {}).get("items") or {}).values():
            it["utility"] = 0.0
        json.dump(s2, open(os.path.join(state, "_wmtm_state.json"), "w"))
    flags = {"usefulness_signal": bool(a.flag), "reasoner": "off"}
    for kv in a.set:
        k, v = kv.split("=", 1)
        flags[k] = json.loads(v)
    json.dump(flags, open(os.path.join(state, "_wmtm_flags.json"), "w"))

    lines = open(a.journal, encoding="utf-8", errors="replace").read().splitlines()

    class ListJournal:
        def read_lines(self):
            return list(lines)

        def append(self, note, supersedes=None, about=None):
            return {"ok": True}

    clusters = parse_journal(resolve_supersedes(lines))
    bridge = RecallBridge(clusters)
    notes = sorted({str(getattr(c, "content", "") or "") for c in (clusters.values() if isinstance(clusters, dict)
                                                                  else clusters)} - {""})

    evictions = []
    _orig_record = ForgettingLog.record

    def _rec(self, item, tick):
        evictions.append({"id": item.id, "tick": tick, "src": item.source_type,
                          "utility": round(float(item.utility), 6), "age": item.age})
        return _orig_record(self, item, tick)
    ForgettingLog.record = _rec

    shown_last = []
    _orig_fc = _ctx.format_context

    def _fc(*args, **kw):
        text, shown = _orig_fc(*args, **kw)
        shown_last[:] = list(shown)
        return text, shown
    _ctx.format_context = _fc

    rnd = random.Random(a.seed)
    ever = {k: set() for k in THRESHOLDS}
    reply = None
    m = None
    for t in range(a.turns):
        m = WMTM(WMTMConfig(state_dir=state, journal=ListJournal(), reasoner="off", use_pln=False,
                            capacity=int((snap.get("store") or {}).get("capacity") or 60),
                            journal_refresh_interval=1e12))
        m._recall_bridge, m._journal_clusters, m._last_refresh = bridge, clusters, clock[0]
        m._ensure_store_ready()
        res = [i.content for i in sorted(m.orchestrator.store.get_active_set(), key=lambda i: i.id)]
        pool = res if (res and rnd.random() < 0.5) else notes
        user = str(rnd.choice(pool))[:300] if pool else "what do you remember?"
        m.observe({"user": user, "assistant": reply})
        shown_last[:] = []
        m.context_for(user)
        for k, ids in _crossing(m.orchestrator.store.get_active_set()).items():
            ever[k].update(ids)
        by_id = {i.id: i for i in m.orchestrator.store.get_active_set()}
        echo = [i for i in shown_last if i in by_id]
        reply = by_id[rnd.choice(echo)].content if (echo and rnd.random() < a.p_echo) else NEUTRAL
        clock[0] += 60.0
        for _ in range(a.auto):
            WMTM(WMTMConfig(state_dir=state, journal=ListJournal(), reasoner="off", use_pln=False)).context_for("")
            clock[0] += 60.0

    final_bytes = open(os.path.join(state, "_wmtm_state.json"), "rb").read()
    if a.state_out:
        open(a.state_out, "wb").write(final_bytes)
    fin = json.loads(final_bytes)
    from wmtm.orchestrator import WMTMOrchestrator
    from wmtm.store import WMTMStore
    o = WMTMOrchestrator(WMTMStore(capacity=60), use_goalchainer=False)
    o.restore_state(fin)
    recs = fin.get("utility", {}).get("records", {})
    final = {}
    for it in sorted(o.store.get_active_set(), key=lambda i: i.id):
        r = recs.get(it.id, {})
        final[it.id] = {"src": it.source_type, "age": it.age, "utility": round(float(it.utility), 6),
                        "sti": round(float(it.attention.sti), 6), "lti": round(float(it.attention.lti), 6),
                        "use": r.get("use_count", 0), "miss": r.get("miss_count", 0),
                        "shown": r.get("shown_count", 0), "inferred": r.get("inferred_from_count", 0)}
    pb = os.environ["WMTM_PARSE_BUDGET_DIR"]
    n_parse = sum(len(f) for _r, _d, f in os.walk(pb)) if os.path.isdir(pb) else 0
    out = {"snapshot_sha256": hashlib.sha256(snap_bytes).hexdigest(), "flag": a.flag, "flags": flags,
           "turns": a.turns, "auto": a.auto, "seed": a.seed, "p_echo": a.p_echo,
           "start_cycle": snap.get("cycle"), "end_cycle": fin.get("cycle"),
           "eviction_order": evictions, "final": final,
           "crossing_final": _crossing(o.store.get_active_set()),
           "crossing_ever": {k: sorted(v) for k, v in ever.items()},
           "final_state_sha256": hashlib.sha256(final_bytes).hexdigest(),
           "final_utility_records_sha256": hashlib.sha256(json.dumps(recs, sort_keys=True).encode()).hexdigest(),
           "parse_budget_files": n_parse}
    # structural check (sanity gate): every turn must have persisted and advanced the cycle
    if not isinstance(fin.get("cycle"), int) or fin["cycle"] - int(snap.get("cycle") or 0) != a.turns * (1 + a.auto):
        print("m02_replay: REFUSED: cycle %r -> %r, expected +%d" % (snap.get("cycle"), fin.get("cycle"),
                                                                    a.turns * (1 + a.auto)), file=sys.stderr)
        return 3
    s = json.dumps(out, sort_keys=True)
    if a.out:
        open(a.out, "w").write(s + "\n")
    else:
        print(s)
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
