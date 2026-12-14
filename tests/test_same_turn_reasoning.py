"""t-2026-12-14-wmtm-r08-same-turn-conclusions: runtime_config same_turn_reasoning (default off).

When on (reasoner=pettachainer), cycle() waits up to same_turn_wait_s for the worker it just launched and admits
that run's conclusions in the same turn instead of one turn later.  _same_turn_admit never raises.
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


def test_no_launch_admits_nothing(tmp_path, monkeypatch):
    o = _orch(); r = CycleResult(cycle=1)
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: (_ for _ in ()).throw(AssertionError("must not admit")))
    assert o._same_turn_admit(_cfg(tmp_path), r, None) == []
    assert r.reasoner_info["same_turn"]["launched"] is False and r.reasoner_info["same_turn"]["admitted"] == 0


def test_finished_worker_admitted_same_turn(tmp_path, monkeypatch):
    o = _orch(); r = CycleResult(cycle=1)
    calls = {"n": 0}
    monkeypatch.setattr(rc, "busy", lambda pf, max_age=None: (calls.__setitem__("n", calls["n"] + 1) or calls["n"] < 3))
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: (["a", "b"], {"run": "r1", "admitted": 2}))
    items = o._same_turn_admit(_cfg(tmp_path), r, 1234)
    st = r.reasoner_info["same_turn"]
    assert items == ["a", "b"] and r.pc_admitted == 2
    assert st["finished"] is True and st["admitted"] == 2 and st["info"]["run"] == "r1"
    assert st["waited_s"] < 0.3


def test_timeout_falls_back_to_lag(tmp_path, monkeypatch):
    o = _orch(); r = CycleResult(cycle=1)
    monkeypatch.setattr(rc, "busy", lambda pf, max_age=None: True)
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: (_ for _ in ()).throw(AssertionError("must not admit")))
    t0 = time.time()
    assert o._same_turn_admit(_cfg(tmp_path, cap=0.2), r, 1234) == []
    el = time.time() - t0
    st = r.reasoner_info["same_turn"]
    assert 0.18 <= el < 1.0 and st["finished"] is False and st["admitted"] == 0 and r.pc_admitted == 0


def test_admit_error_never_raises(tmp_path, monkeypatch):
    o = _orch(); r = CycleResult(cycle=1)
    monkeypatch.setattr(rc, "busy", lambda pf, max_age=None: False)
    def boom(cfg):
        raise RuntimeError("x")
    monkeypatch.setattr(o, "admit_reasoner", boom)
    assert o._same_turn_admit(_cfg(tmp_path), r, 1234) == []
    assert r.reasoner_info["same_turn"]["error"] == "RuntimeError"


def test_nothing_admissible_is_empty(tmp_path, monkeypatch):
    o = _orch(); r = CycleResult(cycle=1)
    monkeypatch.setattr(rc, "busy", lambda pf, max_age=None: False)
    monkeypatch.setattr(o, "admit_reasoner", lambda cfg: (None, {"skipped": "consumed", "admitted": 0}))
    assert o._same_turn_admit(_cfg(tmp_path), r, 1234) == []
    assert r.reasoner_info["same_turn"]["finished"] is True and r.pc_admitted == 0
