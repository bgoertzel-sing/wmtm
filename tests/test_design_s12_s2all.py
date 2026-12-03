"""t-2026-12-02-wmtm-s2-exit-check: the design s12 gapcheck tests re-run with every S2 flag on (configs/s2_all.json).

The s2_all values become the SPEC defaults for these tests only (monkeypatched per test), so they hold even though the
gapcheck fixture clears WMTM_* env.  tests/test_design_s12_gapcheck.py itself is unchanged (default flags).
Tests that fail under s2_all are marked xfail(strict=True) here with the cause found in the exit check (bisected by
flag); none is weakened.
"""
import json
from pathlib import Path

import pytest

import test_design_s12_gapcheck as g
from test_design_s12_gapcheck import _isolated_flags  # noqa: F401  (autouse: default flags, no caller env)

CFG = json.loads((Path(__file__).resolve().parent.parent / "configs" / "s2_all.json").read_text())


@pytest.fixture(autouse=True)
def _s2all(monkeypatch, _isolated_flags):
    from wmtm import runtime_config as rc
    for k, v in CFG.items():
        if k.startswith("_"):
            continue
        e, t, _d, b = rc.SPEC[k]
        monkeypatch.setitem(rc.SPEC, k, (e, t, v, b))


XF = {
    "test_s12_2_durable_derived_belief_promoted_with_reasoner_writeback":
        "S2X-2 eviction_writeback replaces the active-set writeback by design (orchestrator._do_writeback); this test "
        "checks the active-set path and never evicts the item",
    "test_s12_2_recalled_item_enrichment_written_back":
        "S2X-2 eviction_writeback replaces the active-set writeback by design; the recalled item is never evicted",
    "test_s4_6_enrichment_carries_new_evidence_links": "GAP-7 (unchanged by S2 flags)",
    "test_s6_3_forgotten_derived_belief_noted_in_ltm": "GAP-8 (unchanged by S2 flags)",
}

# S2X-1 fixed (item.survived): under s2_all eviction_writeback is on, so the gapcheck's GAP-4 strict xfail on the
# default_flags param (which describes eviction_writeback OFF) does not apply here; both params must pass.
_PROMO = "test_s12_2_durable_derived_belief_promoted_to_ltm_default_flags"
_promo_fn = getattr(g, _PROMO)


@pytest.mark.parametrize("switch", [pytest.param(False, id="default_flags"), pytest.param(True, id="eviction_writeback_on")])
def test_s12_2_durable_derived_belief_promoted_to_ltm_default_flags(monkeypatch, switch):
    """Same body as the gapcheck test (called unchanged); only the GAP-4 param xfail is dropped under s2_all."""
    _promo_fn(monkeypatch, switch)


for _name in [n for n in dir(g) if n.startswith("test_") and n != _PROMO]:
    _fn = getattr(g, _name)
    if _name in XF:
        _fn = pytest.mark.xfail(strict=True, reason=XF[_name])(_fn.__wrapped__ if hasattr(_fn, "__wrapped__") else _fn)
    globals()[_name] = _fn


# S2X-2: under s2_all eviction_writeback replaces the active-set writeback (s7.2: decided at eviction), so the two
# active-set writeback tests above stay xfail; these are the same checks with the item actually evicted.
def test_s12_2_s2x2_promoted_derived_belief_carries_derived_from_at_eviction():
    orch, d, written = g._promotion_run()
    g._evict_by_capacity(orch, d.id)
    for _ in range(3):
        orch.cycle(append_fn=lambda s: written.append(s))
    mine = [w for w in written if f"wmtm-derived-{d.id}" in w]
    assert len(mine) == 1
    assert "(ClusterType wmtm-derived-%s DerivedBelief)" % d.id in mine[0]
    assert "(DerivedFrom wmtm-derived-%s s0)" % d.id in mine[0] and "(DerivedFrom wmtm-derived-%s s1)" % d.id in mine[0]


def test_s12_2_s2x2_recalled_item_enrichment_written_back_at_eviction():
    orch = g._orch(capacity=50)
    written = []
    for _ in range(35):
        orch.utility.record_use("s0", orch._cycle)
        orch.cycle(recall_fn=lambda: [("s0", "cats are mammals", 2.0)], append_fn=lambda s: written.append(s))
    assert not [w for w in written if "wmtm-enrich-s0" in w]          # nothing written while active (s7.2)
    g._evict_by_capacity(orch, "s0")
    for _ in range(3):
        orch.cycle(append_fn=lambda s: written.append(s))
    mine = [w for w in written if "wmtm-enrich-s0" in w]
    assert len(mine) == 1 and "EnrichmentNote" in mine[0]
