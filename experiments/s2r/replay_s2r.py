"""S2 reasoner replay: store replay on COPIES through the WMTM API (observe + context_for), reasoner on/off.
argv: repo evidence_src arm(defaults_r|s2all_r|s2all_off) n_cycles out.json [live_worker_config.json]
Reasoner arms: reasoner=pettachainer, per-arm shadow_dir under the temp state dir, shadow_min_interval_s=0,
semparse_feed off (no parse/LLM calls; master_ops reads the cached parsed.jsonl). After each turn the replay waits
for the detached worker so the next turn reads a fresh admit.json.  Eviction reasons are counted from every turn's
evictions (store diff), not from the capped forget log.  Output: ids, numbers, hashes only."""
import sys, os, json, time, shutil, re, hashlib, tempfile
REPO, E, ARM, N, OUT = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
LIVE = sys.argv[6] if len(sys.argv) > 6 else None
sys.path.insert(0, REPO)
for k in list(os.environ):
    if k.startswith("WMTM_") or k == "JOURNAL_DIR": os.environ.pop(k)
from wmtm.api import WMTM, WMTMConfig
from wmtm.journal import resolve_supersedes
from wmtm.recall_bridge import parse_journal
from wmtm import runtime_config as rc
REASONER = ARM.endswith("_r")
d = tempfile.mkdtemp(prefix="s2r_%s_" % ARM)
os.makedirs(d + "/_journal")
shutil.copy(E + "/copy/journal.metta", d + "/_journal/journal.metta")
shutil.copy(E + "/copy/wmtm_state.json", d + "/_wmtm_state.json")
flags = {"reasoner": "pettachainer" if REASONER else "off"}
if ARM.startswith("s2all"):
    c = json.load(open(REPO + "/configs/s2_all.json"))
    flags.update({k: v for k, v in c.items() if not k.startswith("_")})
if REASONER:
    lc = json.load(open(LIVE))
    for k in ("petta_dir", "pettachainer_dir", "semparse_hitl", "shadow_sph_templates", "shadow_master_parsed",
              "swipl_bin", "python", "shadow_load_order", "shadow_rules", "shadow_extra_rules", "shadow_max_goals",
              "shadow_timeout_s", "shadow_budget_s", "shadow_warm_timeout_s", "shadow_k"):
        if k in lc and lc[k] not in ("", None): flags[k] = lc[k]
    sc = d + "/_wmtm_shadow/semparse_cache"           # private copy of the parse cache (read only by design)
    shutil.copytree(os.path.dirname(os.path.dirname(lc["shadow_master_parsed"])), sc)
    flags.update({"semparse_dir": sc, "parse_live_dir": sc,
                  "shadow_master_parsed": sc + "/sent1/parsed.jsonl",
                  "shadow_dir": d + "/_wmtm_shadow/pc_shadow", "runtime_dir": d + "/_wmtm_shadow",
                  "semparse_feed": False, "shadow_min_interval_s": 0, "reasoner_max_age_s": 3600})
if os.environ.get("S2X_NO_SEMANTIC"): flags["recall_semantic"] = False
json.dump(flags, open(d + "/_wmtm_flags.json", "w"))
cfg = rc.resolve(d)
cl = parse_journal(resolve_supersedes(open(d + "/_journal/journal.metta", encoding="utf-8").read().splitlines()))
qs = [c for c in cl if c.id.startswith("ep-note-")][-N:]
jl0 = len(open(d + "/_journal/journal.metta", encoding="utf-8").read().splitlines())
ID = re.compile(r"from=(\S+)")
pidf = os.path.join(cfg["shadow_dir"], "worker.pid")
rows, prev, reasons_cum, admitted_tot, wruns, alog_n = [], None, {}, 0, 0, 0
def wait_worker(limit=900):
    t0 = time.time()
    while os.path.exists(pidf) and rc.busy(pidf, 10**6):
        if time.time() - t0 > limit: return "timeout"
        time.sleep(1)
    return round(time.time() - t0, 1)
