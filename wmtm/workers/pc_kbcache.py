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

Bounded memory: one server per shadow_dir (one cached image) + at most one child at a time (the worker's busy guard);
both inherit the worker's RLIMIT_AS cap.  The server exits after shadow_kb_cache_idle_s without a request.
"""
import argparse, hashlib, json, os, signal, socket, sys, time

SOCK, PIDF = "kbcache.sock", "kbcache.pid"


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
        rf = conn.makefile("rb"); wf = conn.makefile("wb", buffering=0)
        def out(line): wf.write((line + "\n").encode())
        try:
            req = json.loads(rf.readline().decode())
            if req.get("key") != key:
                out("ERR " + json.dumps("stale")); os._exit(0)
            sp = json.load(open(req["spec"]))
            sops = [tuple(o) for o in (sp.get("master_ops") or [])] if lo == "master_ops" else []
            pf, af = ML.apply(h, sops[cut:]) if lo == "master_ops" else (0, 0)
            pf += pf0; af += af0
            pre = []
            if lo == "master":
                for name in list(sp.get("positive_only") or []):
                    try: h.set_positive_only_predicate(name)
                    except Exception: pf += 1
                pre = list(sp.get("master_rules") or [])
            for st in RULES + pre + sp["atoms"] + CANARY:
                try: h.add_atom(st)
                except Exception: af += 1
            out("READY " + json.dumps({"add_fail": af, "pred_fail": pf, "load_order": lo, "petta": petta.__file__,
                                       "kb_cache": "hit", "kb_key": key[:16], "kb_prefix_ops": cut, "kb_child": os.getpid(), "kb_gc_thread": GC_THREAD}))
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
        except Exception:
            pass
        os._exit(0)
    try:
        os.unlink(path)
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
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.connect(os.path.join(d, SOCK))
            s.sendall((json.dumps({"key": key, "spec": os.path.abspath(a.spec), "steps": a.steps}) + "\n").encode())
        except OSError as e:
            self._fail("connect_fail " + type(e).__name__, t); return
        self.p = _P(s)
        self._readline = readline_fn
        line = readline_fn(self, max(0.1, a.warm_timeout - (time.time() - t)))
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
