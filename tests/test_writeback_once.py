"""t-2026-12-01-wmtm-writeback-once: the active-set write-back writes each id at most once per item lifetime.

Bug (t-2026-11-30-wmtm-m03-promotion, result 1): WritebackManager._written_back was not in snapshot_state, and Iter
builds a fresh WMTM (fresh orchestrator) every turn, so every resident recalled item with age >= 30 and utility >= 2.0
was written again on every user turn.  Fix: the written ids are persisted under the snapshot key "writeback", pruned
to resident ids (bounded by the store capacity; an evicted item's lifetime is over).  runtime_config active_writeback
(default true) turns the active-set write-back off entirely.

The api tests drive the real per-turn path (wmtm.api.WMTM.observe + context_for, one fresh instance per turn, state
restored from the state file), as Iter does live.
"""
import json
import os
from collections import Counter

import pytest

from wmtm import runtime_config as rc
from wmtm.api import WMTM, WMTMConfig
from wmtm.orchestrator import CycleResult, WMTMOrchestrator
from wmtm.store import WMTMStore
from wmtm.writeback import WritebackManager

import test_api as _ta

Q = "what is the canary codeword in the kestrel archive?"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for k in list(os.environ):
        if k.startswith("WMTM_") and k not in ("WMTM_PARSE_BUDGET_DIR",):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)


def _cluster_id(note):
    line = next((l for l in note.splitlines() if l.startswith("(MemoryCluster ")), "")
    return line[len("(MemoryCluster "):].rstrip(")")


def _api_run(tmp_path, n=40, fresh=True, flags=None, drop_key=False):
    """n user turns through the real api.  fresh: a new WMTM per turn (Iter's pattern).  drop_key: delete the
    snapshot's "writeback" key before every turn (negative control: the pre-fix state file)."""
    if flags is not None:
        (tmp_path / rc.FLAGS_FILENAME).write_text(json.dumps(flags))
    journal = _ta.ListJournal(_ta.CANARY + _ta.DECOY)
    sfile = tmp_path / "_wmtm_state.json"

    def mk():
        return WMTM(WMTMConfig(state_dir=tmp_path, journal=journal, reasoner="off", use_pln=False))
    m = mk()
    per_turn = []
    for _ in range(n):
        if drop_key and sfile.exists():
            st = json.loads(sfile.read_text())
            st.pop("writeback", None)
            sfile.write_text(json.dumps(st))
        if fresh:
            m = mk()
        before = len(journal.appended)
        m.observe({"user": Q, "assistant": None})
        m.context_for(Q)
        per_turn.append(len(journal.appended) - before)
    return journal, json.loads(sfile.read_text()), per_turn


def test_api_fresh_instance_40_turns_each_id_written_once(tmp_path):
    journal, st, per_turn = _api_run(tmp_path)
    ids = [_cluster_id(n) for n in journal.appended]
    assert ids, "known answer: the canary reaches age 30 / utility 2.0 within 40 turns and is written"
    assert all(n == 1 for n in Counter(ids).values()), Counter(ids)
    assert "wmtm-enrich-" + _ta.CANARY_ID in ids
    assert _ta.CANARY_ID in st["writeback"]["written"]                  # persisted across the per-turn restart
    assert set(st["writeback"]["written"]) <= set(st["store"]["items"])  # resident ids only
    assert sum(per_turn) == len(ids)


def test_negative_control_without_the_persisted_key_writes_repeat(tmp_path):
    # The pre-fix state file (no "writeback" key): the canary is written again on every later user turn.
    journal, _st, _ = _api_run(tmp_path, drop_key=True)
    c = Counter(_cluster_id(n) for n in journal.appended)
    assert c["wmtm-enrich-" + _ta.CANARY_ID] > 1


def test_api_persistent_instance_matches_fresh_instance(tmp_path):
    a = tmp_path / "a"; b = tmp_path / "b"; a.mkdir(); b.mkdir()
    ja, sa, pa = _api_run(a, fresh=False)
    jb, sb, pb = _api_run(b, fresh=True)
    assert [_cluster_id(n) for n in ja.appended] == [_cluster_id(n) for n in jb.appended] and pa == pb
    assert sa["writeback"] == sb["writeback"]


def test_active_writeback_flag_off_writes_nothing(tmp_path):
    journal, st, _ = _api_run(tmp_path, flags={"active_writeback": False})
    assert journal.appended == []
    assert "writeback" not in st


