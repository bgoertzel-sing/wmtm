"""t-2026-12-14-wmtm-g01c-goal-engine-closure: copy of replay_g01b.py + GOAL_FIX (plan markers, task-id closure) and per-run copy of goalchainer proposals/runs jsonl (GOAL_COPY_DIR).
Earlier: t-2026-12-12-wmtm-e07-v3 (copy of replay_v2.py, arms + e07v3|v3both). Orig: t-2026-12-12-wmtm-m04-e07-v2: copy of the rework8 seeded replay with arms off_r|e07v2_r|sup_r|v2both_r.
Earlier: t-2026-12-10-wmtm-m04-e07-seeded: seeded replay (arms off_r|m04_r|e07_r|both_r on top of base_r = s2_all).
argv: repo evidence_src arm n_cycles(ignored: turns come from the seeded journal) out.json live_worker_config.json
env SEED_SET (all|natural|shaped).  The journal copy is the seeded one (build_journal.py); the arm's private parse cache
gets the task cache's parsed seed rows appended.  After the replay every seeded pair is probed with context_for(query).
Earlier docstring follows.
S2 reasoner replay: store replay on COPIES through the WMTM API (observe + context_for), reasoner on/off.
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
SE = "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
SEED_SET = os.environ.get("SEED_SET", "all")
# rev3 (review 2 #5): journal + turn list read from the evidence copy (sha-checked), not /tmp
JIN = os.environ.get("JOURNAL_IN", "/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev2/inputs")
shutil.copy(JIN + "/m04s_j_%s.metta" % SEED_SET, d + "/_journal/journal.metta")
TURNS = json.load(open(JIN + "/m04s_j_%s.metta.turns.json" % SEED_SET))["turns"]
if os.environ.get("MAX_TURNS"): TURNS = TURNS[:int(os.environ["MAX_TURNS"])]   # pilot only
shutil.copy(E + "/copy/wmtm_state.json", d + "/_wmtm_state.json")
flags = {"reasoner": "pettachainer" if REASONER else "off"}
ARMBASE = ARM[:-2] if ARM.endswith("_r") else ARM
SEEDARM = ARMBASE
if SEEDARM in ("off", "m04", "e07", "both", "e07v2", "sup", "v2both", "e07v3", "v3both"): ARMBASE = "base"
# t-2026-12-09-wmtm-derived-grace arms: all on top of s2_all (composite_eviction on)
#   base = s2_all only; G = + derived_grace_cycles 10 (= writeback_min_age); U = + derived_start_utility 2.0 (= eviction_min_utility)
if ARM.startswith("s2all") or ARMBASE in ("base", "G", "U", "GU"):
    c = json.load(open(REPO + "/configs/s2_all.json"))
    flags.update({k: v for k, v in c.items() if not k.startswith("_")})
if ARMBASE in ("G", "GU"): flags["derived_grace_cycles"] = int(os.environ.get("DG_GRACE", "10"))
if ARMBASE in ("U", "GU"): flags["derived_start_utility"] = float(os.environ.get("DG_START_U", "2.0"))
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
flags["contradiction_resolution"] = SEEDARM in ("m04", "both")
flags["statement_corrections"] = SEEDARM in ("e07", "both")
# t-2026-12-12-wmtm-m04-e07-v2 arms: off | e07v2 | sup | v2both (v1 E-07 and polarity M-04 stay off in these arms)
flags["statement_corrections_v2"] = SEEDARM in ("e07v2", "v2both")
flags["value_supersession"] = SEEDARM in ("sup", "v2both", "v3both")
# t-2026-12-12-wmtm-e07-v3 arms: e07v3 | v3both (v3 implies the v2 code path is replaced by corrections_v3)
flags["statement_corrections_v3"] = SEEDARM in ("e07v3", "v3both")
# t-2026-12-13-wmtm-g01-goal-engine-ab: env GOAL_ARM off|native|v2 on top of the seed arm (worker hook pc_shadow.py:230)
GOAL_ARM = os.environ.get("GOAL_ARM", "off")
# rev2 (review 1 #3): order arms = off | eng (engine on, suggestions off: goal_prompt False) | sug (engine on, suggestions on)
GOAL_ENGINE = os.environ.get("GOAL_ENGINE", "v2")      # runtime_config.py default goal_engine = "v2"
if GOAL_ARM not in ("off", "eng", "sug"): print("REFUSE: GOAL_ARM", GOAL_ARM); sys.exit(6)
if GOAL_ARM != "off":
    flags.update({"goalchainer": True, "goal_engine": GOAL_ENGINE, "goal_prompt": GOAL_ARM == "sug",
                  "goal_v2_python": "/home/openclaw/research-agent/projects/omegaclaw/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python"})
# rev3 (review 2 #1): existing flags only.  GOAL_PEOPLE=1 -> live speaker_map/speaker_self (without them every owner is
# self and nothing is human-facing); GOAL_NOAGE=1 -> goal_max_item_age_days 0 (cap off: replayed items date from Sep-Dec 2
# while the run's wall clock is Dec 13, so the 7 d cap suppresses every human-facing candidate, actions.py:137).
if GOAL_ARM != "off" and os.environ.get("GOAL_PEOPLE", "0") == "1":
    _lf = json.load(open("/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_flags.json"))
    flags.update({"speaker_map": _lf.get("speaker_map") or {}, "speaker_self": _lf.get("speaker_self") or ""})
    if not flags["speaker_map"] or not flags["speaker_self"]: print("REFUSE: live speaker map missing"); sys.exit(6)
if GOAL_ARM != "off" and os.environ.get("GOAL_NOAGE", "0") == "1": flags["goal_max_item_age_days"] = 0.0
# g01b: GOAL_FEED=1 -> goal_feed_store on (engine also gets open store items, engine.store_feed); GOAL_FEED_N -> goal_feed_n
if GOAL_ARM != "off" and os.environ.get("GOAL_FEED", "0") == "1":
    flags["goal_feed_store"] = True; flags["goal_feed_n"] = int(os.environ.get("GOAL_FEED_N", "12"))
# g01c: GOAL_FIX=1 -> goal_plan_markers + goal_closure_taskid on (both default off)
if GOAL_ARM != "off" and os.environ.get("GOAL_FIX", "0") == "1":
    flags["goal_plan_markers"] = True; flags["goal_closure_taskid"] = True
if REASONER:   # seed parses (task cache) appended to the arm's private copy of the parse cache
    with open(flags["shadow_master_parsed"], "a", encoding="utf-8") as fo:
        for ln in open(SE + "/parse/sent1/parsed.jsonl", encoding="utf-8"):
            if ln.strip(): fo.write(ln if ln.endswith("\n") else ln + "\n")
if os.environ.get("S2X_NO_SEMANTIC"): flags["recall_semantic"] = False
# t-2026-12-10-wmtm-derived-crossnote: premise provenance on admitted/refused rows (flag default off)
if os.environ.get("XN_DETAIL", "0") == "1": flags["admit_provenance_detail"] = True
# r08 Do-2 on arm: same-turn admit of this turn's worker run, wall cap SAME_TURN_WAIT s (flag default off)
if os.environ.get("SAME_TURN", "0") == "1":
    flags["same_turn_reasoning"] = True; flags["same_turn_wait_s"] = float(os.environ.get("SAME_TURN_WAIT", "3.0"))
json.dump(flags, open(d + "/_wmtm_flags.json", "w"))
cfg = rc.resolve(d)
cl = parse_journal(resolve_supersedes(open(d + "/_journal/journal.metta", encoding="utf-8").read().splitlines()))
byid_cl = {c.id: c for c in cl}
qs = [byid_cl[t] for t in TURNS if t in byid_cl]
if len(qs) != len(TURNS): print("REFUSE: turns missing from journal", len(qs), len(TURNS)); sys.exit(4)
# v4 (review 1, finding 2): temporal interleaving.  The journal starts as the prefix up to and including turn 0's cluster;
# before turn k the source lines (end[k-1], end[k]] are appended, so no later turn or seed is visible early.  Lines
# the API itself appends are tracked in EXTRA (journal_new counts only those).
JP = d + "/_journal/journal.metta"
SRC = open(JP, encoding="utf-8").read().splitlines()
ENDI = {}
for _i, _l in enumerate(SRC):
    _m = re.match(r";;; END MemoryCluster (\S+)", _l)
    if _m: ENDI[_m.group(1)] = _i
TEND = [ENDI[t] for t in TURNS]
if TEND != sorted(TEND): print("REFUSE: turn order not monotonic in journal"); sys.exit(4)
open(JP, "w", encoding="utf-8").write("\n".join(SRC[:TEND[0] + 1]) + "\n")
SRC_CUR = TEND[0] + 1; EXTRA = []; FILE_N = SRC_CUR
def _sync_extra():
    global FILE_N
    L = open(JP, encoding="utf-8").read().splitlines()
    EXTRA.extend(L[FILE_N:]); FILE_N = len(L)
def _feed(k):
    global SRC_CUR, FILE_N
    _sync_extra()
    if TEND[k] + 1 > SRC_CUR:
        with open(JP, "a", encoding="utf-8") as fo: fo.write("\n".join(SRC[SRC_CUR:TEND[k] + 1]) + "\n")
        FILE_N += TEND[k] + 1 - SRC_CUR; SRC_CUR = TEND[k] + 1
    vis = set(re.findall(r";;; END MemoryCluster (\S+)", open(JP, encoding="utf-8").read()))
    fut = [t for t in TURNS[k + 1:] if t in vis]
    if fut: print("REFUSE: future turn visible at", k, fut[:3]); sys.exit(5)
LEAKCHK = []
jl0 = 0
ID = re.compile(r"from=(\S+)")
TAG = re.compile(r"^\s*\[(derived|recalled|asserted)\b")   # rev3b: the block line tag; from= holds a derived line's premises, not its id
pidf = os.path.join(cfg["shadow_dir"], "worker.pid")
def _counts_only(x):
    # rev2 (review 1 #1): never write reasoner goal atoms / proofs (they embed note ids + parse structure); counts only
    if isinstance(x, dict): return {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in x.items()
                                    if isinstance(v, (int, float, bool, list, dict)) or v is None}
    return None
def _goal_row(block):
    gd = os.path.join(cfg.get("runtime_dir") or d, "goalchainer"); r = {"arm": GOAL_ARM, "block": "[Goal suggestions" in block}
    try: L = [json.loads(x) for x in open(gd + "/runs.jsonl") if x.strip()]
    except OSError: L = []
    r["runs"] = len(L); r["status"] = {}
    for x in L: r["status"][x.get("status")] = r["status"].get(x.get("status"), 0) + 1
    r["last_s"] = L[-1].get("s") if L else None
    try: r["n_prop"] = len(json.load(open(gd + "/latest.json")).get("proposals") or [])
    except (OSError, ValueError): r["n_prop"] = None
    return r
rows, prev, reasons_cum, admitted_tot, wruns, alog_n = [], None, {}, 0, 0, 0
ev_recs = []   # rev3: one record per evicted item (posted, recomputable eviction ages)
def wait_worker(limit=900):
    t0 = time.time()
    while os.path.exists(pidf) and rc.busy(pidf, 10**6):
        if time.time() - t0 > limit: return "timeout"
        time.sleep(1)
    return round(time.time() - t0, 1)
# rework 7 (review 6 #2): archive EVERY admit.json the worker writes (by sha), so old-value proofs that are later
# consumed/replaced are still inspected; provenance-free old_proved is measured at each pair's probe time.
ADM_ARCH = {}
def archive_admit(tag):
    f = os.path.join(cfg["shadow_dir"], "admit.json")
    if not os.path.exists(f): return
    b = open(f, "rb").read(); h = hashlib.sha256(b).hexdigest()
    if h in ADM_ARCH: return
    try: res = json.loads(b).get("results") or []
    except Exception: res = []
    ADM_ARCH[h] = {"first_seen": tag, "results": [((r.get("goal") or "") + " " + (r.get("proof") or "")) for r in res]}
    os.makedirs(d + "/_admit_archive", exist_ok=True); open(d + "/_admit_archive/" + h[:16] + ".json", "wb").write(b)

# g01b: the replay passes a request source to context_for like live (api._request_source -> request_source.normalise).
# Per turn: a quoted user_id=N -> that sender (private chat envelope); else the group envelope (chat_id < 0, no sender:
# speaker from the text routes only, as live).  No name guessing: notes name people as subjects ("Ben" x441), not senders.
from wmtm.request_source import normalise as _rs_norm
_SMAP = json.load(open("/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_flags.json")).get("speaker_map") or {}
_IDOF = {}
for _k, _v in _SMAP.items():
    if str(_k).isdigit(): _IDOF.setdefault(_v, int(_k))
SRC_HOW = {}
def turn_source(text):
    m = re.search(r"\buser_id=(\d+)", text or "")
    if m: SRC_HOW["user_id"] = SRC_HOW.get("user_id", 0) + 1; return _rs_norm({"chat_id": int(m.group(1))})
    SRC_HOW["group"] = SRC_HOW.get("group", 0) + 1; return _rs_norm({"chat_id": -5437945421})
# r08: derive turn vs first-shown turn per derived id. derive turn = the turn whose wall-clock window holds the
# worker run's spec_ts (provenance run_ts; the run is launched inside that turn's cycle()).  first shown = first turn
# whose context block carries a [derived ...] line whose text equals the item's content[:200].
TURN_T0 = []; DER_FIRST = {}; DER_SHOWN = {}
import bisect as _bis
def _derive_turn(ts):
    if ts is None: return None
    i = _bis.bisect_right(TURN_T0, float(ts)) - 1
    return i if i >= 0 else -1
for k, q in enumerate(qs):
    TURN_T0.append(time.time())
    _feed(k)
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
    dt_obs = time.time() - t0
    ww = wait_worker() if REASONER else None      # rework 8 (review 1 #1): sync with the worker BEFORE reading context
    archive_admit("turn%d" % k)
    t1 = time.time()
    block = w.context_for(text, source=turn_source(text)) or ""
    dt = dt_obs + (time.time() - t1)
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
        ev_recs.append({"k": k, "id": iid, "source_type": str(getattr(it, "source_type", "?")),
                        "age_before_turn": getattr(it, "age", None), "survival_before_turn": getattr(it, "survival", None),
                        "sti_before_turn": getattr(it.attention, "sti", None),
                        "reason": (getattr(r, "reason", None) or "ordinary") if r else "unlogged",
                        "logged_age": getattr(r, "age", getattr(r, "age_at_eviction", None)) if r else None})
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
    ww_post = wait_worker() if REASONER else None  # second sync after context_for (it may enqueue work); recorded separately
    archive_admit("turn%d_post" % k)
    if REASONER and os.path.exists(os.path.join(cfg["shadow_dir"], "shadow.jsonl")):
        wruns = sum(1 for _ in open(os.path.join(cfg["shadow_dir"], "shadow.jsonl")))
    derived = [i for i in a if str(getattr(i, "source_type", "")).startswith("derived") or "pc_" in str(getattr(i, "inference_type", ""))]
    rng = lambda t: (lambda v: [v[0], v[len(v)//2], v[-1]] if v else [0, 0, 0])(sorted(getattr(i.attention, t) for i in a))
    _dl = [x.split("] ", 1)[1] if "] " in x else "" for x in block.splitlines() if TAG.match(x) and TAG.match(x).group(1) == "derived"]
    _byc = {}
    for i in derived: _byc.setdefault((i.content or "")[:200], []).append(i)
    _shown_now = []
    for line in _dl:
        for i in _byc.get(line, []):
            _shown_now.append(i.id)
            rt = (getattr(i, "provenance", None) or {}).get("run_ts")
            DER_FIRST.setdefault(i.id, {"first_admitted_turn": None, "run_ts": rt, "derive_turn": _derive_turn(rt)})
            if i.id not in DER_SHOWN: DER_SHOWN[i.id] = k
    for i in derived:
        rt = (getattr(i, "provenance", None) or {}).get("run_ts")
        e = DER_FIRST.setdefault(i.id, {"first_admitted_turn": k, "run_ts": rt, "derive_turn": _derive_turn(rt)})
        if e["first_admitted_turn"] is None: e["first_admitted_turn"] = k
    r08 = {"derived_shown_ids": sorted(set(_shown_now)), "n_derived_lines": len(_dl), "n_derived_lines_unmatched": len(_dl) - sum(1 for l in _dl if l in _byc)}
    rows.append({"k": k, "query": q.id, "query_sha12": hashlib.sha256(q.event_note.encode()).hexdigest()[:12],
                 "t_s": round(dt, 3), "worker_wait_s": ww, "worker_wait_post_s": ww_post, "worker_runs": wruns, "n": len(a),
                 "ctx": ID.findall(block)[:10], "derived_ids": sorted(i.id for i in derived), "derived_in_ctx10": len(set(ID.findall(block)[:10]) & {i.id for i in derived}), "derived_lines_ctx10": [TAG.match(x).group(1) for x in block.splitlines() if TAG.match(x)][:10].count("derived"), "derived_ages": sorted(getattr(i, "age", -1) for i in derived), "sti": rng("sti"), "ati": rng("ati"), "lti": rng("lti"),
                 "reasoner_info": _counts_only(info), "pc_admit_state": adm, "n_derived_active": len(derived),
                 "evicted_turn": turn_ev, "evicted_cum": dict(reasons_cum),
                 "forget_log_len": len(fl) if fl is not None else None,
                 "contradiction_n": getattr(o, "contradiction_n", None),
                 "corrections": len(getattr(w, "correction_log", []) or []),
                 "correction_log": list(getattr(w, "correction_log", []) or []),
                 "supersession_log": list(getattr(w, "supersession_log", []) or []),
                 "contradiction_log": list(getattr(o, "contradiction_log", []) or []),
                 "cycle": getattr(o, "_cycle", None), "src_lines_visible": SRC_CUR, "goal": _goal_row(block), "r08": r08})
    prev = text
    print(k, len(a), "t %.2f" % dt, "wait", ww, "info", json.dumps(info)[:160] if info else None, "ev", turn_ev, flush=True)
# ---- probes (v2, pilot finding: unscoped substring checks hit "30" etc. everywhere; natural C seeds also quote
# the old value after "not").  Old value is looked for only in the pair's OLD clusters (real note, or the shaped
# anchor seed-SAkk); new value only in the pair's own seed cluster.  Values matched with token boundaries.
P = json.load(open(SE + "/seeds/pair_values.json"))
probes = {}
def _rx(vals): return re.compile(r"(?<![\w./:])(?:%s)(?![\w/:]|\.\d)" % "|".join(re.escape(v) for v in vals), re.I)
PIDS = sorted(P)
if os.environ.get("PROBES"): PIDS = [x for x in PIDS if x in os.environ["PROBES"].split(",")]   # pilot only
POP = json.load(open(SE + "/seeds/population.json"))["ids"]
for pid in PIDS:
    pv = P[pid]
    old_ids = {POP[pv["k"]]} if pv["set"] == "natural" else {"seed-SA%02d" % pv["k"]}
    oldv = list(pv["old"])
    # v3 (pilot2): a contradiction comes after its pair's correction, so the statement it contradicts is the
    # corrected one: old = original note/anchor AND the correction seed (with the correction's new value)
    cp = ("C%02d" if pv["set"] == "natural" else "SC%02d") % pv["k"]
    if "contradiction" in pv["kind"] and cp in P:
        old_ids.add("seed-" + cp); oldv += [v for v in P[cp]["new"] if v not in pv["new"]]
    new_ids = {"seed-" + pid}
    ro, rn = _rx(oldv), _rx(pv["new"])
    w = WMTM(WMTMConfig(state_dir=d, reasoner=flags["reasoner"]))
    qtxt = pv["query"] + " - what is the current value?"
    # rework 8b: sync with the worker BEFORE observe(); observe() starts the turn clock (t0) and context_for() skips
    # journal/recall once time_budget (20 s) has passed, so a wait between them silently empties LTM recall.
    if REASONER: wait_worker()
    archive_admit("probe_" + pid)
    w.observe({"user": qtxt, "assistant": None})
    blk = w.context_for(qtxt, source=turn_source(qtxt)) or ""
    if getattr(w, "_journal_clusters", None) is None or not w._budget_ok():
        print("REFUSE: probe %s built without journal recall (journal_clusters=%r, budget_ok=%r)"
              % (pid, None if w._journal_clusters is None else len(w._journal_clusters), w._budget_ok()), flush=True); sys.exit(5)
    # provenance-free old_proved AT THIS PROBE: any derived store item / any reasoner result ever written so far /
    # any journal belief line carrying the old value, regardless of derived_from
    _act = w.orchestrator.store.get_active_set()
    _der_any = [i for i in _act if str(getattr(i, "source_type", "")).startswith("derived")]
    try: _jl = [l for l in open(d + "/_journal/journal.metta", encoding="utf-8") if l.startswith("(BeliefContent") or l.startswith("(DerivedBelief")]
    except Exception: _jl = []
    _rr = [x for a_ in ADM_ARCH.values() for x in a_["results"]]
    opa = {"store_derived_old_any": sum(1 for i in _der_any if ro.search(i.content or "")),
           "reasoner_results_old_any": sum(1 for x in _rr if ro.search(x)),
           "journal_belief_old_any": sum(1 for l in _jl if ro.search(l)),
           "n_store_derived": len(_der_any), "n_reasoner_results_seen": len(_rr), "n_admit_files_seen": len(ADM_ARCH),
           "n_journal_belief_lines": len(_jl)}
    opa["old_proved_any"] = bool(opa["store_derived_old_any"] or opa["reasoner_results_old_any"] or opa["journal_belief_old_any"])
    # rework 8 (review 1 #2): subject-scoped variant - the old value AND a subject word from the pair's query in the same item
    _sw = [t for t in re.findall(r"[a-z]{3,}", pv["query"].lower()) if t not in ("the", "and", "for", "what", "current", "value")]
    _rs = re.compile(r"\b(?:%s)" % "|".join(re.escape(t) for t in _sw), re.I) if _sw else None
    _both = (lambda x: bool(_rs and ro.search(x) and _rs.search(x)))
    opa.update({"subject_words": _sw,
                "store_derived_old_subj": sum(1 for i in _der_any if _both(i.content or "")),
                "reasoner_results_old_subj": sum(1 for x in _rr if _both(x)),
                "journal_belief_old_subj": sum(1 for l in _jl if _both(l))})
    opa["old_proved_subj"] = bool(opa["store_derived_old_subj"] or opa["reasoner_results_old_subj"] or opa["journal_belief_old_subj"])
    bl = [(ID.search(x).group(1) if ID.search(x) else None, x) for x in blk.splitlines()]
    jc = {c.id: (c.event_note or "") for c in (getattr(w, "_journal_clusters", None) or [])}
    act = w.orchestrator.store.get_active_set()
    der = [i for i in act if str(getattr(i, "source_type", "")) == "derived"]
    dold = [i for i in der if set(getattr(i, "derived_from", None) or []) & old_ids]
    probes[pid] = {
        "ltm_old": any(ro.search(jc.get(i, "")) for i in old_ids), "ltm_old_present": any(i in jc for i in old_ids),
        "ltm_new": any(rn.search(jc.get(i, "")) for i in new_ids), "ltm_new_present": any(i in jc for i in new_ids),
        "act_old": any(i.id in old_ids and ro.search(i.content or "") for i in act),
        "act_new": any(i.id in new_ids and rn.search(i.content or "") for i in act),
        "block_old": any(f in old_ids and ro.search(x) for f, x in bl),
        "block_new": any(f in new_ids and rn.search(x) for f, x in bl),
        "derived_from_old": len(dold), "derived_from_old_val": sum(1 for i in dold if ro.search(i.content or "")),
        "derived_from_new": sum(1 for i in der if set(getattr(i, "derived_from", None) or []) & new_ids),
        "block_ids": ID.findall(blk)[:10], "old_proved_any_at_probe": opa}
_sync_extra()
if SRC_CUR != len(SRC): print("WARN: source tail not fed", len(SRC) - SRC_CUR)
print("SRC_HOW", json.dumps(SRC_HOW), flush=True)
lines = EXTRA
new = {"lines": len(lines), "DerivedBelief": sum("DerivedBelief" in l for l in lines),
       "derived_clusters": sum(l.startswith("(MemoryCluster wmtm-derived-") for l in lines),
       "WMTMLTI": sum(l.startswith("(WMTMLTI") for l in lines)}
adm_turns = sum(1 for r in rows if (r["reasoner_info"] or {}).get("admitted", 0) > 0)
# g01c: copy the goalchainer proposals / runs logs of this run (id-level audit; GOAL_COPY_DIR)
if os.environ.get("GOAL_COPY_DIR"):
    _gd = os.path.join(cfg.get("runtime_dir") or d, "goalchainer"); os.makedirs(os.environ["GOAL_COPY_DIR"], exist_ok=True)
    for _f in ("proposals.jsonl", "runs.jsonl"):
        if os.path.exists(os.path.join(_gd, _f)): shutil.copy(os.path.join(_gd, _f), os.path.join(os.environ["GOAL_COPY_DIR"], _f))
        else: print("COPY_MISSING", _f, flush=True)
_r08 = {}
for _i, _e in DER_FIRST.items():
    _e = dict(_e); _e["first_shown_turn"] = DER_SHOWN.get(_i)
    _e["lag_admit"] = None if _e["derive_turn"] is None or _e["first_admitted_turn"] is None else _e["first_admitted_turn"] - _e["derive_turn"]
    _e["lag_shown"] = None if _e["derive_turn"] is None or _e["first_shown_turn"] is None else _e["first_shown_turn"] - _e["derive_turn"]
    _r08[_i] = _e
json.dump({"arm": ARM, "flags": flags, "rows": rows, "r08_derived": _r08, "turn_t0": TURN_T0, "evicted_records": ev_recs, "journal_new": new, "dir": d, "worker_runs": wruns,
           "turns_with_admits": adm_turns, "seed_arm": SEEDARM, "seed_set": SEED_SET, "probes": probes, "admit_archive": {h: {"first_seen": v["first_seen"], "n_results": len(v["results"])} for h, v in ADM_ARCH.items()}}, open(OUT, "w"), indent=1)
print("journal_new", new, "worker_runs", wruns, "turns_with_admits", adm_turns)
if REASONER and N >= 3 and (wruns == 0 or adm_turns == 0):
    print("REFUSE: reasoner arm with no worker run or no admitted conclusion"); sys.exit(3)
