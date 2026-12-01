"""M-03 (ii) + M-11 (t-2026-11-30-wmtm-m03-promotion): write back / promote at eviction behind eviction_writeback.

Design s7.2: recalled items are written back "On eviction" if used significantly; derived items with high utility
and long survival are PROMOTED "On eviction".  s10: promotion at 20 cycles / utility 5.0, writeback at 10 / 3.0.
Switch off (the default) = the pre-M-03 behaviour (active-set scan, reasoner_writeback filter, no snapshot key).
Synthetic data only.
"""
import json
import os

import pytest

from wmtm.candidate import InferenceCandidate
from wmtm.orchestrator import WMTMOrchestrator
from wmtm.store import WMTMStore
from wmtm.writeback import EVICTION_DEFAULTS, WritebackManager, eviction_writeback_cfg

PC = {"reasoner": "pettachainer"}


@pytest.fixture(autouse=True)
def _isolated_flags(monkeypatch, tmp_path):
    for k in list(os.environ):
        if k.startswith("WMTM_") and k not in ("WMTM_PC_PETTA", "WMTM_PC_VENDOR", "WMTM_SWIPL_BIN"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def switch_on(monkeypatch):
    monkeypatch.setenv("WMTM_EVICTION_WRITEBACK", "1")


def _cand(text, srcs, sti=2.0):
    return InferenceCandidate(content=text, confidence=0.9, derived_from=list(srcs), inference_type="pc_deduction",
                              initial_sti=sti, provenance=dict(PC))


def _setup(capacity=6):
    """Two recalled premises, one PeTTaChainer conclusion used every cycle (A), one never used (B)."""
    orch = WMTMOrchestrator(WMTMStore(capacity=capacity))
    orch.store.admit("s0", "cats are mammals", initial_sti=5.0)
    orch.store.admit("s1", "mammals are animals", initial_sti=5.0)
    a, b = orch._admit_derived([_cand("cats are animals", ["s0", "s1"]), _cand("cats are things", ["s0"], sti=50.0)])
    assert (a.provenance or {}).get("reasoner") == "pettachainer" and a.source_type == "derived"
    return orch, a, b


def _run(orch, cycles, used, written, sparse=()):
    """cycles full cycles; ids in used get a use every cycle, ids in sparse every 6th cycle."""
    for k in range(cycles):
        for iid in list(used) + (list(sparse) if k % 6 == 0 else []):
            orch.utility.record_use(iid, orch._cycle)
        orch.cycle(append_fn=lambda s: written.append(s))


def _overflow(orch, *ids):
    """Capacity overflow (direct admits, as the user path's recall does) until every id in ids has left WMTM."""
    n = 0
    while any(i in orch.store for i in ids):
        orch.store.admit(f"filler-{n}", f"filler note {n}", initial_sti=1000.0)
        n += 1


def _restored(orch):
    """A fresh orchestrator from orch's snapshot, through JSON (Iter runs each turn in a new process)."""
    snap = json.loads(json.dumps(orch.snapshot_state()))
    o2 = WMTMOrchestrator(WMTMStore(capacity=orch.store.capacity))
    o2.restore_state(snap)
    return o2


def _mine(written, item_id):
    return [w for w in written if f"wmtm-derived-{item_id}" in w]


# ------------------------------------------------------------------------------------------------ config

def test_switch_defaults_off_and_s10_thresholds():
    from wmtm import runtime_config as rc
    cfg = rc.resolve(None)
    assert cfg["eviction_writeback"] is False and eviction_writeback_cfg(cfg) is None
    assert (cfg["writeback_min_age"], cfg["writeback_min_utility"]) == (10, 3.0)          # s10 writeback
    assert (cfg["promotion_min_age"], cfg["promotion_min_utility"]) == (20, 5.0)          # s10 promotion
    assert eviction_writeback_cfg(dict(cfg, eviction_writeback=True)) == EVICTION_DEFAULTS


def test_invalid_thresholds_fall_back_to_s10():
    got = eviction_writeback_cfg({"eviction_writeback": True, "writeback_min_age": -3, "promotion_min_utility": "x",
                                  "promotion_min_age": 7})
    assert got == dict(EVICTION_DEFAULTS, promotion_min_age=7)


# ------------------------------------------------------------------------------------------------ switch off

def test_switch_off_snapshot_has_no_writeback_key_and_pc_items_not_promoted():
    orch, a, b = _setup()
    written = []
    _run(orch, 22, [a.id, "s0", "s1"], written)
    _overflow(orch, a.id, b.id)
    _run(orch, 2, [], written)
    assert "writeback" not in orch.snapshot_state()
    assert _mine(written, a.id) == [] and orch.writeback.pending == []


def test_switch_off_keeps_active_set_scan():
    """Off: the pre-M-03 scan still writes a resident recalled item after 30 cycles (no eviction needed)."""
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    written = []
    for _ in range(32):
        orch.utility.record_use("s0", orch._cycle)
        orch.cycle(recall_fn=lambda: [("s0", "cats are mammals", 2.0)], append_fn=lambda s: written.append(s))
    assert len([w for w in written if "wmtm-enrich-s0" in w]) == 1 and "s0" in orch.store


# ------------------------------------------------------------------------------------------------ switch on

def test_switch_on_no_write_while_resident(switch_on):
    """s7.2: decided at eviction; a resident item over threshold is not written by a scan."""
    orch, a, b = _setup(capacity=50)
    written = []
    _run(orch, 25, [a.id, "s0", "s1"], written)
    assert a.id in orch.store and a.age >= 20 and a.utility >= 5.0
    assert written == []


def test_s7_2_replay_capacity_overflow_promotes_pc_item_exactly_once(switch_on):
    """s7.2 replay: capacity overflow evicts an above-threshold PeTTaChainer item, which is promoted (DerivedBelief)
    exactly once, also across snapshot/restore; the below-threshold PeTTaChainer item is not written."""
    orch, a, b = _setup()
    written = []
    _run(orch, 22, [a.id, "s0", "s1"], written, sparse=[b.id])
    assert written == []
    ra, rb = orch.store.get(a.id), orch.store.get(b.id)
    assert ra.age >= 20 and ra.utility >= 5.0                    # above s10 promotion
    assert rb.age >= 20 and 0.5 < rb.utility < 5.0               # survived as long, rarely used: below
    _overflow(orch, a.id, b.id)
    _run(orch, 1, [], written)
    mine = _mine(written, a.id)
    assert len(mine) == 1
    assert "(ClusterType wmtm-derived-%s DerivedBelief)" % a.id in mine[0]
    assert "(DerivedFrom wmtm-derived-%s s0)" % a.id in mine[0]
    assert _mine(written, b.id) == []
    assert orch.forget_log.is_id_forgotten(a.id) and orch.forget_log.is_id_forgotten(b.id)

    # across restarts: the written id persists; a re-entry and second eviction of the same id writes nothing
    o2 = _restored(orch)
    assert o2.writeback.has_been_written(a.id)
    again = o2.store.admit(a.id, "cats are animals", source_type="derived", derived_from=["s0", "s1"],
                           initial_sti=1.0, provenance=dict(PC))
    again.age, again.utility = 30, 9.0
    _overflow(o2, a.id)
    _run(o2, 3, [], written)
    o3 = _restored(o2)
    _run(o3, 3, [], written)
    assert len(_mine(written, a.id)) == 1


def test_decided_at_eviction_without_append_written_once_after_restart(switch_on):
    """The automated path has no append_fn: the decision is queued in the snapshot and written once by the next
    full cycle, in a later process; a third process writes nothing again."""
    orch, a, b = _setup(capacity=50)
    written = []
    _run(orch, 22, [a.id, "s0", "s1"], written)
    orch.store.get(a.id).attention.sti = 0.001                   # under the STI floor: evicted by forget_phase
    ev = orch.forget_phase()
    assert a.id in [e.id for e in ev] and [p["id"] for p in orch.writeback.pending] == [a.id]
    assert orch.writeback.pending[0]["reasoner"] == "pettachainer" and orch.writeback.pending[0]["age"] >= 20
    o2 = _restored(orch)
    assert [p["id"] for p in o2.writeback.pending] == [a.id]
    _run(o2, 1, [], written)
    assert len(_mine(written, a.id)) == 1 and o2.writeback.pending == []
    o3 = _restored(o2)
    _run(o3, 2, [], written)
    assert len(_mine(written, a.id)) == 1


def test_failed_append_stays_queued(switch_on):
    orch, a, b = _setup(capacity=50)
    _run(orch, 22, [a.id, "s0", "s1"], [])
    _overflow(orch, a.id)
    orch.forget_phase()                                          # drains the overflow, queues a
    assert [p["id"] for p in orch.writeback.pending] == [a.id]
    assert orch.writeback.flush_pending(lambda s: {"ok": False, "error": "disk"}) == []
    assert [p["id"] for p in orch.writeback.pending] == [a.id]
    out = []
    assert orch.writeback.flush_pending(lambda s: out.append(s)) == [a.id] and len(out) == 1


def test_recalled_writeback_thresholds_at_eviction(switch_on):
    """Recalled items: s10 writeback (age >= 10, utility >= 3.0) at eviction; a young or unused one is not written."""
    orch = WMTMOrchestrator(WMTMStore(capacity=6))
    for iid in ("r-used", "r-unused"):
        orch.store.admit(iid, f"note {iid}", initial_sti=50.0)
    written = []
    _run(orch, 12, ["r-used"], written)
    orch.store.admit("r-young", "note young", initial_sti=50.0)
    for _ in range(3):
        orch.utility.record_use("r-young", orch._cycle)
    _run(orch, 1, ["r-young", "r-used"], written)
    assert orch.store.get("r-young").utility >= 3.0 and orch.store.get("r-young").age < 10
    assert orch.store.get("r-unused").utility < 3.0
    _overflow(orch, "r-used", "r-unused", "r-young")
    _run(orch, 1, [], written)
    enr = [w for w in written if "EnrichmentNote" in w]
    assert len(enr) == 1 and "wmtm-enrich-r-used" in enr[0]


def test_thresholds_follow_config(monkeypatch, switch_on):
    monkeypatch.setenv("WMTM_PROMOTION_MIN_AGE", "100")
    orch, a, b = _setup()
    written = []
    _run(orch, 22, [a.id, "s0", "s1"], written)
    _overflow(orch, a.id)
    _run(orch, 1, [], written)
    assert _mine(written, a.id) == []


def test_reasoner_writeback_not_read_when_switch_on(monkeypatch, switch_on):
    """In place of the blanket filter: with reasoner_writeback also on, a resident item is not written by the scan
    and a below-threshold PeTTaChainer item is not written at eviction."""
    monkeypatch.setenv("WMTM_REASONER_WRITEBACK", "1")
    orch, a, b = _setup(capacity=50)
    written = []
    _run(orch, 25, [a.id, "s0", "s1"], written)
    assert b.id not in orch.store and orch.forget_log.is_id_forgotten(b.id)   # never used: evicted at derived_max_age
    assert written == []                                          # neither resident a nor evicted b was written


def test_fast_path_automated_queues_in_state_file(tmp_path):
    """Automated fast path (forget_one_rule): an above-threshold PeTTaChainer item under the STI floor is evicted
    and the decision is persisted in the state file under "writeback" (flags file switch on); off = no key."""
    from wmtm import context as ctx
    for on in (True, False):
        d = tmp_path / ("on" if on else "off")
        d.mkdir()
        orch, a, b = _setup(capacity=50)
        _run(orch, 22, [a.id, "s0", "s1"], [])
        orch.store.get(a.id).attention.sti = 0.001
        (d / "_wmtm_state.json").write_text(json.dumps(orch.snapshot_state()))
        (d / "_wmtm_flags.json").write_text(json.dumps({"eviction_writeback": on, "reasoner": "off"}))
        ctx.fast_path_automated(str(d / "_wmtm_state.json"), run_hooks=False, admit=False)
        snap = json.loads((d / "_wmtm_state.json").read_text())
        assert a.id not in snap["store"]["items"]
        if on:
            assert [p["id"] for p in snap["writeback"]["pending"]] == [a.id]
        else:
            assert "writeback" not in snap


def test_manager_roundtrip():
    m = WritebackManager()
    m._written_back = {"x", "y"}
    m.pending = [{"id": "z", "metta": "(M z)", "reason": "enrichment"}, {"bad": 1}]
    m2 = WritebackManager()
    m2.load_dict(json.loads(json.dumps(m.to_dict())))
    assert m2._written_back == {"x", "y"} and [p["id"] for p in m2.pending] == ["z"]


def test_written_ids_kept_by_unsynced_orchestrators_switch_on(tmp_path):
    """Rebase onto writeback-once (t-2026-12-01-wmtm-rebase-m03-scrub): writeback-once prunes the shared written set to
    resident ids when the switch is off.  With it on, an orchestrator that never reads the config before its snapshot
    (the fast path's stale-cleanup step when nothing is stale) must not prune the ids M-03 wrote at eviction, or a
    re-admitted copy is written again."""
    from wmtm import context as ctx
    d = tmp_path / "st"
    d.mkdir()
    (d / "_wmtm_flags.json").write_text(json.dumps({"eviction_writeback": True, "reasoner": "off"}))
    orch, a, b = _setup(capacity=50)
    orch.runtime_state_dir = str(d)
    written = []
    _run(orch, 22, [a.id, "s0", "s1"], written)
    _overflow(orch, a.id)
    _run(orch, 1, [], written)
    assert len(_mine(written, a.id)) == 1 and a.id in orch.writeback._written_back
    snap = json.loads(json.dumps(orch.snapshot_state()))
    assert a.id in snap["writeback"]["written"]
    o2 = WMTMOrchestrator(WMTMStore(capacity=50))               # restored, no config read
    o2.restore_state(snap)
    assert a.id in o2.snapshot_state()["writeback"]["written"]
    (d / "_wmtm_state.json").write_text(json.dumps(snap))
    ctx.fast_path_automated(str(d / "_wmtm_state.json"), run_hooks=False, admit=False)
    after = json.loads((d / "_wmtm_state.json").read_text())
    assert a.id in after["writeback"]["written"]
    assert snap["writeback"]["pending"] == [] and after["writeback"]["pending"] == []   # M-03's format while on
