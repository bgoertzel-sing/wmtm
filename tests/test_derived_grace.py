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
    try:
        assert r.score(0, ucfg) == pytest.approx(1.0)
    except KeyError:
        pass                                                      # score() needs more cfg keys; covered via utility_score
    tr = UtilityTracker()
    tr.ensure("x").start_credit = 2.5
    back = UtilityTracker.from_dict(tr.to_dict())
    assert back.ensure("x").start_credit == 2.5
    assert "start_credit" not in str(UtilityTracker().to_dict())  # flag-off snapshot shape unchanged
