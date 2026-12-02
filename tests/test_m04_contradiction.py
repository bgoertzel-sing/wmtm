"""M-04 (design s7.1d, s10 contradiction_penalty): one belief per conflict key, behind contradiction_resolution (off).

Idea from Khellar Crawford's Parser Clerk; built from scratch in wmtm.  Synthetic data only."""
import os

import pytest

from wmtm.candidate import InferenceCandidate
from wmtm.orchestrator import WMTMOrchestrator
from wmtm.store import WMTMStore
from wmtm import contradiction as C


@pytest.fixture(autouse=True)
def _flags(monkeypatch, tmp_path):
    for k in list(os.environ):
        if k.startswith("WMTM_"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)


def _on(monkeypatch):
    monkeypatch.setenv("WMTM_CONTRADICTION_RESOLUTION", "1")


def _cand(text, c, s=0.9, neg=False):
    return InferenceCandidate(content=text, confidence=c, derived_from=["src"], inference_type="pc_deduction",
                              initial_sti=5.0, provenance={"reasoner": "pettachainer", "stv": [s, c],
                                                           "polarity": "negative" if neg else "positive"})


def _derived(orch):
    return [i for i in orch.store.get_active_set() if i.source_type == "derived"]


def test_a_recalled_x_refuses_unlikely_x(monkeypatch):
    _on(monkeypatch)
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    orch.store.admit("r", "the bridge is open", initial_sti=5.0)
    out = orch._admit_derived([_cand("unlikely: the bridge is open", 0.5, s=0.1, neg=True)])
    assert out == [] and "r" in orch.store and not _derived(orch)
    recs = [r for r in orch.forget_log._records if r.reason == "contradiction"]
    assert len(recs) == 1 and orch.contradiction_n == {"refused": 1}


def test_b_higher_confidence_derived_stays_one_per_key(monkeypatch):
    _on(monkeypatch)
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    [pos] = orch._admit_derived([_cand("rex is a mammal", 0.9)])
    assert orch._admit_derived([_cand("unlikely: rex is a mammal", 0.4, s=0.1, neg=True)]) == []
    ds = _derived(orch)
    assert [d.id for d in ds] == [pos.id]
    assert ds[0].provenance["stv"][1] == pytest.approx(0.45)          # kept derived belief x contradiction_penalty 0.5
    assert orch.forget_log._records[-1].reason == "contradiction"


def test_b2_lower_confidence_resident_is_evicted(monkeypatch):
    _on(monkeypatch)
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    [neg] = orch._admit_derived([_cand("unlikely: rex is a mammal", 0.4, s=0.1, neg=True)])
    [pos] = orch._admit_derived([_cand("rex is a mammal", 0.9)])
    assert [d.id for d in _derived(orch)] == [pos.id] and neg.id not in orch.store
    assert orch.forget_log.is_id_forgotten(neg.id)
    assert orch.forget_log._records[-1].reason == "contradiction" and orch.contradiction_n == {"evicted": 1}
    assert pos.provenance["stv"][1] == pytest.approx(0.45)


def test_same_polarity_and_other_keys_untouched(monkeypatch):
    _on(monkeypatch)
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    orch.store.admit("r", "the bridge is open", initial_sti=5.0)
    out = orch._admit_derived([_cand("unlikely: the bridge is closed", 0.9, s=0.1, neg=True),
                               _cand("the gate is open", 0.9)])
    assert len(out) == 2 and not orch.contradiction_n


def test_goal_key_strips_not():
    assert C.keys("x", {"goal": "(Not (Inheritance rex mammal))"}) & C.keys("y", {"goal": "(Inheritance rex mammal)"})
    assert C.polarity("x", {"goal": "(Not (Inheritance rex mammal))"}) == "negative"


def test_flag_off_keeps_both(monkeypatch):
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    orch.store.admit("r", "the bridge is open", initial_sti=5.0)
    out = orch._admit_derived([_cand("unlikely: the bridge is open", 0.5, s=0.1, neg=True)])
    assert len(out) == 1 and "r" in orch.store
    assert not any(r.reason for r in orch.forget_log._records) and not orch.contradiction_n


def test_reason_survives_snapshot(monkeypatch):
    from wmtm.forgetting_log import ForgettingLog
    _on(monkeypatch)
    orch = WMTMOrchestrator(WMTMStore(capacity=50))
    orch.store.admit("r", "the bridge is open", initial_sti=5.0)
    orch._admit_derived([_cand("unlikely: the bridge is open", 0.5, s=0.1, neg=True)])
    d = orch.forget_log.to_dict()
    assert ForgettingLog.from_dict(d)._records[-1].reason == "contradiction"
    assert all("reason" not in r for r in ForgettingLog().to_dict()["records"])
