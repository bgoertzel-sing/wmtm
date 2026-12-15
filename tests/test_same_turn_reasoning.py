"""t-2026-12-14-wmtm-r08-same-turn-conclusions: runtime_config same_turn_reasoning (default off).

When on (reasoner=pettachainer), cycle() runs a separate short pass over this turn's new items (own dir, pidfile and
process group), kills it at same_turn_wait_s, and admits + logs its conclusions before forgetting (rework 1).  _same_turn_admit never raises.
"""
import time

from wmtm import runtime_config as rc
from wmtm.orchestrator import CycleResult, WMTMOrchestrator
from wmtm.store import WMTMStore


def _orch():
    return WMTMOrchestrator(WMTMStore(capacity=4), use_goalchainer=False)


def _cfg(tmp_path, cap=0.3):
    return {"shadow_dir": str(tmp_path), "same_turn_wait_s": cap}


def test_flags_default_off(monkeypatch):
    monkeypatch.delenv("WMTM_SAME_TURN_REASONING", raising=False)
    monkeypatch.delenv("WMTM_SAME_TURN_WAIT", raising=False)
    cfg = rc.resolve(None, environ={})
    assert cfg["same_turn_reasoning"] is False
    assert cfg["same_turn_wait_s"] == 3.0


def test_flags_env_on():
    cfg = rc.resolve(None, environ={"WMTM_SAME_TURN_REASONING": "1", "WMTM_SAME_TURN_WAIT": "2.5"})
    assert cfg["same_turn_reasoning"] is True and cfg["same_turn_wait_s"] == 2.5


def _seed(o, user=True, t0=None):
    if user:
        o.store.admit("req-1", "Alice is a doctor and doctors are people", source_type="user", initial_sti=5.0)
    o.turn_t0 = t0 if t0 is not None else time.time() - 1.0


def test_no_new_items_launches_nothing(tmp_path, monkeypatch):
    import wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1); o.turn_t0 = time.time() + 100
    monkeypatch.setattr(ps, "launch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not launch")))
    assert o._same_turn_admit(_cfg(tmp_path), r, None) == []
    st = r.reasoner_info["same_turn"]
    assert st["launched"] is False and st["skipped"] == "no_new_items" and st["admitted"] == 0


def test_scoped_to_new_items_own_dir(tmp_path, monkeypatch):
    import wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1)
    o.store.admit("old-1", "an old note", source_type="recalled")
    o.store.get("old-1").created_at = time.time() - 3600
    _seed(o)
    seen = {}
    def fake_launch(spec, cfg=None, out_dir=None, module=None):
        seen.update(spec=spec, cfg=cfg, out_dir=out_dir); return None
    monkeypatch.setattr(ps, "launch", fake_launch)
    o._same_turn_admit(_cfg(tmp_path), r, 999)
    ids = [x["id"] for x in seen["spec"]["raw_items"]]
    assert ids == ["req-1"]                       # only this turn's items, not the old note
    assert seen["out_dir"] == str(tmp_path / "same_turn") and seen["cfg"]["shadow_dir"] == seen["out_dir"]
    assert seen["cfg"]["shadow_budget_s"] == 0.3 and seen["spec"]["source"] == "same_turn"


def test_finished_run_admitted_and_logged(tmp_path, monkeypatch):
    import json, wmtm.pc_shadow as ps
    from types import SimpleNamespace as NS
    o = _orch(); r = CycleResult(cycle=1); _seed(o)
    o.pc_admit_state = {"consumed_run": "bg-run"}
    monkeypatch.setattr(ps, "launch", lambda *a, **k: 4321)
    monkeypatch.setattr(rc, "busy", lambda pf, max_age=None: False)
    it = NS(id="derived-pc_deduction-1-abc", derived_from=["req-1"], attention=NS(sti=1.5))
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: ([it], {"run": "st-run", "admitted": 1}))
    items = o._same_turn_admit(_cfg(tmp_path), r, 1234)
    st = r.reasoner_info["same_turn"]
    assert items == [it] and r.pc_admitted == 1 and st["finished"] is True and st["killed"] is False
    assert o.pc_admit_state == {"consumed_run": "bg-run"}   # background run bookkeeping untouched
    rows = [json.loads(l) for l in open(tmp_path / "same_turn" / "admit_log.jsonl")]
    assert len(rows) == 1 and rows[0]["id"] == it.id and rows[0]["derived_from"] == ["req-1"]


