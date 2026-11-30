"""M-02 (t-2026-11-30-wmtm-m02-usefulness; design s3.5, s12.1 "UtilityTracker: use/miss recording, scoring").

usefulness_signal (default off) separates display from use.  The synthetic replay below drives the orchestrator in
the order the user path (wmtm.api.WMTM.context_for) runs a turn: observe() echo check -> settle last turn's display ->
recall matches -> cycle (forget_phase: utility tick) -> display (record_shown / record_use).  The api tests drive the
real WMTM api end to end.
"""
import json
import os

import pytest

from wmtm import context as _ctx
from wmtm.api import WMTM, WMTMConfig
from wmtm.orchestrator import WMTMOrchestrator
from wmtm.store import WMTMStore
from wmtm.utility import UtilityTracker, UtilityRecord, usefulness_cfg

import test_api as _ta

ON = {"usefulness_signal": True}


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for k in list(os.environ):
        if k.startswith("WMTM_") and k not in ("WMTM_PARSE_BUDGET_DIR",):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)


TEXT = {
    "echoed": "the kestrel archive stores zebra quartz codewords in vault seven",
    "shown": "the heron ledger lists copper turbine invoices from granite harbour",
    "never": "the osprey manifest names violet lantern cargo bound for marble quay",
}


def _orch(flag, monkeypatch):
    if flag:
        monkeypatch.setenv("WMTM_USEFULNESS_SIGNAL", "1")
    orch = WMTMOrchestrator(WMTMStore(capacity=50), use_goalchainer=False)
    orch._cycle = 1          # tick 0 would equal a fresh item's last_used (0), which every path reads as a use
    for k, t in TEXT.items():
        orch.store.admit(k, t, initial_sti=50.0)
    return orch


def _turn(orch, shown=(), reply="", recall=()):
    """One user turn, in the api order."""
    if reply:
        _ctx.check_response_feedback([("response", reply)], orch.store, orch)
    orch._sync_eviction_cfg()
    u = orch.utility
    if u.cfg is not None:
        u.settle_shown(orch._cycle)
        for iid in recall:
            u.mark_relevant(iid, orch._cycle)
    orch.forget_phase()
    orch._cycle += 1
    for iid in shown:
        (u.record_shown if u.cfg is not None else u.record_use)(iid, orch._cycle)


def _replay(flag, monkeypatch):
    """6 turns: 'echoed' and 'shown' are displayed in turns 0-4; the reply checked in turn 2 echoes 'echoed';
    'never' is in the store but never shown, recalled or used."""
    orch = _orch(flag, monkeypatch)
    for t in range(6):
        _turn(orch, shown=("echoed", "shown") if t < 5 else (), reply=TEXT["echoed"] if t == 2 else "")
    return orch


# ------------------------------------------------------------------------------------------------- (a) (b) (c)

def test_a_displayed_never_used_scores_below_echoed_once(monkeypatch):
    orch = _replay(True, monkeypatch)
    u = orch.utility
    shown, echoed = u.get_record("shown"), u.get_record("echoed")
    assert shown.shown_count == 5 and shown.use_count == 0 and shown.inferred_from_count == 0
    assert echoed.use_count == 1
    assert orch.store.get("shown").utility < orch.store.get("echoed").utility
    assert orch.store.get("echoed").utility > 0


def test_a_flag_off_display_is_use_today(monkeypatch):
    """Today (flag off): the displayed-only item gets a use per display: utility 5 * 2.0, never a miss."""
    orch = _replay(False, monkeypatch)
    rec = orch.utility.get_record("shown")
    assert rec.use_count == 5 and rec.shown_count == 0 and rec.miss_count == 1    # only the undisplayed last turn
    assert orch.store.get("shown").utility == pytest.approx(9.7)


def test_b_displayed_unused_accrues_misses_never_relevant_accrues_none(monkeypatch):
    orch = _replay(True, monkeypatch)
    u = orch.utility
    assert u.get_record("shown").miss_count == 5          # every settled display without an echo
    assert u.get_record("echoed").miss_count == 4         # the echoed turn is a use, not a miss
    never = u.get_record("never")
    assert never.miss_count == 0 and never.total_ticks_alive == 6 and never.use_count == 0


def test_b_recall_match_unused_is_a_miss_used_is_not(monkeypatch):
    orch = _orch(True, monkeypatch)
    _turn(orch, recall=("never",))
    assert orch.utility.get_record("never").miss_count == 1
    _turn(orch, recall=("echoed",), reply=TEXT["echoed"])
    rec = orch.utility.get_record("echoed")
    assert rec.miss_count == 0 and rec.use_count == 1


def test_b_flag_off_every_unused_item_misses(monkeypatch):
    orch = _replay(False, monkeypatch)
    assert orch.utility.get_record("never").miss_count == 6


def test_c_recent_use_scores_higher_than_old_use(monkeypatch):
    orch = _orch(True, monkeypatch)
    _turn(orch, reply=TEXT["echoed"])                     # 'echoed' used at tick 0
    for _ in range(9):
        _turn(orch)
    _turn(orch, reply=TEXT["shown"])                      # 'shown' used at tick 10
    a, b = orch.utility.get_record("echoed"), orch.utility.get_record("shown")
    assert a.use_count == b.use_count == 1 and a.miss_count == b.miss_count == 0
    assert a.total_ticks_alive == b.total_ticks_alive
    assert orch.store.get("shown").utility > orch.store.get("echoed").utility > 0


def test_gap5_trivial_restatement_with_flag_on(monkeypatch):
    import test_design_s12_gapcheck as g
    monkeypatch.setenv("WMTM_USEFULNESS_SIGNAL", "1")
    g.test_s3_5_trivial_restatement_ranked_below_nontrivial_conclusion()


