"""t-2026-12-02-wmtm-prequery-stable-order: flag shadow_note_stable_order (default off).  Notes keep the previous
cycle's order and new notes go at the end, so the previous cycle's note groups stay an ordered prefix and a note image
can be reused; a removed or edited note breaks the prefix and the image is not used (never a stale image).
Synthetic notes only (no note-derived content).  Integration test skips without vendored PeTTa."""
import json, os
import pytest
from wmtm import master_loader as ML, runtime_config as rc
from wmtm.workers import pc_kbcache as K

PREFIX = [["pred", "Member"], ["atom", "(: kb1 (Inheritance mammal animal) (STV 1.0 0.9))"]]


def _notes(*ids):
    return [(n, {"prior": n}) for n in ids]


def _order(tmp_path, *ids, cycle=1):
    out, st = ML.stable_note_order(_notes(*ids), str(tmp_path), cycle)
    assert all(p == {"prior": n} for n, p in out)                  # each note keeps its own parse
    return [n for n, _ in out], st


def test_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("WMTM_PC_SHADOW_NOTE_STABLE_ORDER", raising=False)
    assert rc.resolve()["shadow_note_stable_order"] is False


def test_order_stable_across_cycles_new_appended(tmp_path):
    o1, s1 = _order(tmp_path, "a", "b", "c")
    assert o1 == ["a", "b", "c"] and s1["state"] == "new" and s1["appended"] == 0
    o2, s2 = _order(tmp_path, "d", "c", "a", "b", cycle=2)          # cache order moved: kept notes do not move
    assert o2 == ["a", "b", "c", "d"] and s2["state"] == "loaded" and s2["kept"] == 3 and s2["appended"] == 1
    assert s2["removed"] == 0 and s2["first_removed"] is None and s2["moved_vs_cache"] == 4
    o3, s3 = _order(tmp_path, "a", "c", "d", "e", cycle=3)          # b removed (position 1), e new
    assert o3 == ["a", "c", "d", "e"] and s3["removed"] == 1 and s3["first_removed"] == 1
    o4, s4 = _order(tmp_path, "b", "a", "c", "d", "e", cycle=4)     # b comes back: appended, not at its old place
    assert o4 == ["a", "c", "d", "e", "b"] and s4["appended"] == 1
    saved = json.load(open(tmp_path / ML.ORDER_FILE))
    assert saved == {"v": 1, "cycle": 4, "ids": o4}
    for st in (s1, s2, s3, s4):                                     # stats: counts and a hash, never note ids
        assert not any(isinstance(v, str) and v in "abcde" for v in st.values())
    assert s4["order_sha"] != s3["order_sha"]


def test_order_bad_or_missing_state_falls_back_to_cache_order(tmp_path):
    (tmp_path / ML.ORDER_FILE).write_text("{not json")
    o, st = _order(tmp_path, "b", "a")
    assert o == ["b", "a"] and st["state"] == "bad"
    (tmp_path / ML.ORDER_FILE).write_text(json.dumps({"v": 1, "ids": [1, 2]}))
    o, st = _order(tmp_path, "b", "a")
    assert o == ["b", "a"] and st["state"] == "bad"
    (tmp_path / ML.ORDER_FILE).write_text(json.dumps({"v": 1, "ids": ["zz", "a", "a"]}))   # unknown ids ignored
    o, st = _order(tmp_path, "b", "a")
    assert o == ["a", "b"] and st["state"] == "loaded" and st["removed"] == 1
    o, st = ML.stable_note_order(_notes("b", "a"), None)              # no state dir: cache order, nothing written
    assert [n for n, _ in o] == ["b", "a"] and st["state"] == "no_dir"