def test_cap_kills_process_group(tmp_path, monkeypatch):
    import subprocess, os, wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1); _seed(o)
    sdir = tmp_path / "same_turn"
    def real_launch(spec, cfg=None, out_dir=None, module=None):
        os.makedirs(out_dir, exist_ok=True)
        p = subprocess.Popen(["sh", "-c", "sleep 30 & sleep 30"], start_new_session=True)
        open(os.path.join(out_dir, "worker.pid"), "w").write(str(p.pid)); real_launch.p = p
        return p.pid
    monkeypatch.setattr(ps, "launch", real_launch)
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: (_ for _ in ()).throw(AssertionError("must not admit")))
    t0 = time.time()
    assert o._same_turn_admit(_cfg(tmp_path, cap=0.3), r, None) == []
    el = time.time() - t0
    st = r.reasoner_info["same_turn"]
    assert st["killed"] is True and st["finished"] is False and 0.28 <= el < 1.5
    pgid = real_launch.p.pid
    time.sleep(0.1)
    out = subprocess.run(["pgrep", "-g", str(pgid)], capture_output=True, text=True).stdout.strip()
    assert out == ""                              # whole group gone, not just abandoned


def test_stale_admit_file_removed(tmp_path, monkeypatch):
    import os, wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1); _seed(o)
    os.makedirs(tmp_path / "same_turn"); (tmp_path / "same_turn" / "admit.json").write_text("{}")
    monkeypatch.setattr(ps, "launch", lambda *a, **k: None)
    o._same_turn_admit(_cfg(tmp_path), r, None)
    assert not (tmp_path / "same_turn" / "admit.json").exists()


def test_admit_error_never_raises(tmp_path, monkeypatch):
    import wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1); _seed(o)
    monkeypatch.setattr(ps, "launch", lambda *a, **k: 4321)
    monkeypatch.setattr(rc, "busy", lambda pf, max_age=None: False)
    def boom(cfg):
        raise RuntimeError("x")
    monkeypatch.setattr(o, "admit_reasoner", boom)
    assert o._same_turn_admit(_cfg(tmp_path), r, 1234) == []
    assert r.reasoner_info["same_turn"]["error"].startswith("RuntimeError")


def test_cap_kills_own_session_descendants(tmp_path, monkeypatch):
    """The real worker's inner child uses start_new_session: the kill must reach it too."""
    import subprocess, os, sys, wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1); _seed(o)
    code = "import subprocess,time;subprocess.Popen(['sleep','30'],start_new_session=True);time.sleep(30)"
    def real_launch(spec, cfg=None, out_dir=None, module=None):
        os.makedirs(out_dir, exist_ok=True)
        p = subprocess.Popen([sys.executable, "-c", code], start_new_session=True)
        open(os.path.join(out_dir, "worker.pid"), "w").write(str(p.pid)); real_launch.p = p
        return p.pid
    monkeypatch.setattr(ps, "launch", real_launch)
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: (_ for _ in ()).throw(AssertionError("must not admit")))
    from wmtm.orchestrator import _descendants
    o._same_turn_admit(_cfg(tmp_path, cap=0.5), r, None)
    st = r.reasoner_info["same_turn"]
    assert st["killed"] is True and st["killed_desc"] >= 1
    time.sleep(0.1)
    assert real_launch.p.poll() is not None
    assert _descendants(real_launch.p.pid) == []


def test_stale_user_item_excluded(tmp_path, monkeypatch):
    """review 2 finding 3: an hour-old user item must not reach the same-turn worker."""
    import wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1)
    o.store.admit("old-user", "an hour-old user request", source_type="user")
    o.store.get("old-user").created_at = time.time() - 3600
    _seed(o)
    seen = {}
    def fake_launch(spec, cfg=None, out_dir=None, module=None):
        seen.update(spec=spec); return None
    monkeypatch.setattr(ps, "launch", fake_launch)
    o._same_turn_admit(_cfg(tmp_path), r, 999)
    assert [x["id"] for x in seen["spec"]["raw_items"]] == ["req-1"]
    assert r.reasoner_info["same_turn"]["new_items"] == 1


def test_no_turn_t0_launches_nothing(tmp_path, monkeypatch):
    import wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1)
    o.store.admit("u", "a user note", source_type="user"); o.turn_t0 = 0.0
    monkeypatch.setattr(ps, "launch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not launch")))
    assert o._same_turn_admit(_cfg(tmp_path), r, None) == []


def test_recalled_this_turn_excluded(tmp_path, monkeypatch):
    """review 2 finding 3: items recalled (re-admitted) this turn are not the new note's items."""
    import wmtm.pc_shadow as ps
    o = _orch(); r = CycleResult(cycle=1)
    _seed(o)
    o.store.admit("rec-1", "a recalled journal cluster", source_type="recalled")
    seen = {}
    monkeypatch.setattr(ps, "launch", lambda spec, cfg=None, out_dir=None, module=None: seen.update(spec=spec))
    o._same_turn_admit(_cfg(tmp_path), r, 999)
    assert "rec-1" not in [x["id"] for x in seen["spec"]["raw_items"]]
