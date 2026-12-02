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


# ---------------------------------------------------------------- t-2026-12-02-wmtm-prequery-note-diff-v2: note images
def test_note_image_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("WMTM_PC_SHADOW_KB_NOTE_IMAGE", raising=False)
    assert rc.resolve()["shadow_kb_note_image"] is False


def test_note_group_id_changes_with_any_op_change():
    a = _spec(NOTE_A)["master_ops"]; cut = K.split_point(a)
    (g1, _), = K.note_groups(a, cut)
    a2 = PREFIX + [["atom", "(: n1__i_a (Member rex__i_a mammal) (STV 0.9 0.9))"]]
    (g2, _), = K.note_groups(a2, cut)
    assert g1 != g2                                                    # a changed note is a different group
    two = K.note_groups(_spec(NOTE_A + [["pred", "Foo"]] + NOTE_B)["master_ops"], cut)
    assert len(two) == 2 and two[0][0] == g1                           # a pred run after atoms starts a new group


def test_pick_image_only_when_all_image_groups_are_in_this_cycle(tmp_path):
    d = str(tmp_path); key = "k" * 64
    spA = _spec(NOTE_A); cut = K.split_point(spA["master_ops"])
    gA = K.note_groups(spA["master_ops"], cut)[0][0]
    reg = {"pid": os.getpid(), "key": key, "hid": "ab" * 8, "gids": [gA], "costs": {gA: 1.0}, "ts": 1, "prefix": True}
    (tmp_path / ("kbimg_%s.json" % reg["hid"])).write_text(json.dumps(reg))
    assert K.pick_image(d, key, spA, cut)[1] == reg["hid"]
    assert K.pick_image(d, key, _spec(NOTE_B), cut) is None             # image holds A, cycle lacks A -> base
    assert K.pick_image(d, "x" * 64, spA, cut) is None                  # other base key -> never
    both = _spec(NOTE_A + [["pred", "Foo"]] + NOTE_B)
    assert K.pick_image(d, key, both, cut)[1] == reg["hid"]             # superset -> image, B appended
    ba = _spec(NOTE_B + [["pred", "Foo"]] + NOTE_A)
    assert K.pick_image(d, key, ba, cut) is None                        # A present but not first -> base (order matters)
    legacy = dict(reg); legacy.pop("prefix"); (tmp_path / ("kbimg_%s.json" % reg["hid"])).write_text(json.dumps(legacy))
    assert K.pick_image(d, key, spA, cut) is None                       # pre-fix (unordered) image -> never used
    reg["pid"] = 2 ** 22 + 12345; (tmp_path / ("kbimg_%s.json" % reg["hid"])).write_text(json.dumps(reg))
    assert K.pick_image(d, key, spA, cut) is None                       # dead image process -> ignored


@pytest.fixture
def short_dir():
    """Image sockets must fit AF_UNIX (107 bytes); pytest's default tmp path can be longer on some hosts."""
    import shutil, tempfile
    d = tempfile.mkdtemp(prefix="pkb", dir="/tmp")
    try:
        yield __import__("pathlib").Path(d)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _run_img(tmp_path, out_dir, name, spec, img):
    sp = tmp_path / ("%s.json" % name); sp.write_text(json.dumps(spec)); out = out_dir / "shadow.jsonl"
    env = dict(rc.worker_env(_CFG), WMTM_PC_SHADOW_KB_CACHE="1", WMTM_PC_SHADOW_BUDGET="60",
               WMTM_PC_SHADOW_KB_NOTE_IMAGE="1" if img else "0", WMTM_PC_SHADOW_KB_NOTE_IMAGE_MIN_S="0")
    subprocess.run([sys.executable, "-m", "wmtm.workers.pc_shadow", "--spec", str(sp), "--out", str(out),
                    "--timeout", "10"], env=env, cwd=rc.DIST_ROOT, timeout=300)
    return json.loads(out.read_text().strip().splitlines()[-1])


def _wait_image(d, n=1, tmo=120):
    end = time.time() + tmo
    while time.time() < end:
        regs = [f for f in os.listdir(d) if f.startswith("kbimg_") and f.endswith(".json")]
        if len(regs) >= n:
            return regs
        time.sleep(0.5)
    return []


def _stop_images(d):
    for f in os.listdir(d):
        if f.startswith("kbimg_") and f.endswith(".json"):
            try: os.kill(int(json.load(open(os.path.join(d, f)))["pid"]), 9)
            except (OSError, ValueError, KeyError): pass


