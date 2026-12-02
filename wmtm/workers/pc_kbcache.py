"""Warmed-KB cache for the PeTTaChainer shadow (t-2026-12-01-wmtm-prequery-cache).  Flag shadow_kb_cache, default off.

A persistent fork-server keeps one PeTTaChainer that has been constructed and has had the note-free PREFIX of the
spec's load applied (master_ops before the first note-scoped op).  For each cycle the shadow worker connects over a
unix socket; the server fork()s, and the child (a copy-on-write image of the warmed base) applies the REST of the
load in the original order (remaining master_ops, pre rules, atoms, CANARY), prints READY and then answers the same
RES/ERR query protocol as the --inner child.  The parent image is never modified by a child, so one cycle can never
see another cycle's atoms.

Stale-KB safety: the server is built for exactly one key = sha256 of (prefix ops, RULES, load_order, petta and
pettachainer dirs + their MANIFEST/VERSION files, wmtm package version).  Every request carries the key computed from
the current spec and config; a mismatch is refused ("ERR stale") and the client replaces the server.  Any cut point
gives the same final engine state (same ops, same order); the cut only changes how much is reused.

Bounded memory: one base server per shadow_dir + at most one child at a time (the worker's busy guard); with
shadow_kb_note_image on, also up to shadow_kb_note_image_pool note-image servers (pool+1 warmed processes).  All
inherit the worker's RLIMIT_AS cap.  The server exits after shadow_kb_cache_idle_s without a request.
"""
import argparse, glob, hashlib, json, os, re, signal, socket, sys, time

SOCK, PIDF = "kbcache.sock", "kbcache.pid"
SUN_PATH_MAX = 107   # AF_UNIX sun_path is 108 bytes incl. NUL; a longer path makes bind() fail


def _sock_ok(path):
    return len(os.fsencode(path)) <= SUN_PATH_MAX


def split_point(ops):
    """Index of the first note-scoped op ('__' in its argument); everything before it is shared across cycles."""
    for i, o in enumerate(ops):
        if "__" in str(o[1]):
            return i
    return len(ops)


