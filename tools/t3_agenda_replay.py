"""tools/t3_agenda_replay.py - T3 replay of agenda items + credit() wages on omega-collapse D-arm transcripts.

Usage: python3 tools/t3_agenda_replay.py <run dir> <flag 0|1> --scratch DIR [--gain G] [--out FILE]

<run dir> holds transcript.jsonl (omega-collapse results/s1_oa_arms/runs/Dthin_s*).  One WMTM per speaker
(state dir under --scratch, never inside the repo).  Every turn is admitted to every speaker's store as a
heard note; the store ticks once per round.  With the flag on, a move's target ids become typed agenda items
(P* Proposal, Q* OpenQuestion; Objection/Predict moves add an Objection/Prediction item linked to the
target; ConnectClusters links its two targets) and the move is paid by credit():
  need rule: primary need = the need with the largest weight in move.scores.need; the need "fell" if the
  same speaker's NEXT move reads a lower value for that need.  amount = gain x fall (> 0) or 0 (a miss).
Wall-clock time is replaced by a deterministic counter so the flag-off snapshot hash is reproducible.\nWrites ids and numbers only (no transcript text).  With the flag off the same turns are replayed, no agenda
call is made, and the final store snapshot is hashed (byte-identity check against main).
"""
import argparse, hashlib, json, math, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for _k in list(os.environ):
    if _k.startswith("WMTM_"):
        del os.environ[_k]
import time as _time  # noqa: E402

_CLOCK = [1767225600.0]          # fixed start (2026-01-01 UTC); +1 ms per call, so snapshots are byte-stable


def _fake_time():
    _CLOCK[0] += 0.001
    return _CLOCK[0]


_time.time = _fake_time          # wall clock is pinned for the whole replay (same on branch and main)
from wmtm.api import WMTM, WMTMConfig   # noqa: E402

TYPE_OF = {"P": "Proposal", "Q": "OpenQuestion"}


def primary(need):
    return max(sorted(need), key=lambda k: need[k]) if need else None


def run(path, flag, scratch, gain=10.0):
    rows = [json.loads(l) for l in open(os.path.join(path, "transcript.jsonl"), encoding="utf-8")]
    speakers = sorted({r["speaker"] for r in rows})
    ws = {}
    for s in speakers:
        sd = os.path.join(scratch, s)
        os.makedirs(sd, exist_ok=True)
        for f in os.listdir(sd):
            os.remove(os.path.join(sd, f))
        if flag:
            json.dump({"agenda_items": True}, open(os.path.join(sd, "_wmtm_flags.json"), "w"))
        ws[s] = WMTM(WMTMConfig(state_dir=sd, reasoner="off", use_pln=False))
        ws[s]._ensure_store_ready()
    # next move of the same speaker (for the need rule)
    moves = [(i, r) for i, r in enumerate(rows) if r.get("move")]
    nxt = {}
    last = {}
    for i, r in reversed(moves):
        nxt[i] = last.get(r["speaker"])
        last[r["speaker"]] = r
    events, sti, born, gone = [], {}, {}, {}
    cur = rows[0]["round"]
    n_new = 0

    def end_round(rnd):
        for s, w in ws.items():
            st = w.orchestrator.store
            st.tick()
            if flag:
                for iid in w.agenda.items:
                    key = (s, iid)
                    it = st.get("agenda:" + iid)
                    v = it.attention.sti if it is not None else 0.0
                    sti.setdefault(key, {})[rnd] = v
                    if it is None and key not in gone:
                        gone[key] = rnd

    for i, r in enumerate(rows):
        if r["round"] != cur:
            end_round(cur)
            cur = r["round"]
        h = hashlib.sha256(r["text"].encode("utf-8")).hexdigest()
        for w in ws.values():
            w.orchestrator.store.admit(f"heard:{r['turn']}", h, source_type="recalled", initial_sti=1.0)
        m = r.get("move")
        if not (flag and m):
            continue
        s, w, rnd = r["speaker"], ws[r["speaker"]], r["round"]
        ag = w.agenda
        tg = [t for t in m.get("target_ids", []) if t[:1] in TYPE_OF]
        for t in tg:
            if t not in ag.items:
                ag.add(t, TYPE_OF[t[:1]], hashlib.sha256(t.encode()).hexdigest()[:12], speaker=s, round=rnd)
                born[(s, t)] = rnd
        paid = list(tg)
        if m["kind"] in ("Objection", "Predict") and tg:
            n_new += 1
            nid = ("O" if m["kind"] == "Objection" else "R") + str(n_new)
            typ, kind = ("Objection", "objects") if m["kind"] == "Objection" else ("Prediction", "predicts")
            ag.add(nid, typ, "move-%d" % r["turn"], speaker=s, round=rnd, links=[(kind, tg[0])])
            born[(s, nid)] = rnd
        if m["kind"] == "ConnectClusters" and len(tg) == 2:
            ag.link(tg[0], "connects", tg[1], round=rnd)
        need = m["scores"].get("need", {})
        p = primary(need)
        nm = nxt.get(i)
        if p is None or nm is None:
            continue
        before, after = float(need[p]), float(nm["move"]["scores"].get("need", {}).get(p, need[p]))
        fall = before - after
        amount = gain * fall if fall > 0 else 0.0
        pre = {t: (w.orchestrator.store.get("agenda:" + t).attention.sti
                   if w.orchestrator.store.get("agenda:" + t) else None) for t in paid}
        out = w.credit(paid, amount, round=rnd)
        events.append({"speaker": s, "round": rnd, "turn": r["turn"], "kind": m["kind"], "need": p,
                       "before": before, "after": after, "amount": amount, "pre": pre,
                       "boosted": out["boosted"], "missed": out["missed"], "skipped": out["skipped"]})
    end_round(cur)
    snaps = {s: json.dumps(w.orchestrator.snapshot_state(), sort_keys=True, default=str) for s, w in ws.items()}
    res = {"run": os.path.basename(path.rstrip("/")), "flag": int(flag), "rounds": cur,
           "snapshot_sha256": {s: hashlib.sha256(v.encode()).hexdigest() for s, v in snaps.items()}}
    if flag:
        res.update(events=events, sti={f"{k[0]}/{k[1]}": v for k, v in sti.items()},
                   born={f"{k[0]}/{k[1]}": v for k, v in born.items()},
                   gone={f"{k[0]}/{k[1]}": v for k, v in gone.items()},
                   types={f"{s}/{k}": v.type for s, w in ws.items() for k, v in w.agenda.items.items()},
                   closed=sum(1 for w in ws.values() for v in w.agenda.items.values() if v.status == "closed"))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("flag", type=int)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--gain", type=float, default=10.0)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.abspath(a.scratch).startswith(here):
        sys.exit("scratch dir must be outside the repo")
    res = run(a.run, a.flag, a.scratch, a.gain)
    txt = json.dumps(res, sort_keys=True)
    if a.out:
        open(a.out, "w").write(txt)
    print(json.dumps({"run": res["run"], "flag": res["flag"], "snapshot_sha256": res["snapshot_sha256"],
                      "events": len(res.get("events", []))}))


if __name__ == "__main__":
    main()