# ------------------------------------------------------------------------------------------------- scoring

def test_score_decay_age_and_display_weight():
    cfg = usefulness_cfg({"usefulness_signal": True, "utility_half_life": 10.0, "utility_age_penalty": 0.1,
                          "utility_display_weight": 0.5})
    r = UtilityRecord("x", use_count=2, last_use_tick=0, shown_count=4, total_ticks_alive=10)
    # 2 uses * 2.0 * 0.5 ** (10/10) + 4 * 0.5 - 10 * 0.1 = 2.0 + 2.0 - 1.0
    assert r.score(10, cfg) == pytest.approx(3.0)
    r2 = UtilityRecord("y", inferred_from_count=2, last_inferred_tick=10)
    assert r2.score(10, cfg) == pytest.approx(3.0)
    assert r.score(10, None) == r.utility_score == 4.0


def test_usefulness_cfg_off_by_default_and_bad_values_fall_back():
    assert usefulness_cfg({}) is None and usefulness_cfg(None) is None
    c = usefulness_cfg({"usefulness_signal": True, "utility_half_life": 0, "utility_age_penalty": -1,
                        "utility_display_weight": "x"})
    assert c == {"display_weight": 0.0, "half_life": 20.0, "age_penalty": 0.0}


def test_to_dict_flag_off_shape_unchanged_and_roundtrip():
    t = UtilityTracker()
    t.record_use("a", 3); t.record_miss("b", 3); t.record_inferred_from("a", 3)
    d = t.to_dict()
    assert set(d["records"]["a"]) == {"item_id", "use_count", "miss_count", "last_use_tick", "total_ticks_alive",
                                      "inferred_from_count"}
    assert t.get_record("a").last_inferred_tick == 0          # the tick is kept only with the flag on
    t.cfg = usefulness_cfg(ON)
    t.record_shown("a", 4); t.record_inferred_from("a", 5)
    t2 = UtilityTracker.from_dict(t.to_dict())
    r = t2.get_record("a")
    assert (r.shown_count, r.last_shown_tick, r.last_inferred_tick, r.shown_pending) == (1, 4, 5, True)


def test_automated_ticks_do_not_judge_a_pending_display(monkeypatch):
    orch = _orch(True, monkeypatch)
    _turn(orch, shown=("shown",))
    for _ in range(3):                                    # automated forget phases: no settle, no echo check
        orch.forget_phase(); orch._cycle += 1
    assert orch.utility.get_record("shown").miss_count == 0
    _turn(orch, reply=TEXT["shown"])                      # the next user turn echoes it: a use, no miss
    rec = orch.utility.get_record("shown")
    assert rec.use_count == 1 and rec.miss_count == 0


# ------------------------------------------------------------------------------------------------- real api

def _api_turns(tmp_path, flag, n=5, fresh=False):
    """fresh=True: a new WMTM instance per turn (state restored from the state file), the pattern Iter uses live
    and tools/m02_replay.py uses; fresh=False keeps one instance across turns."""
    if flag:
        (tmp_path / "_wmtm_flags.json").write_text(json.dumps(ON))
    q = "what is the canary codeword in the kestrel archive?"

    def mk():
        return WMTM(WMTMConfig(state_dir=tmp_path, journal=_ta.ListJournal(_ta.CANARY + _ta.DECOY), reasoner="off",
                               use_pln=False))
    m = mk()
    reply = None
    for _ in range(n):
        if fresh:
            m = mk()
        m.observe({"user": q, "assistant": reply})
        ctx = m.context_for(q)
        assert ctx and "zebra-quartz-41" in ctx
        reply = "I cannot say anything about that right now, sorry for the inconvenience."   # no echo
    st = json.loads((tmp_path / "_wmtm_state.json").read_text())
    return st["utility"]["records"][_ta.CANARY_ID], st


def test_api_displayed_only_item_gains_no_use_with_flag_on(tmp_path):
    rec, st = _api_turns(tmp_path, True)
    assert rec["use_count"] == 0 and rec["shown_count"] == 5 and rec["miss_count"] >= 4
    assert st["store"]["items"][_ta.CANARY_ID]["utility"] == 0.0


def test_api_fresh_instance_per_turn_displayed_only_item_gains_no_use_with_flag_on(tmp_path):
    # M-02 review 1: on the per-turn-instance path observe() ran its echo check before the flag was loaded, so the
    # query match credited 4 uses in 5 turns.  It must behave exactly as the persistent instance does.
    rec, st = _api_turns(tmp_path, True, fresh=True)
    assert rec["use_count"] == 0 and rec["shown_count"] == 5 and rec["miss_count"] >= 4
    assert st["store"]["items"][_ta.CANARY_ID]["utility"] == 0.0


def test_api_fresh_instance_matches_persistent_instance_flag_on(tmp_path):
    a = tmp_path / "a"; b = tmp_path / "b"; a.mkdir(); b.mkdir()
    ra, _ = _api_turns(a, True, fresh=False)
    rb, _ = _api_turns(b, True, fresh=True)
    keys = ("use_count", "miss_count", "shown_count", "last_use_tick")
    assert {k: ra.get(k) for k in keys} == {k: rb.get(k) for k in keys}


def test_api_fresh_instance_flag_off_display_and_query_still_count_as_use(tmp_path):
    rec, _ = _api_turns(tmp_path, False, fresh=True)
    assert rec["use_count"] >= 5 and "shown_count" not in rec


def test_api_flag_off_display_still_counts_as_use(tmp_path):
    rec, st = _api_turns(tmp_path, False)
    assert rec["use_count"] >= 5 and "shown_count" not in rec and "shown_pending" not in rec   # 5 displays (+ query)