@pytest.mark.skipif(not HAVE_PC, reason="vendored PeTTa / PeTTaChainer not present")
def test_note_image_never_answers_stale_and_matches_fresh(tmp_path, short_dir):
    goals = ["(Member rex__i_a animal)", "(Member tom__i_b animal)"]
    on, off = short_dir / "on", short_dir / "off"; on.mkdir(); off.mkdir()
    AB = NOTE_A + [["pred", "Member"]] + NOTE_B
    try:
        r1 = _run_img(tmp_path, on, "c1", _spec(NOTE_A, goals=goals), True)
        assert r1["status"] == "ok" and (r1.get("kb_note_image_build") or "").startswith("build ")
        assert _wait_image(str(on))
        # note A removed: the image (holding A) must not be used; answers follow B only
        r2 = _run_img(tmp_path, on, "c2", _spec(NOTE_B, goals=goals), True)
        assert r2["status"] == "ok" and not r2.get("kb_note_image")
        assert {q["goal"]: q["ok"] for q in r2["queries"]} == {goals[0]: False, goals[1]: True}
        assert _answers(r2) == _answers(_run(tmp_path, off, "o2", _spec(NOTE_B, goals=goals), False))
        # note B added on top of A: image used, only B applied, same answers as a fresh load
        r3 = _run_img(tmp_path, on, "c3", _spec(AB, goals=goals), True)
        assert r3["status"] == "ok" and r3.get("kb_note_image") and r3["kb_note_reused"] == 1 and r3["kb_note_applied"] == 1
        assert _answers(r3) == _answers(_run(tmp_path, off, "o3", _spec(AB, goals=goals), False))
        # note A changed inside (other STV): different group id -> image not used
        A2 = [["atom", "(: n1__i_a (Member rex__i_a mammal) (STV 0.5 0.9))"]]
        r4 = _run_img(tmp_path, on, "c4", _spec(A2, goals=goals), True)
        assert r4["status"] == "ok" and not r4.get("kb_note_image")
        assert _answers(r4) == _answers(_run(tmp_path, off, "o4", _spec(A2, goals=goals), False))
        # flag off with images alive: base only
        r5 = _run_img(tmp_path, on, "c5", _spec(AB, goals=goals), False)
        assert r5["status"] == "ok" and not r5.get("kb_note_image") and "kb_note_image_build" not in r5
    finally:
        _stop_images(str(on)); _stop_server(str(on))


def test_request_image_prefix_with_uncosted_group(tmp_path, monkeypatch):
    """The image is the ordered prefix up to the last expensive group, so it can hold cheap groups with no reported
    cost; request_image must still send the request (was KeyError on costs[g], so images never built)."""
    from types import SimpleNamespace
    sp = _spec(NOTE_A + [["pred", "Foo"]] + NOTE_B); cut = K.split_point(sp["master_ops"])
    (gA, _), (gB, _) = K.note_groups(sp["master_ops"], cut)
    monkeypatch.setattr(K, "cache_key", lambda *a, **k: ("k" * 64, cut))
    monkeypatch.setattr(K, "_server_alive", lambda d, key: 12345)
    monkeypatch.setattr(K, "_sock_ok", lambda p: True)               # not a socket-path test (review 2 F1)
    sent = []

    class FakeSock:
        def __init__(self, *a, **k): pass
        def settimeout(self, t): pass
        def connect(self, p): pass
        def sendall(self, b): sent.append(json.loads(b.decode()))
        def makefile(self, m):
            import io
            return io.BytesIO(b"ACK\n")
        def close(self): pass

    monkeypatch.setattr(K.socket, "socket", FakeSock)
    a = SimpleNamespace(out=str(tmp_path / "shadow.jsonl"), spec=str(tmp_path / "s.json"), petta="p", vendor="v")
    rec = {"kb_group_cost": {gB: 1.0}}                                 # gA cheap: no cost reported
    st = K.request_image(a, {"shadow_kb_note_image_min_s": 0.2}, sp, [], rec)
    assert st.startswith("build "), st
    assert sent and sent[0]["gids"] == [gA, gB]                        # ordered prefix, cheap group kept
    assert sent[0]["costs"] == {gA: None, gB: 1.0}


def test_request_image_reports_long_socket_path(tmp_path, monkeypatch):
    """Review 1 F3: past the AF_UNIX limit the image child's bind() failed silently; now the record says so."""
    from types import SimpleNamespace
    d = tmp_path / ("x" * 100); d.mkdir()
    sp = _spec(NOTE_A); cut = K.split_point(sp["master_ops"])
    monkeypatch.setattr(K, "cache_key", lambda *a, **k: ("k" * 64, cut))
    a = SimpleNamespace(out=str(d / "shadow.jsonl"), spec=str(d / "s.json"), petta="p", vendor="v")
    assert K.request_image(a, {}, sp, [], {}) == "sock_path_too_long"


def test_reap_other_key_images(tmp_path):
    """Review 1 F5: images of another base key (and dead registry entries) are stopped/removed."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "pc_kbcache"], start_new_session=True)
    try:
        old = {"pid": p.pid, "key": "o" * 64, "hid": "cd" * 8, "gids": [], "prefix": True}
        dead = {"pid": 2 ** 22 + 12345, "key": "k" * 64, "hid": "ef" * 8, "gids": [], "prefix": True}
        cur = {"pid": os.getpid(), "key": "k" * 64, "hid": "ab" * 8, "gids": [], "prefix": True}
        for r in (old, dead, cur):
            (tmp_path / ("kbimg_%s.json" % r["hid"])).write_text(json.dumps(r))
        K._reap_other_keys(str(tmp_path), "k" * 64)
        assert p.wait(timeout=5) != 0
        assert sorted(x.name for x in tmp_path.glob("kbimg_*.json")) == ["kbimg_%s.json" % cur["hid"]]
    finally:
        if p.poll() is None: p.kill()


def test_reap_never_kills_recycled_pid(tmp_path):
    """Review 2 F2: a registry pid recycled by an unrelated process is not killed; the stale file is removed."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
    try:
        r = {"pid": p.pid, "key": "o" * 64, "hid": "cd" * 8, "gids": [], "prefix": True}
        (tmp_path / ("kbimg_%s.json" % r["hid"])).write_text(json.dumps(r))
        K._reap_other_keys(str(tmp_path), "k" * 64)
        time.sleep(0.3)
        assert p.poll() is None
        assert not list(tmp_path.glob("kbimg_*.json"))
    finally:
        p.kill()