def _ops(order, edit=None):
    """master_ops for notes in this order: prefix, then per note one atom-only group (no pred, so the old
    pred/atom-run grouping would merge consecutive notes), plus note_starts as plan(note_starts=True) gives."""
    ops, starts = list(PREFIX), []
    for n in order:
        starts.append(len(ops))
        stv = "0.5" if n == edit else "1.0"
        ops.append(["atom", "(: s__%s (Member x__%s mammal) (STV %s 0.9))" % (n, n, stv)])
    return {"cycle": 1, "load_order": "master_ops", "master_ops": ops, "atoms": [], "goals": [], "note_starts": starts}


def _gids(spec):
    return [g for g, _ in K.note_groups([tuple(o) for o in spec["master_ops"]], K.split_point(spec["master_ops"]),
                                        spec.get("note_starts"))]


def test_note_groups_cut_at_note_starts():
    ab, abc = _ops(["a", "b"]), _ops(["a", "b", "c"])
    assert len(_gids(ab)) == 2 and _gids(abc)[:2] == _gids(ab)      # appending a note keeps earlier group ids
    merged = lambda s: dict(s, note_starts=None)
    assert len(_gids(merged(ab))) == 1                              # without starts: atom-only notes merge,
    assert _gids(merged(abc))[0] != _gids(merged(ab))[0]            # so an append would change the last group


def _image(tmp_path, spec, key):
    g = _gids(spec)
    reg = {"pid": os.getpid(), "key": key, "hid": "cd" * 8, "gids": g, "costs": {x: 1.0 for x in g}, "ts": 1,
           "prefix": True}
    (tmp_path / ("kbimg_%s.json" % reg["hid"])).write_text(json.dumps(reg))
    return reg["hid"]


def test_image_reused_on_append_invalidated_on_edit_or_remove(tmp_path):
    st = tmp_path / "state"; st.mkdir(); d = tmp_path / "srv"; d.mkdir(); key = "k" * 64
    o1, _ = ML.stable_note_order(_notes("a", "b", "c"), str(st), 1)
    s1 = _ops([n for n, _ in o1]); hid = _image(d, s1, key); cut = K.split_point(s1["master_ops"])
    o2, _ = ML.stable_note_order(_notes("d", "a", "b", "c"), str(st), 2)   # new note first in cache order
    s2 = _ops([n for n, _ in o2])
    assert [n for n, _ in o2] == ["a", "b", "c", "d"] and K.pick_image(str(d), key, s2, cut)[1] == hid
    cache_order = _ops(["d", "a", "b", "c"])                              # today's order: not a prefix -> base
    assert K.pick_image(str(d), key, cache_order, cut) is None
    assert K.pick_image(str(d), key, _ops(["a", "b", "c", "d"], edit="b"), cut) is None   # edited note -> base
    o3, _ = ML.stable_note_order(_notes("a", "c", "d"), str(st), 3)        # b removed -> prefix broken -> base
    assert K.pick_image(str(d), key, _ops([n for n, _ in o3]), cut) is None
    assert K.pick_image(str(d), key, _ops(["a", "b"]), cut) is None        # cycle shorter than the image -> base


HAVE_PC = os.path.isdir(os.path.join(rc.resolve()["petta_dir"], "python")) and \
    os.path.isdir(os.path.join(rc.resolve()["pettachainer_dir"], "pettachainer"))