def _file_sha(p):
    try:
        with open(p, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def cache_key(spec, petta_dir, vendor_dir, rules):
    """Key of the warmed base image for this spec.  Covers everything the base was built from."""
    lo = spec.get("load_order") or "legacy"
    ops = [list(o) for o in (spec.get("master_ops") or [])] if lo == "master_ops" else []
    cut = split_point(ops)
    here = os.path.dirname(os.path.abspath(__file__))
    wv = [_file_sha(os.path.join(here, f)) for f in ("pc_kbcache.py", "pc_shadow_common.py", os.path.join("..", "master_loader.py"))]
    pins = {"petta": os.path.abspath(petta_dir), "vendor": os.path.abspath(vendor_dir), "wmtm": wv,
            "petta_files": [_file_sha(os.path.join(petta_dir, f)) for f in ("MANIFEST.sha256", "VERSION")],
            "vendor_files": [_file_sha(os.path.join(vendor_dir, f)) for f in ("MANIFEST.sha256", "VERSION")]}
    blob = json.dumps({"v": 1, "load_order": lo, "prefix": ops[:cut], "rules": list(rules), "pins": pins},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest(), cut


# ---------------------------------------------------------------- server side
def _serve(a):
    sys.path.insert(0, os.path.join(a.petta, "python")); sys.path.insert(0, a.vendor)
    os.environ["PETTA_PATH"] = a.petta
    import petta
    from pettachainer.pettachainer import PeTTaChainer
    from wmtm import master_loader as ML
    from wmtm.workers.pc_shadow_common import RULES, CANARY
    spec = json.load(open(a.spec))
    key, cut = cache_key(spec, a.petta, a.vendor, RULES)
    lo = spec.get("load_order") or "legacy"
    ops = [tuple(o) for o in (spec.get("master_ops") or [])] if lo == "master_ops" else []
    h = PeTTaChainer()
    pf0, af0 = ML.apply(h, ops[:cut]) if cut else (0, 0)
    # swipl's GC thread does not survive fork(); children then run ~2.6x slower (34 s vs 13 s, c22131).
    # Collect in the calling thread instead, so forked children keep normal speed.
    try:
        petta.janus.query_once("set_prolog_flag(gc_thread, false)"); GC_THREAD = False
    except Exception:
        GC_THREAD = None
    path = os.path.join(a.dir, SOCK)
    try:
        os.unlink(path)
    except OSError:
        pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old = os.umask(0o077); s.bind(path); os.umask(old)
    s.listen(2); s.settimeout(float(a.idle))
    with open(os.path.join(a.dir, PIDF), "w") as fh:
        fh.write("%d %s" % (os.getpid(), key))
    print("SERVING " + key, flush=True)
    ctx = {"key": key, "cut": cut, "lo": lo, "pf0": pf0, "af0": af0, "have": frozenset(), "hid": None,
           "dir": a.dir, "idle": float(a.idle), "gc": GC_THREAD}
    _loop(s, h, ctx)
    try:
        os.unlink(path)
    except OSError:
        pass


def note_groups(ops, cut, starts=None):
    """t-2026-12-02-wmtm-prequery-note-diff-v2: the note part of a master_ops load (ops[cut:]) cut into groups, each a
    run of pred ops plus the atoms after it (one note's load).  The id is the sha256 of the group's ops, so a note
    whose ops change in any way is a different group; ids, never note text, leave this function.
    starts (t-2026-12-02-wmtm-prequery-stable-order, spec["note_starts"], only with shadow_note_stable_order): op
    indices where a note begins; a group never spans two notes, so appending a note never changes an earlier group."""
    gr, cur, st = [], None, set(starts or ())
    for i, o in enumerate(ops[cut:], cut):
        if cur is None or (o[0] == "pred" and cur[-1][0] == "atom") or i in st:
            cur = []; gr.append(cur)
        cur.append(tuple(o))
    return [(hashlib.sha256(json.dumps([list(x) for x in g]).encode()).hexdigest()[:16], g) for g in gr]


def _loop(s, h, ctx):
    """Accept loop shared by the base server and note-image servers: one fork()ed child per connection, so a
    child's atoms never reach the parent image.  Exits after ctx['idle'] seconds without a connection."""
    s.settimeout(ctx["idle"])
    while True:
        try:
            while os.waitpid(-1, os.WNOHANG)[0]:
                pass
        except ChildProcessError:
            pass
        try:
            conn, _ = s.accept()
        except socket.timeout:
            break
        pid = os.fork()
        if pid:
            conn.close(); continue
        s.close(); signal.signal(signal.SIGTERM, signal.SIG_DFL)
        try:
            _handle(conn, h, ctx)
        except Exception:
            pass
        os._exit(0)


def _handle(conn, h, ctx):
    import petta
    from wmtm import master_loader as ML
    from wmtm.workers.pc_shadow_common import RULES, CANARY
    rf = conn.makefile("rb"); wf = conn.makefile("wb", buffering=0)
    def out(line): wf.write((line + "\n").encode())
    req = json.loads(rf.readline().decode())
    key, cut, lo = ctx["key"], ctx["cut"], ctx["lo"]
    if req.get("key") != key:
        out("ERR " + json.dumps("stale")); return
    if req.get("op") == "image":
        return _become_image(conn, out, h, ctx, req)
    sp = json.load(open(req["spec"]))
    sops = [tuple(o) for o in (sp.get("master_ops") or [])] if lo == "master_ops" else []
    pf = af = 0; info = {}
    if lo == "master_ops" and (ctx["have"] or req.get("note_image")):
        gr = note_groups(sops, cut, sp.get("note_starts")); ids = [g for g, _ in gr]
        seq = list(ctx.get("seq") or ())
        if ctx["have"] and (len(set(ids)) != len(ids) or ids[:len(seq)] != seq):
            out("ERR " + json.dumps("stale")); return      # image is not an exact ordered prefix of this cycle's groups
        cost = {}
        for gid, gops in gr:                               # image = exact ordered prefix, so this keeps recipe order
            if gid in ctx["have"]:
                continue
            t = time.time(); p_, f_ = ML.apply(h, gops); pf += p_; af += f_; cost[gid] = round(time.time() - t, 4)
        info = {"kb_note_image": ctx["hid"], "kb_note_reused": len(ctx["have"]), "kb_note_applied": len(cost),
                "kb_group_cost": {g: c for g, c in cost.items() if c >= float(req.get("cost_min", 0.05))}}
    elif lo == "master_ops":
        pf, af = ML.apply(h, sops[cut:])
    pf += ctx["pf0"]; af += ctx["af0"]
    pre = []
    if lo == "master":
        for name in list(sp.get("positive_only") or []):
            try: h.set_positive_only_predicate(name)
            except Exception: pf += 1
        pre = list(sp.get("master_rules") or [])
    for st in RULES + pre + sp["atoms"] + CANARY:
        try: h.add_atom(st)
        except Exception: af += 1
    rd = {"add_fail": af, "pred_fail": pf, "load_order": lo, "petta": petta.__file__, "kb_cache": "hit",
          "kb_key": key[:16], "kb_prefix_ops": cut, "kb_child": os.getpid(), "kb_gc_thread": ctx["gc"]}
    rd.update(info)
    out("READY " + json.dumps(rd))
    steps = int(req.get("steps") or 2000)
    for line in rf:
        g = line.decode(errors="replace").strip()
        if not g: continue
        try:
            r = h.query("(: $prf %s $tv)" % g, steps=steps, timeout_sec=0)
            r = [r] if isinstance(r, str) else list(r or [])
        except Exception as e:
            out("ERR " + json.dumps(type(e).__name__)); continue
        out("RES " + json.dumps([str(x) for x in r]))


def _become_image(conn, out, h, ctx, req):
    """Child of the BASE server: load the requested note groups (ids from a cycle that had them) on top of the base,
    then serve cycles from that image.  Only built from the base (no images of images)."""
    from wmtm import master_loader as ML
    wseq = list(req.get("gids") or []); want = set(wseq); hid = str(req.get("hid") or "")
    if ctx["have"] or ctx["lo"] != "master_ops" or not want or not re.fullmatch(r"[0-9a-f]{8,64}", hid):
        out("ERR " + json.dumps("bad_image_request")); return
    sp = json.load(open(req["spec"]))
    gr = note_groups([tuple(o) for o in (sp.get("master_ops") or [])], ctx["cut"], sp.get("note_starts")); ids = [g for g, _ in gr]
    if len(set(ids)) != len(ids) or len(want) != len(wseq) or ids[:len(wseq)] != wseq:
        out("ERR " + json.dumps("bad_image_request")); return  # image = exact ordered prefix only (atom order changes answers)
    if not _sock_ok(os.path.join(ctx["dir"], "kbimg_%s.sock" % hid)):
        out("ERR " + json.dumps("sock_path_too_long")); return   # bind() would fail silently in the forked child
    out("ACK"); conn.close()
    t = time.time(); pf = af = 0
    for gid, gops in gr:
        if gid in want:
            p_, f_ = ML.apply(h, gops); pf += p_; af += f_
    if pf or af:
        return                                             # an image with a failed op is never served
    sockp = os.path.join(ctx["dir"], "kbimg_%s.sock" % hid); regp = os.path.join(ctx["dir"], "kbimg_%s.json" % hid)
    try:
        os.unlink(sockp)
    except OSError:
        pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old = os.umask(0o077); s.bind(sockp); os.umask(old); s.listen(2)
    costs = req.get("costs") or {}
    reg = {"pid": os.getpid(), "key": ctx["key"], "hid": hid, "gids": wseq, "prefix": True,
           "costs": {g: costs.get(g) for g in wseq}, "ts": time.time(), "build_s": round(time.time() - t, 3)}
    with open(regp + ".tmp", "w") as fh:
        json.dump(reg, fh)
    os.replace(regp + ".tmp", regp)
    try:
        _loop(s, h, dict(ctx, have=frozenset(want), seq=tuple(wseq), hid=hid))
    finally:
        for f in (sockp, regp):
            try:
                os.unlink(f)
            except OSError:
                pass

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--dir", required=True)
    ap.add_argument("--petta", required=True); ap.add_argument("--vendor", required=True)
    ap.add_argument("--idle", type=float, default=3600.0)
    _serve(ap.parse_args())


# ---------------------------------------------------------------- client side (used by the shadow worker's outer)
class _P:
    """Duck-types the bits of subprocess.Popen that pc_shadow.Inner/ask use (stdin.write/flush, stdout.fileno)."""
    def __init__(self, sock):
        self.sock = sock; self.stdin = sock.makefile("wb", buffering=0); self.stdout = sock


def _server_alive(d, key):
    try:
        pid, k = open(os.path.join(d, PIDF)).read().split()
        pid = int(pid); os.kill(pid, 0)
    except (OSError, ValueError):
        return None
    try:
        st = open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[0]
        if st == "Z":
            return None
    except OSError:
        return None
    return pid if k == key else -pid


def _stop(pid):
    try: os.killpg(pid, signal.SIGKILL)
    except OSError:
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass


class CachedInner:
    """Same interface as pc_shadow.Inner, backed by a fork of the warmed base image."""
    def __init__(self, a, cfg, spec, rules, readline_fn, env, cwd):
        import select, subprocess
        t = time.time(); self.buf = b""; self.child = None; self.p = None
        d = os.path.dirname(os.path.abspath(a.out)); key, cut = cache_key(spec, a.petta, a.vendor, rules)
        alive = _server_alive(d, key); built = False
        if alive is not None and alive < 0:
            _stop(-alive); alive = None
        if alive is None:
            srv = subprocess.Popen([sys.executable, "-u", "-m", "wmtm.workers.pc_kbcache", "--spec", a.spec, "--dir", d,
                                    "--petta", a.petta, "--vendor", a.vendor,
                                    "--idle", str(float(cfg.get("shadow_kb_cache_idle_s") or 3600.0))],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   cwd=cwd, env=env, start_new_session=True)
            end = t + a.warm_timeout; got = b""
            while b"\n" not in got and time.time() < end:
                r, _, _ = select.select([srv.stdout], [], [], max(0.0, end - time.time()))
                if not r: break
                c = os.read(srv.stdout.fileno(), 4096)
                if not c: break
                got += c
            srv.stdout.close()
            if not got.startswith(("SERVING " + key).encode()):
                _stop(srv.pid); self._fail("server_fail", t); return
            built = True
        socks = []
        if cfg.get("shadow_kb_note_image") and spec.get("load_order") == "master_ops":   # note-diff-v2: note image
            pick = pick_image(d, key, spec, cut)
            if pick:
                socks.append(pick)
        socks.append((os.path.join(d, SOCK), None))
        self._readline = readline_fn; line = None; self.img = None
        for sockp, hid in socks:                           # an image that refuses (stale/gone) falls back to the base
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.connect(sockp)
                s.sendall((json.dumps({"key": key, "spec": os.path.abspath(a.spec), "steps": a.steps,
                                       "note_image": bool(cfg.get("shadow_kb_note_image")),
                                       "cost_min": _cost_min(cfg)}) + "\n").encode())
            except OSError as e:
                line = "connect_fail " + type(e).__name__; continue
            self.p = _P(s); self.buf = b""
            line = readline_fn(self, max(0.1, a.warm_timeout - (time.time() - t)))
            if (line and line.startswith("READY ")) or hid is None:
                self.img = hid; break
            try: s.close()
            except OSError: pass
            self.p = None
        if self.p is None:
            self._fail(line or "connect_fail", t); return
        self.warm_s = round(time.time() - t, 3)
        self.ok = bool(line and line.startswith("READY "))
        self.info = json.loads(line[6:]) if self.ok else {"warm_fail": (line or "")[:200]}
        if self.ok:
            self.child = self.info.get("kb_child")
            self.info["kb_cache"] = "miss" if built else "hit"

    def _fail(self, why, t):
        self.warm_s = round(time.time() - t, 3); self.ok = False; self.info = {"warm_fail": why, "kb_cache": "fail"}

    def readline(self, tmo):
        return self._readline(self, tmo)

    def kill(self):
        if self.child:
            try: os.kill(int(self.child), signal.SIGKILL)
            except OSError: pass
            self.child = None
        if self.p:
            try: self.p.sock.close()
            except OSError: pass


# ---------------------------------------------------------------- note images (t-2026-12-02-wmtm-prequery-note-diff-v2)
def _pid_alive(pid):
    try:
        pid = int(pid); os.kill(pid, 0)
        return open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, ValueError, TypeError, IndexError):
        return False


def _images(d, key):
    out = []
    for f in glob.glob(os.path.join(d, "kbimg_*.json")):
        try:
            r = json.load(open(f))
        except (OSError, ValueError):
            continue
        if r.get("key") == key and _pid_alive(r.get("pid")):
            out.append(r)
    return out


def _is_kbcache(pid):
    """True if pid is a pc_kbcache process (image servers are forks of the base, so they share its cmdline)."""
    try:
        return b"pc_kbcache" in open("/proc/%d/cmdline" % int(pid), "rb").read()
    except (OSError, ValueError, TypeError):
        return False


def _reap_other_keys(d, key):
    """Stop live images built for another base key (e.g. the base exited on idle, then the key changed) and remove
    registry files of dead images, so old-key images do not linger until their own idle timeout."""
    for f in glob.glob(os.path.join(d, "kbimg_*.json")):
        try:
            r = json.load(open(f))
        except (OSError, ValueError):
            continue
        alive = _pid_alive(r.get("pid"))
        if alive and r.get("key") == key:
            continue
        if alive and _is_kbcache(r.get("pid")):            # pid may be recycled after a killpg'd image: check first
            _stop(int(r["pid"]))
        for p in (f, os.path.join(d, "kbimg_%s.sock" % r.get("hid"))):
            try: os.unlink(p)
            except OSError: pass


def pick_image(d, key, spec, cut):
    """The live note image (same base key) whose groups are ALL in this cycle's note groups, saving the most load
    time; None if there is none.  A group id is a hash of the group's ops, so a changed note never matches."""
    ids = [g for g, _ in note_groups([tuple(o) for o in (spec.get("master_ops") or [])], cut, spec.get("note_starts"))]
    if len(set(ids)) != len(ids):
        return None
    have = set(ids); best = None
    for r in _images(d, key):
        g = list(r.get("gids") or [])
        if not r.get("prefix") or ids[:len(g)] != g:      # exact ordered prefix only: load order = recipe order
            continue
        sc = sum(float((r.get("costs") or {}).get(g) or 0) for g in r["gids"])
        if best is None or sc > best[0]:
            best = (sc, os.path.join(d, "kbimg_%s.sock" % r["hid"]), r["hid"])
    return best[1:] if best else None


def request_image(a, cfg, spec, rules, rec):
    """After a cycle: ask the base server for an image holding this cycle's EXPENSIVE note groups (measured load
    time >= shadow_kb_note_image_min_s).  Keeps at most shadow_kb_note_image_pool images (oldest evicted).
    Returns a short status string for the shadow record."""
    if spec.get("load_order") != "master_ops":
        return "skip"
    d = os.path.dirname(os.path.abspath(a.out)); key, cut = cache_key(spec, a.petta, a.vendor, rules)
    ids = [g for g, _ in note_groups([tuple(o) for o in (spec.get("master_ops") or [])], cut, spec.get("note_starts"))]
    if len(set(ids)) != len(ids):
        return "dup_groups"
    if not _sock_ok(os.path.join(d, "kbimg_%s.sock" % ("0" * 16))):
        return "sock_path_too_long"                       # image socket would exceed the AF_UNIX limit: say so
    _reap_other_keys(d, key)
    regs = _images(d, key); costs = {}
    for r in regs:
        if r.get("hid") == rec.get("kb_note_image"):
            costs.update({g: c for g, c in (r.get("costs") or {}).items() if c is not None})
    costs.update(rec.get("kb_group_cost") or {})
    thr = cfg.get("shadow_kb_note_image_min_s"); thr = 0.2 if thr is None else float(thr)
    last = max((i for i, g in enumerate(ids) if float(costs.get(g) or 0) >= thr), default=-1)
    if last < 0:
        return "none"
    pool = max(1, int(cfg.get("shadow_kb_note_image_pool") or 2))
    fr = _fracs(cfg)
    if fr == [1.0]:   # default: one image, ordered prefix up to the last expensive group (unchanged since note-diff-v2)
        return _request_one(d, key, a, ids[:last + 1], costs, regs, pool)
    # t-2026-12-02-wmtm-prequery-stable-order: images of several prefix lengths (shadow_kb_note_image_fracs), so a
    # removed note late in the order still leaves a shorter image usable.  With the stable order a note group is never
    # re-inserted before its old place, so an image that is not a prefix of this cycle can never match again: stop it.
    if cfg.get("shadow_note_stable_order"):
        for r in [r for r in regs if list(r.get("gids") or []) != ids[:len(r.get("gids") or [])]]:
            _drop(d, r); regs.remove(r)
    outs, cuts = [], sorted({min(last + 1, max(1, int(round(len(ids) * f)))) for f in fr}, reverse=True)
    pool = max(pool, len(cuts))                 # room for every prefix length of this cycle
    hids = {hashlib.sha256(("prefix " + " ".join(ids[:n])).encode()).hexdigest()[:16] for n in cuts}
    for n in cuts:
        outs.append(_request_one(d, key, a, ids[:n], costs, regs, pool, keep=hids))
        if outs[-1].startswith("build "):       # registry appears only when the image is loaded: count it as pending
            regs.append({"hid": outs[-1].split()[1], "ts": time.time(), "pending": True})
    return "; ".join(outs)


def _drop(d, r):
    _stop(int(r["pid"]))
    for f in ("kbimg_%s.sock" % r["hid"], "kbimg_%s.json" % r["hid"]):
        try: os.unlink(os.path.join(d, f))
        except OSError: pass


def _request_one(d, key, a, want, costs, regs, pool, keep=()):
    """Ask the base server for one image of the ordered prefix want; the oldest images go first if the pool is full
    (never one in keep, nor one requested in this call that is still loading)."""
    hid = hashlib.sha256(("prefix " + " ".join(want)).encode()).hexdigest()[:16]
    if any(r.get("hid") == hid for r in regs):
        return "exists " + hid
    old = sorted([r for r in regs if not r.get("pending") and r.get("hid") not in keep], key=lambda r: r.get("ts") or 0)
    for r in old[:max(0, len(regs) - pool + 1)]:
        _drop(d, r); regs.remove(r)
    alive = _server_alive(d, key)
    if not alive or alive < 0:
        return "no_server"
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(10.0); s.connect(os.path.join(d, SOCK))
        s.sendall((json.dumps({"key": key, "op": "image", "spec": os.path.abspath(a.spec), "gids": want,
                               "costs": {g: costs.get(g) for g in want}, "hid": hid}) + "\n").encode())
        line = s.makefile("rb").readline().decode(errors="replace").strip(); s.close()
    except OSError as e:
        return "image_fail " + type(e).__name__
    return ("build %s %d" % (hid, len(want))) if line == "ACK" else "refused"


def _fracs(cfg):
    """shadow_kb_note_image_fracs: comma-separated prefix lengths as shares of the cycle's note groups; '' = [1.0]."""
    try:
        fr = sorted({float(x) for x in str(cfg.get("shadow_kb_note_image_fracs") or "").split(",") if x.strip()})
    except ValueError:
        fr = []
    fr = [f for f in fr if 0.0 < f <= 1.0]
    return fr or [1.0]


def _cost_min(cfg):
    """Group costs below this are not reported (keeps the shadow record small); never above the image threshold."""
    thr = cfg.get("shadow_kb_note_image_min_s"); thr = 0.2 if thr is None else float(thr)
    return min(0.05, thr)
