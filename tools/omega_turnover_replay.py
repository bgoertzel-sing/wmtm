"""tools/omega_turnover_replay.py - F4 turnover replay of an omega-collapse transcript (t-2026-12-21-omega-collapse-wmtm-turnover).

Usage: python tools/omega_turnover_replay.py --omega <omega-collapse checkout> --transcript <run>/transcript.jsonl
                                               --state <scratch dir> --out <result.json> [--every 25]

Feeds every transcript record, in order, through omega's own WMTMMemory provider (imported from --omega, not
copied), the way omega_harness/shared.py does: for a main turn (first record of a speaker in a round) the
speaker first calls context_for(speaker, query, hide_round=round if move.hide_current_round), with
query = move.task, or else the previous record's text, or else the topic; then observe(a, rec) for every agent.
Reactions get no context_for.  WMTM is the checkout this file lives in (WMTM_PATH), so the flag under test
comes from the env (WMTM_* vars) or the provider's flags file.  Known limitation: hook.check redo calls are not
in the transcript and are not replayed.
Output: ids, counts, STI numbers and sha256 hashes only; no transcript text is written.
"""
import argparse, hashlib, json, math, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
_RND = re.compile(r"^\[round (\d+)\]")


def snapshot(mem, agent, rnd, window=20):
    orch = mem.mem[agent].orchestrator
    items = list(orch.store.get_active_set()) if orch is not None else []
    rounds = [int(m.group(1)) for it in items for m in [_RND.match(str(it.content))] if m]
    stis = [float(it.attention.sti) for it in items]
    flog = getattr(orch, "forget_log", None) if orch is not None else None
    recs = getattr(flog, "_records", None) if flog is not None else None
    pruned = getattr(flog, "pruned_total", 0) if flog is not None else 0
    return {"round": rnd, "n_items": len(items), "n_with_round": len(rounds),
            "recent": sum(1 for r in rounds if r > rnd - window),
            "max_sti": max(stis) if stis else 0.0, "finite": all(math.isfinite(s) for s in stis),
            "sources": {s: sum(1 for it in items if it.source_type == s) for s in sorted({it.source_type for it in items})},
            "forget_records": (len(recs) + pruned) if recs is not None else None,
            "forget_last50_median_age": (sorted(r.age_at_eviction for r in list(recs)[-50:])[len(list(recs)[-50:]) // 2]
                                         if recs else None),
            "forget_last50_max_final_sti": (max(float(r.final_sti) for r in list(recs)[-50:]) if recs else None),
            "forget_last50_sources": ({s: sum(1 for r in list(recs)[-50:] if r.source_type == s)
                                       for s in sorted({r.source_type for r in list(recs)[-50:]})} if recs else {}),
            # review-1 F1 check: forget records evicted at age 0 with final STI <= 10 (admit evicted same call)
            "forget_age0_sti_le10": (sum(1 for r in recs if r.age_at_eviction == 0 and float(r.final_sti) <= 10.0)
                                     if recs is not None else None),
            "forget_retained": (len(recs) if recs is not None else None),
            "ids_sha256": hashlib.sha256("\n".join(sorted(it.id for it in items)).encode()).hexdigest()}


def _instrument():
    """Count-only wrappers on WMTMStore.admit and RecallBridge.recall (keyed by store id); no behaviour change."""
    from wmtm.store import WMTMStore
    from wmtm import recall_bridge as _rbm
    import sys as _sys
    stats = {}
    orig_admit, orig_recall = WMTMStore.admit, _rbm.RecallBridge.recall

    def admit(self, item_id, *args, **kw):
        d = stats.setdefault(id(self), {})
        key = "readmit" if item_id in self._items else "new_" + str(kw.get("source_type", "?"))
        d[key] = d.get(key, 0) + 1
        f = _sys._getframe(1)
        ln = "adm:%s:%d" % (Path(f.f_code.co_filename).name, f.f_lineno)
        d[ln] = d.get(ln, 0) + 1
        if kw.get("initial_sti") is not None:
            d[ln + ":sti_max"] = max(d.get(ln + ":sti_max", 0.0), float(kw["initial_sti"]))
        out = orig_admit(self, item_id, *args, **kw)
        c = args[0] if args else kw.get("content")
        d[ln + ":round_tagged"] = d.get(ln + ":round_tagged", 0) + (1 if _RND.match(str(c or "")) else 0)
        return out

    def recall(self, query, store, *args, **kw):
        out = orig_recall(self, query, store, *args, **kw)
        d = stats.setdefault(id(store), {})
        d["recall_calls"] = d.get("recall_calls", 0) + 1
        d["cand"] = d.get("cand", 0) + len(out)
        d["cand_resident"] = d.get("cand_resident", 0) + sum(1 for c in out if c.cluster_id in store)
        return out
    from wmtm.orchestrator import WMTMOrchestrator as _O
    orig_newest, orig_slot = _rbm.RecallBridge.newest_clusters, _O.take_recall_slot

    def newest(self, store, k):
        out = orig_newest(self, store, k)
        _bump(store, "newest_ret", len(out))
        return out

    def slot(self, budget):
        ok = orig_slot(self, budget)
        f = _sys._getframe(1)
        _bump(self.store, "slot_%s:%d" % ("ok" if ok else "refused", f.f_lineno))
        return ok
    _rbm.RecallBridge.newest_clusters, _O.take_recall_slot = newest, slot
    orig_evict, orig_tick, orig_low = WMTMStore.evict, WMTMStore.tick, WMTMStore._evict_lowest_sti

    def _bump(store, key, n=1):
        d = stats.setdefault(id(store), {})
        d[key] = d.get(key, 0) + n

    def evict(self, item_id):
        f = _sys._getframe(1)
        out = orig_evict(self, item_id)
        if out is not None:
            _bump(self, "ev:%s:%d" % (Path(f.f_code.co_filename).name, f.f_lineno))
        return out

    def tick(self, *args, **kw):
        out = orig_tick(self, *args, **kw)
        if out:
            _bump(self, "ev:store.tick_floor", len(out))
        return out

    def low(self, *args, **kw):
        out = orig_low(self, *args, **kw)
        if out is not None:
            _bump(self, "ev:store.lowest_sti")
        return out
    WMTMStore.evict, WMTMStore.tick, WMTMStore._evict_lowest_sti = evict, tick, low
    WMTMStore.admit, _rbm.RecallBridge.recall = admit, recall
    return stats


def _take(stats, mem, agent):
    orch = mem.mem[agent].orchestrator
    return dict(stats.pop(id(orch.store), {})) if orch is not None else {}


_CLOCK = [1.8e9]


def _install_fixed_clock():
    """Replace the wall clock with a counter (+1 ms per call) so two replays of the same records are comparable
    byte for byte. Replay tool only; WMTM code is not changed."""
    # Import heavy deps first with the real clock: a global datetime subclass made pandas' tslibs import spin (T2 04:10).
    for _m in ("numpy", "pandas", "sklearn", "torch", "sentence_transformers"):
        try:
            __import__(_m)
        except Exception:
            pass
    import time as _t, datetime as _dt, types as _types

    def fake_time():
        _CLOCK[0] += 0.001
        return _CLOCK[0]
    _t.time = fake_time

    class _FixedDT(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return _dt.datetime.fromtimestamp(fake_time(), tz)

        @classmethod
        def utcnow(cls):
            return _dt.datetime.utcfromtimestamp(fake_time())
    # Patch only the wmtm journal's view of datetime (journal.py:97,114), not the global class.
    import wmtm.journal as _wj
    _wj.datetime = _types.SimpleNamespace(datetime=_FixedDT, timezone=_dt.timezone, timedelta=_dt.timedelta)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--omega", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--every", type=int, default=25)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--count-admits", action="store_true", help="count admits/recall candidates (counting only)")
    ap.add_argument("--fixed-clock", action="store_true",
                    help="deterministic clock (for byte-identity checks): time.time and journal ids follow a counter")
    ap.add_argument("--max-records", type=int, default=0, help="replay only the first N records (0 = all)")
    a = ap.parse_args()
    os.environ["WMTM_PATH"] = str(HERE)
    os.environ["OMEGA_ALLOW_WMTM_DRIFT"] = "1"
    sys.path.insert(0, str(Path(a.omega).resolve()))
    if a.fixed_clock:
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))  # same tree the harness loads via WMTM_PATH
        _install_fixed_clock()
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    tpath = Path(a.transcript)
    recs = [json.loads(l) for l in tpath.open(encoding="utf-8") if l.strip()]
    if a.max_records:
        recs = recs[:a.max_records]
    agents = sorted({r["speaker"] for r in recs})
    topic = a.topic
    if topic is None:
        fl = tpath.parent / "flags.json"
        topic = json.loads(fl.read_text()).get("topic", "") if fl.exists() else ""
    Path(a.state).mkdir(parents=True, exist_ok=True)
    mem = WMTMMemory(Path(a.state), agents)
    stats = _instrument() if a.count_admits else None
    seen, last_text, rows, last_round = set(), None, [], None
    for rec in recs:
        rnd, spk, mv = int(rec["round"]), rec["speaker"], rec.get("move")
        if last_round is not None and rnd != last_round and last_round % a.every == 0:
            rows += [dict(snapshot(mem, ag, last_round), agent=ag) for ag in agents]
            if stats is not None:
                for r in rows[-len(agents):]:
                    r["counts"] = _take(stats, mem, r["agent"])
        last_round = rnd
        if (rnd, spk) not in seen:                 # main turn
            seen.add((rnd, spk))
            q = (mv or {}).get("task") or last_text or topic
            hide = rnd if (mv or {}).get("hide_current_round") else None
            mem.context_for(spk, q, hide_round=hide) if hide is not None else mem.context_for(spk, q)
        for ag in agents:
            mem.observe(ag, rec)
        last_text = rec["text"]
    rows += [dict(snapshot(mem, ag, last_round), agent=ag) for ag in agents]
    if stats is not None:                          # review-1 note: final-round rows carry counts too
        for r in rows[-len(agents):]:
            r["counts"] = _take(stats, mem, r["agent"])
    env = {k: v for k, v in os.environ.items() if k.startswith("WMTM_") and k != "WMTM_PATH"}
    out = {"transcript_sha256": hashlib.sha256(tpath.read_bytes()).hexdigest(), "n_records": len(recs),
           "agents": agents, "wmtm_env": env, "rows": rows}
    Path(a.out).write_text(json.dumps(out, indent=1))
    for r in rows[-len(agents):]:
        print(r["agent"], r["round"], "recent", r["recent"], "/", r["n_items"], "maxSTI", round(r["max_sti"], 1))


if __name__ == "__main__":
    main()