@pytest.mark.skipif(not HAVE_PC, reason="vendored PeTTa / PeTTaChainer not present")
def test_stable_order_image_hit_matches_fresh_and_edit_never_stale(tmp_path):
    import shutil, tempfile
    from test_pc_kbcache import _run, _run_img, _answers, _wait_image, _stop_images, _stop_server
    sd = __import__("pathlib").Path(tempfile.mkdtemp(prefix="pso", dir="/tmp"))
    on, off = sd / "on", sd / "off"; on.mkdir(); off.mkdir()
    goals = ["(Member x__a animal)", "(Member x__b animal)", "(Member x__c animal)"]
    def spec(order, edit=None):
        s = _ops(order, edit); s["goals"] = goals; return s
    try:
        r1 = _run_img(tmp_path, on, "c1", spec(["a", "b"]), True)
        assert r1["status"] == "ok" and (r1.get("kb_note_image_build") or "").startswith("build ")
        assert _wait_image(str(on))
        r2 = _run_img(tmp_path, on, "c2", spec(["a", "b", "c"]), True)   # appended note: image hit, only c applied
        assert r2["status"] == "ok" and r2.get("kb_note_image") and r2["kb_note_reused"] == 2 and r2["kb_note_applied"] == 1
        assert _answers(r2) == _answers(_run(tmp_path, off, "o2", spec(["a", "b", "c"]), False))
        assert all(q["ok"] for q in r2["queries"])
        r3 = _run_img(tmp_path, on, "c3", spec(["a", "b", "c"], edit="a"), True)   # edited first note: never the image
        assert r3["status"] == "ok" and not r3.get("kb_note_image")
        assert _answers(r3) == _answers(_run(tmp_path, off, "o3", spec(["a", "b", "c"], edit="a"), False))
    finally:
        _stop_images(str(on)); _stop_server(str(on)); shutil.rmtree(sd, ignore_errors=True)

def test_image_fracs_parse_and_default():
    assert K._fracs({}) == [1.0] and K._fracs({"shadow_kb_note_image_fracs": ""}) == [1.0]
    assert K._fracs({"shadow_kb_note_image_fracs": "1,0.5, 0.25"}) == [0.25, 0.5, 1.0]
    assert K._fracs({"shadow_kb_note_image_fracs": "x"}) == [1.0] and K._fracs({"shadow_kb_note_image_fracs": "0,2"}) == [1.0]
    assert rc.resolve()["shadow_kb_note_image_fracs"] == ""


def _fake_server(monkeypatch, cut, live):
    """request_image against a fake base server: every request is ACKed; 'live' holds the fake image registry."""
    import io
    sent, stopped = [], []
    monkeypatch.setattr(K, "cache_key", lambda *a, **k: ("k" * 64, cut))
    monkeypatch.setattr(K, "_server_alive", lambda d, key: 12345)
    monkeypatch.setattr(K, "_sock_ok", lambda p: True)
    monkeypatch.setattr(K, "_reap_other_keys", lambda d, key: None)
    monkeypatch.setattr(K, "_images", lambda d, key: [dict(r) for r in live])
    monkeypatch.setattr(K, "_stop", lambda pid: stopped.append(pid))

    class FakeSock:
        def __init__(self, *a, **k): pass
        def settimeout(self, t): pass
        def connect(self, p): pass
        def sendall(self, b): sent.append(json.loads(b.decode()))
        def makefile(self, m): return io.BytesIO(b"ACK\n")
        def close(self): pass
    monkeypatch.setattr(K.socket, "socket", FakeSock)
    return sent, stopped


def test_request_image_fracs_builds_prefixes_and_drops_dead_images(tmp_path, monkeypatch):
    from types import SimpleNamespace
    spec = _ops(["a", "b", "c", "d"]); cut = K.split_point(spec["master_ops"]); g = _gids(spec)
    import hashlib
    h1 = hashlib.sha256(("prefix " + g[0]).encode()).hexdigest()[:16]
    alive_ok = {"pid": 11, "key": "k" * 64, "hid": h1, "gids": g[:1], "ts": 1, "prefix": True}
    dead = {"pid": 22, "key": "k" * 64, "hid": "bb" * 8, "gids": [g[0], "f" * 16], "ts": 2, "prefix": True}
    sent, stopped = _fake_server(monkeypatch, cut, [alive_ok, dead])
    a = SimpleNamespace(out=str(tmp_path / "shadow.jsonl"), spec=str(tmp_path / "s.json"), petta="p", vendor="v")
    rec = {"kb_group_cost": {x: 1.0 for x in g}}
    cfg = {"shadow_kb_note_image_min_s": 0.2, "shadow_kb_note_image_fracs": "0.25,0.5,1", "shadow_note_stable_order": True,
           "shadow_kb_note_image_pool": 2}
    st = K.request_image(a, cfg, spec, [], rec)
    assert [s["gids"] for s in sent] == [g, g[:2]]                   # 1.0 and 0.5; 0.25 = g[:1] exists already
    assert st.split("; ")[2] == "exists " + h1 and st.split("; ")[0].startswith("build ")
    assert stopped == [22]                                            # not a prefix of this cycle: stopped for good
    # default fracs: exactly one image up to the last expensive group, old eviction rule
    sent2, stopped2 = _fake_server(monkeypatch, cut, [alive_ok, dead])
    st2 = K.request_image(a, {"shadow_kb_note_image_min_s": 0.2, "shadow_kb_note_image_pool": 2}, spec, [], rec)
    assert st2.startswith("build ") and ";" not in st2 and [s["gids"] for s in sent2] == [g]
    assert stopped2 == [11]                                           # pool 2: the oldest makes room (as before)

