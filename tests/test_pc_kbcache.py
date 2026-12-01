"""t-2026-12-01-wmtm-prequery-cache: warmed-KB cache (fork-server).  Flag off by default; key covers every input of
the cached base; a changed note between cycles is never answered from a stale KB.  Integration tests skip without
vendored PeTTa (point WMTM_PC_PETTA / WMTM_PC_VENDOR at it)."""
import json, os, socket, subprocess, sys, time
import pytest
from wmtm import runtime_config as rc
from wmtm.workers import pc_kbcache as K

_CFG = rc.resolve()
HAVE_PC = os.path.isdir(os.path.join(_CFG["petta_dir"], "python")) and os.path.isdir(os.path.join(_CFG["pettachainer_dir"], "pettachainer"))

PREFIX = [["pred", "Member"], ["atom", "(: kb1 (Inheritance mammal animal) (STV 1.0 0.9))"]]


def _spec(note_ops, prefix=PREFIX, goals=()):
    return {"cycle": 1, "load_order": "master_ops", "master_ops": list(prefix) + list(note_ops), "atoms": [],
            "goals": list(goals)}


NOTE_A = [["atom", "(: n1__i_a (Member rex__i_a mammal) (STV 1.0 0.9))"]]
NOTE_B = [["atom", "(: n1__i_b (Member tom__i_b mammal) (STV 1.0 0.9))"]]


def test_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("WMTM_PC_SHADOW_KB_CACHE", raising=False)
    assert rc.resolve()["shadow_kb_cache"] is False


def test_split_point_is_first_note_scoped_op():
    assert K.split_point(_spec(NOTE_A)["master_ops"]) == 2
    assert K.split_point(PREFIX) == 2 and K.split_point(NOTE_A + PREFIX) == 0


def test_key_ignores_note_ops_but_covers_every_base_input(tmp_path):
    p, v = str(tmp_path / "p"), str(tmp_path / "v"); os.makedirs(p); os.makedirs(v)
    k0, cut = K.cache_key(_spec(NOTE_A), p, v, [])
    assert cut == 2 and K.cache_key(_spec(NOTE_B), p, v, [])[0] == k0          # note ops are re-applied per cycle
    pre2 = PREFIX[:1] + [["atom", "(: kb1 (Inheritance mammal animal) (STV 0.9 0.9))"]]
    assert K.cache_key(_spec(NOTE_A, prefix=pre2), p, v, [])[0] != k0           # prefix (rules/decls) changed
    assert K.cache_key(_spec(NOTE_A, prefix=PREFIX[::-1]), p, v, [])[0] != k0   # order changed
    assert K.cache_key(_spec(NOTE_A), p, v, ["(: r x)"])[0] != k0               # RULES changed
    assert K.cache_key(dict(_spec(NOTE_A), load_order="legacy"), p, v, [])[0] != k0
    open(os.path.join(v, "VERSION"), "w").write("x")
    assert K.cache_key(_spec(NOTE_A), p, v, [])[0] != k0                        # package pin changed
    assert K.cache_key(_spec(NOTE_A), p, str(tmp_path / "v2"), [])[0] != k0


def _run(tmp_path, out_dir, name, spec, cache):
    sp = tmp_path / ("%s.json" % name); sp.write_text(json.dumps(spec)); out = out_dir / "shadow.jsonl"
    env = dict(rc.worker_env(_CFG), WMTM_PC_SHADOW_KB_CACHE="1" if cache else "0", WMTM_PC_SHADOW_BUDGET="60")
    subprocess.run([sys.executable, "-m", "wmtm.workers.pc_shadow", "--spec", str(sp), "--out", str(out),
                    "--timeout", "10"], env=env, cwd=rc.DIST_ROOT, timeout=300)
    return json.loads(out.read_text().strip().splitlines()[-1])


def _answers(rec):
    return [(q["goal"], q["ok"], q.get("stv"), q.get("proof")) for q in rec["queries"]]


def _stop_server(d):
    try:
        pid = int(open(os.path.join(d, K.PIDF)).read().split()[0]); os.kill(pid, 9)
    except (OSError, ValueError):
        pass


