"""Track G shadow worker: ``python -m wmtm.workers.pc_shadow --spec S --out O [--config C]``.

Launched detached by wmtm/pc_shadow.py; never waited on.  Outer process: builds the snapshot from the raw spec
(off the cycle path), then spawns an inner PeTTaChainer child (PeTTa rT 3681b9b + PeTTaChainer bdae8d7e,
paths from the runtime config), which loads snapshot atoms + Grace canary facts (no wmtm rules since F3 v2; Member/
Inheritance chaining is engine-native) and
answers one goal per stdin line.  Each query has a hard timeout (default 2 s) enforced by SIGKILL of the child's
process group; the queries share a budget (default 20 s).  Address space is capped (worker_mem_mb, inherited by the
child).  Sanity gate: canary (Member grace person) must prove and the negative control (Member grace robot) must
not, through this exact path, else the record is marked canary_fail and no goal results are trusted.  Each RES is
structurally checked.  One JSONL line appended to --out per run (size-capped, rotated to .1); the spec file is
deleted afterwards.
"""
import argparse, json, os, re, sys, time, signal, select, subprocess

from wmtm import runtime_config as rc

ap = argparse.ArgumentParser()
ap.add_argument("--spec", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--config", default=None, help="worker_config.json written by the launcher (default: env/defaults)")
ap.add_argument("--inner", action="store_true", help=argparse.SUPPRESS)
ap.add_argument("--petta", default=None)
ap.add_argument("--vendor", default=None, help="PeTTaChainer dir (contains pettachainer/)")
ap.add_argument("--steps", type=int, default=None)
ap.add_argument("--timeout", type=float, default=None)
ap.add_argument("--budget", type=float, default=None)
ap.add_argument("--warm-timeout", type=float, default=None)   # F1 §11: default from shadow_warm_timeout_s
ap.add_argument("--keep-spec", action="store_true")
a = ap.parse_args()
CFG = rc.load_worker_config(a.config) if a.config else rc.resolve()
a.petta = a.petta or CFG["petta_dir"]
a.vendor = a.vendor or CFG["pettachainer_dir"]
a.steps = a.steps if a.steps is not None else int(CFG["shadow_steps"])
a.timeout = a.timeout if a.timeout is not None else float(CFG["shadow_timeout_s"])
a.budget = a.budget if a.budget is not None else float(CFG["shadow_budget_s"])
a.warm_timeout = a.warm_timeout if a.warm_timeout is not None else float(CFG.get("shadow_warm_timeout_s") or 120.0)
MEM_CAP = rc.apply_mem_cap(CFG.get("worker_mem_mb")) if not a.inner else None
PRIO_GUARD = rc.PriorityGuard(CFG) if not a.inner else None   # set in the child itself; re-asserted on it + the PeTTa child
PRIO = PRIO_GUARD.start() if PRIO_GUARD else None
# F3 v2 (t-2026-11-08-wmtm-f3-ab-v2): no wmtm-side rules.  PeTTaChainer chains Member/Inheritance natively; the old
# mem_inh / inh_trans rules (andy repro kbD/kbI, upstream/pettachainer/r9_specializes_bdae8d7e.metta) pulled the engine
# into a low-confidence 'specializes' combination (c 0.019 / 0.064 vs 0.70 native).  imp_trans went with them: the
# engine has no native chaining over wmtm's own (Implies a b) head, so Implies chains are no longer goals (pc_shadow).
RULES = []
from wmtm.workers.pc_shadow_common import CANARY, CANARY_GOAL, NEG_GOAL, RULES as _KBC_RULES   # shared with pc_kbcache
assert RULES == _KBC_RULES, "pc_kbcache loads pc_shadow_common.RULES; keep the two identical"

if a.inner:  # ---------------- inner PeTTaChainer child ----------------
    sys.path.insert(0, os.path.join(a.petta, "python")); sys.path.insert(0, a.vendor)
    os.environ["PETTA_PATH"] = a.petta
    import petta
    from pettachainer.pettachainer import PeTTaChainer
    spec = json.load(open(a.spec)); fails = 0; pfails = 0
    if spec.get("specializing"):   # t-2026-12-04-wmtm-manhin-ea005032: the pin's specializing heads, in a logic config
        from wmtm.master_loader import specializing_config   # (as upstream tmpl.answers.chainer); absent key: unchanged
        h = PeTTaChainer(logic_config=specializing_config(a.vendor, spec["specializing"]))
    else:
        h = PeTTaChainer()
    # master-adopt-v2: upstream PeTTaChainer master load order (sph 24e37182 templates/README.md).  Only when the
    # spec says load_order == "master": declare every positive-only predicate (the KB-wide lower.predicates list
    # and each text's class symbols) BEFORE any statement, then the seeded master rules, then the atoms.  On that
    # engine a declaration after the statements about it changes nothing.  Without the key: the old path (arm A).
    if spec.get("load_order") == "master_ops":   # master-adopt-v2: wmtm/master_loader.plan ops, in recipe order
        from wmtm import master_loader as _ML   # t-2026-11-15-wmtm-master-shadow-wiring: one apply path
        pfails, fails = _ML.apply(h, [tuple(o) for o in (spec.get("master_ops") or [])])
        pre = []
    elif spec.get("load_order") == "master":
        for name in list(spec.get("positive_only") or []):
            try: h.set_positive_only_predicate(name)
            except Exception: pfails += 1
        pre = list(spec.get("master_rules") or [])
    else:
        pre = []
    for s in RULES + pre + spec["atoms"] + CANARY:
        try: h.add_atom(s)
        except Exception: fails += 1
    print("READY " + json.dumps({"add_fail": fails, "pred_fail": pfails, "load_order": spec.get("load_order") or "legacy",
                                 "petta": petta.__file__}), flush=True)
    for line in sys.stdin:
        g = line.strip()
        if not g: continue
        try:
            r = h.query("(: $prf %s $tv)" % g, steps=a.steps, timeout_sec=0)
            r = [r] if isinstance(r, str) else list(r or [])
        except Exception as e:
            r = None; print("ERR " + json.dumps(type(e).__name__), flush=True); continue
        print("RES " + json.dumps([str(x) for x in r]), flush=True)
    sys.exit(0)

# ---------------- outer ----------------
class Inner:
    def __init__(self):
        t = time.time()
        args = ["--inner", "--spec", a.spec, "--out", a.out, "--petta", a.petta, "--vendor", a.vendor, "--steps", str(a.steps)]
        if a.config:
            args += ["--config", a.config]
        self.p = subprocess.Popen([sys.executable, "-u", "-m", "wmtm.workers.pc_shadow"] + args,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  cwd=rc.DIST_ROOT, env=rc.worker_env(CFG), start_new_session=True)
        self.buf = b""; line = self.readline(a.warm_timeout); self.warm_s = round(time.time() - t, 3)
        self.ok = bool(line and line.startswith("READY "))
        self.info = json.loads(line[6:]) if self.ok else {"warm_fail": (line or "")[:200]}
    def readline(self, tmo):
        end = time.time() + tmo; fdn = self.p.stdout.fileno()
        while True:
            while b"\n" in self.buf:
                l, self.buf = self.buf.split(b"\n", 1); l = l.decode(errors="replace")
                if l.startswith(("READY ", "RES ", "ERR ")): return l
            rem = end - time.time()
            if rem <= 0: return None
            r, _, _ = select.select([fdn], [], [], rem)
            if not r: return None
            chunk = os.read(fdn, 65536)
            if not chunk: return None
            self.buf += chunk
    def kill(self):
        try: os.killpg(self.p.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        self.p.wait()

def parse_stv(proofs):
    import re
    for x in proofs:
        m = re.search(r"STV\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\)*\s*$", x)
        if m: return float(m.group(1)), float(m.group(2))
    return None

def ask(w, g, tmo):
    t = time.time(); w.p.stdin.write((g + "\n").encode()); w.p.stdin.flush()
    line = w.readline(tmo); dt = round(time.time() - t, 3)
    if line is None:
        w.kill(); return None, {"goal": g, "s": dt, "timeout": True, "ok": False}
    if line.startswith("ERR "):
        return w, {"goal": g, "s": dt, "timeout": False, "ok": False, "error": json.loads(line[4:])}
    r = json.loads(line[4:])
    if not isinstance(r, list) or not all(isinstance(x, str) for x in r):
        w.kill(); return None, {"goal": g, "s": dt, "timeout": False, "ok": False, "structural_fail": True}
    head = g.split()[0].lstrip("(")
    # rT 202b9379: a ground root with no derivation answers its population prior, "(: (population-prior ..) G TV)".
    # That is a base rate, not a proof of G (never materialized upstream, core_contract.md:165), so it never counts as ok.
    prior = [x for x in r if head in x and re.match(r"\(:\s*\(population-prior\b", x.strip())]
    derived = [x for x in r if head in x and x not in prior]
    ok = bool(derived)
    rec = {"goal": g, "s": dt, "timeout": False, "ok": ok, "n": len(r)}
    if prior:
        rec["prior"] = prior[0][:500]
    if r and not ok and not prior: rec["structural_fail"] = True
    r = derived or r
    if ok:
        tv = parse_stv(r)
        if tv: rec["stv"] = [round(tv[0], 4), round(tv[1], 4)]
        rec["proof"] = next((x for x in r if head in x), "")[:2000]
    return w, rec

t0 = time.time(); spec = json.load(open(a.spec))
RAW = list(spec.get("raw_items") or [])   # Track R: kept for the goal hook (the snapshot replaces the spec)
if "raw_items" in spec:  # built here, off the cycle path
    try:
        from wmtm.pc_shadow import snapshot_from_raw
        spec = snapshot_from_raw(spec, CFG, state_dir=os.path.dirname(os.path.abspath(a.out)))
    except Exception as e:
        spec.update(atoms=[], goals=[], build_error=type(e).__name__ + ": " + str(e)[:160])
    with open(a.spec + ".tmp", "w") as f: json.dump(spec, f)
    os.replace(a.spec + ".tmp", a.spec)
rec = {"mem_cap_mb": (MEM_CAP or 0) // (1 << 20), "prio": PRIO, "source": spec.get("source"), "cycle": spec.get("cycle"), "spec_ts": spec.get("ts"), "start_ts": t0, "k": spec.get("k"), "items": spec.get("items"),
       "atoms": len(spec["atoms"]), "goals_n": len(spec["goals"]), "timeout_s": a.timeout, "budget_s": a.budget, "steps": a.steps}
if spec.get("master_meta"): rec["master_meta"] = spec["master_meta"]  # master-adopt-v2: record what the master load put in
if spec.get("master_meta") is not None:   # master-adopt-v2: what arm B loaded (decls/rules), so the record alone shows it
    rec["master_meta"] = spec["master_meta"]
if CFG.get("shadow_kb_cache"):   # t-2026-12-01-wmtm-prequery-cache: fork of a warmed base image (default off)
    from wmtm.workers import pc_kbcache as _KBC
    _plain_inner = Inner
    def Inner():
        w = _KBC.CachedInner(a, CFG, spec, RULES, _plain_inner.readline, rc.worker_env(CFG), rc.DIST_ROOT)
        if not w.ok and (w.info.get("warm_fail") or "").startswith(("server_fail", "connect_fail")):
            w2 = _plain_inner(); w2.info["kb_cache"] = "fallback"; return w2
        return w
w = Inner(); rec["warm_s"] = w.warm_s; rec.update(w.info); res = []
if not w.ok:
    rec["status"] = "warm_fail"; w.kill()
else:
    w2, can = ask(w, CANARY_GOAL, a.timeout); w = w2 or Inner()
    w2, neg = ask(w, NEG_GOAL, a.timeout); w = w2 or Inner()
    rec["canary"] = can; rec["neg"] = neg
    if not (can["ok"] and not neg["ok"] and not neg["timeout"]):
        rec["status"] = "canary_fail"
    else:
        rec["status"] = "ok"; skipped = 0
        t0q = time.time(); rec["prequery_s"] = round(t0q - t0, 3)  # budget covers queries only (build+warm ate it under load)
        for g in spec["goals"]:
            left = a.budget - (time.time() - t0q)
            if left <= 0.05: skipped += 1; continue
            w2, r = ask(w, g, min(a.timeout, left)); res.append(r)
            if w2 is None:
                if a.budget - (time.time() - t0q) <= 0.5: w = None; skipped += len(spec["goals"]) - len(res); break
                w = Inner()
                if not w.ok: rec["status"] = "rewarm_fail"; w = None; skipped += len(spec["goals"]) - len(res); break
            else: w = w2
        rec["skipped_budget"] = skipped
    if w: w.kill()
if CFG.get("shadow_kb_cache") and CFG.get("shadow_kb_note_image") and rec.get("status") == "ok":
    try:   # t-2026-12-02-wmtm-prequery-note-diff-v2: warm an image with this cycle's expensive note groups (default off)
        rec["kb_note_image_build"] = _KBC.request_image(a, CFG, spec, RULES, rec)
    except Exception as e:
        rec["kb_note_image_build"] = "err " + type(e).__name__
for key in ("semparse_items", "unparsed_items", "facts", "build_s", "build_error", "skolem_goals", "gate", "goal_rank"):
    rec[key] = spec.get(key)
gm = spec.get("goal_meta") or {}             # rc2 (Track N): rank info per asked goal
for r in res:
    m = gm.get(r.get("goal"))
    if m:
        r.update(hops=m.get("hops"), score=m.get("score"), overlap=m.get("overlap"))
rec["queries"] = res
rec["pc_proved"] = sum(r["ok"] for r in res); rec["timeouts"] = sum(r["timeout"] for r in res)
rec["prio_end"] = PRIO_GUARD.stats() if PRIO_GUARD else None
rec["total_s"] = round(time.time() - t0, 3)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
rc.append_jsonl(a.out, rec, CFG.get("jsonl_max_bytes"))
try:  # Track I: only canary-passed, in-budget, structurally checked proofs; failed runs written too (readers admit nothing)
    from wmtm.pc_admit import write_admit_file
    write_admit_file(os.path.dirname(os.path.abspath(a.out)), rec, spec)
except Exception:
    pass
try:  # Track J: review log of gated facts and facts behind many conclusions
    from wmtm.parse_gate import review
    review(os.path.dirname(os.path.abspath(a.out)), rec, spec, CFG)
except Exception:
    pass
try:  # Track R: GoalChainer phase 1, log only (flags key goalchainer, off by default); gated by the canary above
    if CFG.get("goalchainer"):
        from wmtm.goals import run_shadow
        GCFG = CFG
        if CFG.get("goal_feed_store") and CFG.get("state_dir"):   # g01b: the worker reads the store, the engine never does
            try:
                with open(os.path.join(str(CFG["state_dir"]), "_wmtm_state.json")) as _fh:
                    GCFG = dict(CFG, goal_store_items=(json.load(_fh).get("store") or {}).get("items") or {})
            except Exception:
                GCFG = CFG
        run_shadow(RAW, rec, GCFG, source=spec.get("source"))   # catches, times and logs its own errors
except Exception as e:   # import / setup failure: log it, never disturb the worker
    try:
        os.makedirs(os.path.join(CFG.get("runtime_dir") or ".", "goalchainer"), exist_ok=True)
        rc.append_jsonl(os.path.join(CFG.get("runtime_dir") or ".", "goalchainer", "runs.jsonl"),
                        {"ts": time.time(), "status": "hook_error", "error": type(e).__name__ + ": " + str(e)[:160]},
                        CFG.get("jsonl_max_bytes"))
    except Exception:
        pass
if not a.keep_spec:
    try: os.unlink(a.spec)
    except OSError: pass
try:
    pf = os.path.join(os.path.dirname(os.path.abspath(a.out)), "worker.pid")
    if open(pf).read().strip() == str(os.getpid()): os.unlink(pf)
except OSError: pass
sys.exit(0 if rec["status"] == "ok" else 3)
