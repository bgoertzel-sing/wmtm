"""t-2026-12-09-wmtm-derived-grace: derived_grace_cycles / derived_start_utility (both off by default)."""
import os

import pytest

from wmtm.eviction import eviction_cfg, lowest
from wmtm.store import WMTMStore
from wmtm.utility import UtilityRecord, UtilityTracker


@pytest.fixture(autouse=True)
def _isolated_flags(monkeypatch, tmp_path):
    for k in list(os.environ):
        if k.startswith("WMTM_") and k not in ("WMTM_PC_PETTA", "WMTM_PC_VENDOR", "WMTM_SWIPL_BIN"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)


ON = {"composite_eviction": True}


def _store():
    st = WMTMStore(capacity=10)
    st.admit("r", "r", source_type="recalled", initial_sti=1.0)
    st.admit("d", "d", source_type="derived", initial_sti=1.0)
    for sid in ("r", "d"):
        it = st.get(sid)
        it.utility = 0.0
        it.survival = 3
    st.get("d").attention.sti = 0.5      # derived is the weaker item
    return st


def test_defaults_off_identity():
    cfg = eviction_cfg(ON)
    assert cfg["derived_grace"] == 0 and cfg["derived_start_utility"] == 0.0
    st = _store()
    assert lowest(list(st._items.values()) if hasattr(st, "_items") else [st.get("r"), st.get("d")], cfg).id == "d"


def test_derived_grace_protects_young_derived():
    st = _store()
    items = [st.get("r"), st.get("d")]
    assert lowest(items, eviction_cfg(ON)).id == "d"                     # survived 3 >= grace 2
    assert lowest(items, eviction_cfg({**ON, "derived_grace_cycles": 5})).id == "r"   # derived still in grace
    st.get("d").survival = 5
    assert lowest(items, eviction_cfg({**ON, "derived_grace_cycles": 5})).id == "d"   # grace over


def test_derived_grace_never_shortens_global_grace():
    st = _store()
    for it in (st.get("r"), st.get("d")):
        it.survival = 1
    cfg = eviction_cfg({**ON, "eviction_grace_cycles": 2, "derived_grace_cycles": 1})
    assert lowest([st.get("r"), st.get("d")], cfg).id == "d"   # both in grace; tie-break by score


def test_start_credit_in_both_score_paths_and_roundtrip():
    r = UtilityRecord(item_id="x")
    assert r.utility_score == 0.0
    r.start_credit = 2.5
    assert r.utility_score == pytest.approx(2.5)
    r.miss_count = 5
    assert r.utility_score == pytest.approx(1.0)                 # misses erode it
    ucfg = {"display_weight": 0.0, "age_penalty": 0.0, "half_life": 20.0}
    assert r.score(0, ucfg) == pytest.approx(1.0)                # composite path: start_credit 2.5 - 5*0.3
    assert r.score(0, None) == pytest.approx(1.0)                # flag-off path = utility_score
    tr = UtilityTracker()
    tr.ensure("x").start_credit = 2.5
    back = UtilityTracker.from_dict(tr.to_dict())
    assert back.ensure("x").start_credit == 2.5
    assert "start_credit" not in str(UtilityTracker().to_dict())  # flag-off snapshot shape unchanged


# --- review 1 #2: flags-off replay identity vs main 8779cd3 -------------------
# Golden hash of the active-set sequence below, computed by the same replay on
# main 8779cd3 (worktree dg/main) before the flags existed: 60975cc9f3d2f1d4.
def _ident_replay(extra):
    import hashlib, json
    from wmtm.orchestrator import WMTMOrchestrator
    from wmtm.store import WMTMStore
    from wmtm.eviction import eviction_cfg as _ecfg
    orch = WMTMOrchestrator(WMTMStore(capacity=4), use_goalchainer=False)
    st = orch.store
    st.eviction_cfg = _ecfg({"composite_eviction": True, **extra})
    seq = []
    for k in range(12):
        src = "derived" if k % 3 == 2 else "recalled"
        kw = {"derived_from": ["i%d" % (k - 1)]} if src == "derived" else {}
        st.admit("i%d" % k, "item %d" % k, source_type=src, initial_sti=1.0 + (k * 7) % 5, **kw)
        st.tick()
        orch._log_capacity_evictions()
        seq.append(sorted(i.id for i in st.get_active_set()))
    logged = [r.item_id for r in orch.forget_log.get_records()]
    return hashlib.sha256(json.dumps(seq, sort_keys=True).encode()).hexdigest()[:16], seq, logged


def test_flags_off_replay_identical_to_main_8779cd3():
    h_abs, seq_abs, log_abs = _ident_replay({})
    h_zero, seq_zero, log_zero = _ident_replay({"derived_grace_cycles": 0, "derived_start_utility": 0.0})
    assert h_abs == "60975cc9f3d2f1d4"                 # golden from main 8779cd3
    assert (seq_abs, log_abs) == (seq_zero, log_zero)  # explicit zeros == absent
    assert log_abs == ['i0', 'i3', 'i1', 'i5', 'i2', 'i6', 'i8', 'i4']


# review 2 #2: derived_grace_cycles exempts a derived item from EVERY eviction path for N turns
def _grace_store(n):
    from wmtm.store import WMTMStore
    from wmtm.eviction import eviction_cfg
    s = WMTMStore(capacity=10)
    s.eviction_cfg = eviction_cfg({"composite_eviction": True, "derived_grace_cycles": n})
    return s


def test_derived_grace_exempts_sti_floor():
    s = _grace_store(3)
    it = s.admit("d1", "a derived belief long enough to pass", source_type="derived", initial_sti=0.001)
    for _ in range(3):
        assert all(ev.id != "d1" for ev in s.tick())
    assert "d1" not in [ev.id for ev in s.tick()] or it.survived >= 3


def test_derived_grace_exempts_forgetting_policy():
    from wmtm.forgetting import ForgettingPolicy
    s = _grace_store(5)
    s.admit("d1", "a derived belief long enough to pass", source_type="derived", initial_sti=0.0)
    assert all(ev is None or ev.id != "d1" for ev in ForgettingPolicy().evaluate(s))


def test_derived_grace_off_keeps_floor_eviction():
    s = _grace_store(0)
    s.admit("d1", "a derived belief long enough to pass", source_type="derived", initial_sti=0.001)
    assert "d1" in [ev.id for ev in s.tick()]


def test_derived_grace_does_not_cover_recalled():
    s = _grace_store(5)
    s.admit("r1", "a recalled note long enough to pass", source_type="recalled", initial_sti=0.001)
    assert "r1" in [ev.id for ev in s.tick()]


def test_derived_grace_ends_after_n_turns():
    s = _grace_store(2)
    s.admit("d1", "a derived belief long enough to pass", source_type="derived", initial_sti=0.001)
    gone = []
    for _ in range(6):
        gone += [ev.id for ev in s.tick()]
    assert "d1" in gone