@pytest.mark.skipif(not HAVE_PC, reason="vendored PeTTa / PeTTaChainer not present")
def test_short_prefix_image_survives_a_later_removal(tmp_path, monkeypatch):
    """fracs: after cycle 1 (a, b, c) images of [a] and [a, b, c] exist; cycle 2 removes b, so only the [a] image is a
    prefix: it is used (1 group reused), the full image is not, and the answers equal a fresh load."""
    import shutil, tempfile
    from test_pc_kbcache import _run, _answers, _wait_image, _stop_images, _stop_server, _CFG
    import subprocess, sys
    sd = __import__("pathlib").Path(tempfile.mkdtemp(prefix="psf", dir="/tmp"))
    on, off = sd / "on", sd / "off"; on.mkdir(); off.mkdir()
    goals = ["(Member x__a animal)", "(Member x__b animal)", "(Member x__c animal)"]
    def spec(order):
        s = _ops(order); s["goals"] = goals; return s
    def run_img(name, sp):
        p = tmp_path / ("%s.json" % name); p.write_text(json.dumps(sp)); out = on / "shadow.jsonl"
        env = dict(rc.worker_env(_CFG), WMTM_PC_SHADOW_KB_CACHE="1", WMTM_PC_SHADOW_BUDGET="60",
                   WMTM_PC_SHADOW_KB_NOTE_IMAGE="1", WMTM_PC_SHADOW_KB_NOTE_IMAGE_MIN_S="0",
                   WMTM_PC_SHADOW_KB_NOTE_IMAGE_FRACS="0.34,1", WMTM_PC_SHADOW_NOTE_STABLE_ORDER="1")
        subprocess.run([sys.executable, "-m", "wmtm.workers.pc_shadow", "--spec", str(p), "--out", str(out),
                        "--timeout", "10"], env=env, cwd=rc.DIST_ROOT, timeout=300)
        return json.loads(out.read_text().strip().splitlines()[-1])
    try:
        r1 = run_img("c1", spec(["a", "b", "c"]))
        assert r1["status"] == "ok" and r1["kb_note_image_build"].count("build ") == 2, r1.get("kb_note_image_build")
        assert len(_wait_image(str(on), n=2)) == 2
        r2 = run_img("c2", spec(["a", "c"]))
        assert r2["status"] == "ok" and r2.get("kb_note_image") and r2["kb_note_reused"] == 1 and r2["kb_note_applied"] == 1
        assert _answers(r2) == _answers(_run(tmp_path, off, "o2", spec(["a", "c"]), False))
        assert [q["ok"] for q in r2["queries"]] == [True, False, True]
        assert len([f for f in os.listdir(on) if f.startswith("kbimg_") and f.endswith(".json")]) <= 2
    finally:
        _stop_images(str(on)); _stop_server(str(on)); shutil.rmtree(sd, ignore_errors=True)
