"""S2X-4: recall skips clusters that stale cleanup Tier 0 would evict as operational noise in the same turn.

Before the fix such a cluster was admitted by recall and evicted at age 0 by cleanup, on every turn (one wasted recall
slot and one forgetting-log record per turn).  Synthetic data only.
"""
import pytest

from wmtm import context as ctx
from test_track_p import _old, _mem, _turn, _state, OTTER, HERON, OTTER_ID, Q

NOISY, NOISY_ID = _old(300, "ChannelContractError and processing/ is empty while checking the Varnwick supplier brass hinge otter-lamp project")
JOURNAL = OTTER + HERON + NOISY


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("WMTM_RECALL_SKIP_NOISE", "WMTM_CLEANUP_PROTECT_RECENT", "WMTM_CONTEXT_RANK", "WMTM_REQUEST_ITEM",
              "WMTM_REASONER"):
        monkeypatch.delenv(k, raising=False)


def _age0(st, cid):
    recs = (st.get("forgetting_log") or {}).get("records") or []
    return [r for r in recs if r.get("item_id") == cid and int(r.get("age_at_eviction", -1)) == 0]


def test_noise_fixture_is_noise():
    assert ctx.is_operational_noise(NOISY.split("EventNote")[1])


def test_default_is_off():
    from wmtm.runtime_config import SPEC
    assert SPEC["recall_skip_noise"][2] is False        # review 1: defaults stay byte-identical; on in s2_all only


def test_flag_on_noise_never_admitted(tmp_path):
    m = _mem(tmp_path, {"recall_skip_noise": True}, journal=JOURNAL)
    for _ in range(3):
        _turn(m)
    st = _state(tmp_path)
    assert NOISY_ID not in st["store"]["items"]
    assert _age0(st, NOISY_ID) == []
    assert OTTER_ID in st["store"]["items"]                      # real recall unaffected


@pytest.mark.parametrize("flags", [None, {"recall_skip_noise": False}], ids=["defaults", "flag_off"])
def test_flag_off_is_pre_s2x4_admit_evict_loop(tmp_path, flags):
    m = _mem(tmp_path, flags, journal=JOURNAL)
    for _ in range(3):
        _turn(m)
    st = _state(tmp_path)
    assert NOISY_ID not in st["store"]["items"]                  # cleanup still removes it ...
    assert len(_age0(st, NOISY_ID)) >= 1                         # ... but only after recall admitted it