@pytest.mark.skipif(not HAVE_PC, reason="vendored PeTTa / PeTTaChainer not present")
def test_note_change_between_cycles_never_uses_stale_kb(tmp_path):
    goals = ["(Member rex__i_a animal)", "(Member tom__i_b animal)"]
    on, off = tmp_path / "on", tmp_path / "off"; on.mkdir(); off.mkdir()
    try:
        r1 = _run(tmp_path, on, "c1", _spec(NOTE_A, goals=goals), True)
        r2 = _run(tmp_path, on, "c2", _spec(NOTE_B, goals=goals), True)     # note changed, base unchanged -> hit
        assert r1["status"] == r2["status"] == "ok" and r1["kb_cache"] == "miss" and r2["kb_cache"] == "hit"
        # regression (gc_thread): swipl's GC thread does not survive fork(); the server must turn it off before forking,
        # otherwise hits ran ~2x slower than a fresh build (probe3 c22130: 28.3 s vs 16.1 s).
        assert r1.get("kb_gc_thread") is False and r2.get("kb_gc_thread") is False
        ok2 = {q["goal"]: q["ok"] for q in r2["queries"]}
        assert ok2 == {"(Member rex__i_a animal)": False, "(Member tom__i_b animal)": True}   # A's note is gone
        assert _answers(r1) == _answers(_run(tmp_path, off, "o1", _spec(NOTE_A, goals=goals), False))
        assert _answers(r2) == _answers(_run(tmp_path, off, "o2", _spec(NOTE_B, goals=goals), False))
        # base (prefix) changed -> old server refused and replaced; answers follow the new base
        pre2 = [["pred", "Member"], ["atom", "(: kb1 (Inheritance mammal plant) (STV 1.0 0.9))"]]
        r3 = _run(tmp_path, on, "c3", _spec(NOTE_A, prefix=pre2, goals=goals), True)
        assert r3["status"] == "ok" and r3["kb_cache"] == "miss"
        assert not any(q["ok"] for q in r3["queries"])
    finally:
        _stop_server(str(on))


@pytest.mark.skipif(not HAVE_PC, reason="vendored PeTTa / PeTTaChainer not present")
def test_server_refuses_wrong_key(tmp_path):
    sp = tmp_path / "s.json"; sp.write_text(json.dumps(_spec(NOTE_A)))
    srv = subprocess.Popen([sys.executable, "-u", "-m", "wmtm.workers.pc_kbcache", "--spec", str(sp), "--dir", str(tmp_path),
                            "--petta", _CFG["petta_dir"], "--vendor", _CFG["pettachainer_dir"], "--idle", "60"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=rc.worker_env(_CFG), cwd=rc.DIST_ROOT,
                           start_new_session=True)
    try:
        assert srv.stdout.readline().startswith(b"SERVING ")
        s = socket.socket(socket.AF_UNIX); s.connect(str(tmp_path / K.SOCK))
        s.sendall((json.dumps({"key": "0" * 64, "spec": str(sp)}) + "\n").encode())
        assert s.makefile("rb").readline().decode().strip() == 'ERR "stale"'
        assert os.stat(tmp_path / K.SOCK).st_mode & 0o077 == 0          # owner-only socket (umask 077 at bind)
    finally:
        os.killpg(srv.pid, 9)


@pytest.mark.skipif(not HAVE_PC, reason="vendored PeTTa / PeTTaChainer not present")
def test_hit_child_runs_with_gc_thread_off(tmp_path):
    """Regression: swipl's GC thread does not survive fork(); the server must set gc_thread=false before forking,
    otherwise forked children ran ~2.6x slower (34 s vs 13 s on live c22131)."""
    on = tmp_path / "on"; on.mkdir()
    try:
        _run(tmp_path, on, "g1", _spec(NOTE_A), True)
        r = _run(tmp_path, on, "g2", _spec(NOTE_B), True)
        assert r["status"] == "ok" and r["kb_cache"] == "hit" and r["kb_gc_thread"] is False
    finally:
        _stop_server(str(on))