def test_active_writeback_defaults_on(tmp_path):
    assert rc.resolve(str(tmp_path), environ={})["active_writeback"] is True
    assert rc.resolve(str(tmp_path), environ={"WMTM_ACTIVE_WRITEBACK": "0"})["active_writeback"] is False
    o = _orch()
    _mature(o, "r1")
    assert _write(o, cfg={}) == ["r1"]                                   # key absent from cfg = on (today's behaviour)
    o2 = _orch()
    _mature(o2, "r1")
    assert _write(o2, cfg={"active_writeback": False}) == []


# ------------------------------------------------------------------------------------- orchestrator / manager

def _orch(cap=10):
    return WMTMOrchestrator(WMTMStore(capacity=cap), use_goalchainer=False)


def _mature(o, iid, age=30, utility=2.0, src="recalled"):
    it = o.store.admit(iid, "content of " + iid, source_type=src, initial_sti=50.0)
    it.age, it.utility = age, utility
    return it


def _write(o, cfg=None):
    """One write-back phase; -> the written item ids (from the MemoryCluster ids of the notes)."""
    notes = []

    def append(note):
        notes.append(note)
        return {"ok": True}
    o._do_writeback(append, CycleResult(cycle=o._cycle), {} if cfg is None else cfg)
    return [_cluster_id(n).split("wmtm-enrich-", 1)[-1].split("wmtm-derived-", 1)[-1] for n in notes]


def test_snapshot_restore_keeps_written_ids_and_no_rewrite():
    o = _orch()
    _mature(o, "r1")
    assert _write(o) == ["r1"]
    snap = json.loads(json.dumps(o.snapshot_state()))
    assert snap["writeback"] == {"written": ["r1"]}
    o2 = _orch()
    o2.restore_state(snap)
    assert o2.writeback.has_been_written("r1")
    assert _write(o2) == []


def test_snapshot_without_key_restores_and_key_absent_until_a_write():
    o = _orch()
    _mature(o, "r1", age=1)
    assert _write(o) == []
    snap = o.snapshot_state()
    assert "writeback" not in snap                                       # nothing written: snapshot unchanged
    o2 = _orch()
    o2.restore_state(snap)                                               # a pre-fix snapshot (no key) restores
    assert o2.writeback._written_back == set()


def test_written_set_pruned_on_eviction_and_new_lifetime_written_again():
    o = _orch()
    _mature(o, "r1"); _mature(o, "r2")
    assert sorted(_write(o)) == ["r1", "r2"]
    o.store.evict("r1")                                                 # evicted: r1's lifetime ends
    snap = json.loads(json.dumps(o.snapshot_state()))
    assert snap["writeback"] == {"written": ["r2"]}                      # pruned to resident ids
    o2 = _orch()
    o2.restore_state(snap)
    assert _write(o2) == []
    _mature(o2, "r1")                                                    # re-admitted and matured: a new lifetime
    assert _write(o2) == ["r1"]
    assert o2.snapshot_state()["writeback"] == {"written": ["r1", "r2"]}
    o2.store.evict("r1"); o2.store.evict("r2")
    assert o2.snapshot_state()["writeback"] == {"written": []}           # key kept once present; empty when none


def test_written_set_bounded_by_store_capacity():
    o = _orch(cap=5)
    for i in range(40):
        _mature(o, "r%02d" % i)                                          # capacity 5: older items are evicted
        _write(o)
        assert len(o.writeback._written_back) <= 5
        assert o.writeback._written_back <= set(o.store._items)
    assert len(o.snapshot_state()["writeback"]["written"]) <= 5


def test_manager_dict_roundtrip_prune_and_malformed_input():
    w = WritebackManager()
    w._written_back = {"b", "a"}
    assert w.to_dict() == {"written": ["a", "b"]}
    w2 = WritebackManager()
    w2.load_dict(w.to_dict())
    assert w2._written_back == {"a", "b"}
    for bad in (None, [], {"written": "a"}, {"x": 1}):
        w3 = WritebackManager()
        w3.load_dict(bad)
        assert w3._written_back == set()
    assert w2.prune(["a"]) == 1 and w2._written_back == {"a"}


def test_fast_path_one_rule_step_carries_the_pruned_set():
    from wmtm import context as _ctx
    o = _orch()
    _mature(o, "r1"); _mature(o, "r2")
    assert sorted(_write(o)) == ["r1", "r2"]
    snap = json.loads(json.dumps(o.snapshot_state()))

    def evict_r1(orch):
        ev = orch.store.evict("r1")
        return [ev] if ev is not None else []
    _ctx._one_rule_step(snap, snap["store"]["items"], snap["cycle"], evict_r1)
    assert snap["writeback"] == {"written": ["r2"]}