for k, q in enumerate(qs):
    w = WMTM(WMTMConfig(state_dir=d, reasoner=flags["reasoner"]))
    text = q.event_note[:600]
    w._ensure_store_ready()                       # orchestrator is lazy: without this `before` was always empty
    o0 = w.orchestrator
    if o0 is None: print("REFUSE: no orchestrator after _ensure_store_ready"); sys.exit(4)
    before = {i.id: i for i in o0.store.get_active_set()}
    fl0 = getattr(o0, "forget_log", None)
    rk0 = {(getattr(r, "item_id", None), getattr(r, "evicted_at_tick", None))
           for r in (getattr(fl0, "_records", None) or getattr(fl0, "records", None) or [])}
    t0 = time.time()
    w.observe({"user": text, "assistant": prev})
    block = w.context_for(text) or ""
    dt = time.time() - t0
    o = w.orchestrator; st = o.store; a = st.get_active_set()
    after = {i.id for i in a}
    fl = getattr(o, "forget_log", None)
    recs = list(getattr(fl, "_records", None) or getattr(fl, "records", None) or [])
    byid = {getattr(r, "item_id", None): r for r in recs}
    turn_ev = {}
    for iid, it in before.items():
        if iid in after: continue
        r = byid.get(iid)
        key = ((getattr(r, "reason", "") or "ordinary") if r else "unlogged") + ":" + str(getattr(it, "source_type", "?"))
        turn_ev[key] = turn_ev.get(key, 0) + 1; reasons_cum[key] = reasons_cum.get(key, 0) + 1
    for r in recs:                                # admitted and evicted within this turn: not in `before`
        if r.item_id in before or (r.item_id, r.evicted_at_tick) in rk0: continue
        key = "sameturn:" + (r.reason or "ordinary") + ":" + str(r.source_type)
        turn_ev[key] = turn_ev.get(key, 0) + 1; reasons_cum[key] = reasons_cum.get(key, 0) + 1
    info = None                                   # the API logs each turn's admission to <shadow_dir>/admit_log.jsonl
    alog = os.path.join(cfg["shadow_dir"], "admit_log.jsonl")
    if REASONER and os.path.exists(alog):
        ls_ = open(alog).read().splitlines()
        if len(ls_) > alog_n:
            info = json.loads(ls_[-1]); alog_n = len(ls_)
    adm = (o.pc_admit_state or {}) if hasattr(o, "pc_admit_state") else {}
    ww = wait_worker() if REASONER else None
    if REASONER and os.path.exists(os.path.join(cfg["shadow_dir"], "shadow.jsonl")):
        wruns = sum(1 for _ in open(os.path.join(cfg["shadow_dir"], "shadow.jsonl")))
    derived = [i for i in a if str(getattr(i, "source_type", "")).startswith("derived") or "pc_" in str(getattr(i, "inference_type", ""))]
    rng = lambda t: (lambda v: [v[0], v[len(v)//2], v[-1]] if v else [0, 0, 0])(sorted(getattr(i.attention, t) for i in a))
    rows.append({"k": k, "query": q.id, "query_sha12": hashlib.sha256(q.event_note.encode()).hexdigest()[:12],
                 "t_s": round(dt, 3), "worker_wait_s": ww, "worker_runs": wruns, "n": len(a),
                 "ctx": ID.findall(block)[:10], "sti": rng("sti"), "ati": rng("ati"), "lti": rng("lti"),
                 "reasoner_info": info, "pc_admit_state": adm, "n_derived_active": len(derived),
                 "evicted_turn": turn_ev, "evicted_cum": dict(reasons_cum),
                 "forget_log_len": len(fl) if fl is not None else None,
                 "contradiction_n": getattr(o, "contradiction_n", None),
                 "corrections": len(getattr(w, "correction_log", []) or []),
                 "cycle": getattr(o, "_cycle", None)})
    prev = text
    print(k, len(a), "t %.2f" % dt, "wait", ww, "info", json.dumps(info)[:160] if info else None, "ev", turn_ev, flush=True)
lines = open(d + "/_journal/journal.metta", encoding="utf-8").read().splitlines()[jl0:]
new = {"lines": len(lines), "DerivedBelief": sum("DerivedBelief" in l for l in lines),
       "derived_clusters": sum(l.startswith("(MemoryCluster wmtm-derived-") for l in lines),
       "WMTMLTI": sum(l.startswith("(WMTMLTI") for l in lines)}
adm_turns = sum(1 for r in rows if (r["reasoner_info"] or {}).get("admitted", 0) > 0)
json.dump({"arm": ARM, "flags": flags, "rows": rows, "journal_new": new, "dir": d, "worker_runs": wruns,
           "turns_with_admits": adm_turns}, open(OUT, "w"), indent=1)
print("journal_new", new, "worker_runs", wruns, "turns_with_admits", adm_turns)
if REASONER and N >= 3 and (wruns == 0 or adm_turns == 0):
    print("REFUSE: reasoner arm with no worker run or no admitted conclusion"); sys.exit(3)
