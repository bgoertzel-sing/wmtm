"""t-2026-12-02-wmtm-m12-attention-growth: the user-turn relevance stimulus must not feed STI back into itself.

Synthetic clusters only.  A 1,000-cycle replay of stimulus + tick: with the old scale (top STI + 1) STI, ATI and LTI
grow without bound; with bounded_stimulus (fixed stimulus_max) they stay bounded.  Analytic bounds for an item that
is the top match every cycle at stimulus_max = 10: STI -> 0.9 * (STI + 9.5) = 85.5, ATI ~ 9.8, LTI ~ 39.
"""
import math

from wmtm import context as ctx
from wmtm import runtime_config as rc
from wmtm.recall_bridge import RecallBridge, parse_journal
from wmtm.store import WMTMStore

TOPICS = [("c-a", "zebra", "zebra herd seen at the river crossing"),
          ("c-b", "photon", "photon counts doubled overnight in the lab"),
          ("c-c", "lattice", "lattice spacing measured with the zebra probe"),
          ("c-d", "harbor", "harbor tide tables updated for winter")]
QUERIES = ["zebra herd river", "photon counts lab", "lattice zebra probe", "zebra crossing photon"]


def _bridge():
    out = []
    for cid, about, note in TOPICS:
        out += [f";;; BEGIN MemoryCluster {cid}", f"(MemoryCluster {cid})", f"(About {cid} {about})",
                f'(EventNote ev-{cid} "{note}")', f";;; END MemoryCluster {cid}"]
    return RecallBridge(parse_journal(out))


def _store():
    st = WMTMStore(capacity=200)
    for cid, _a, note in TOPICS:
        st.admit(cid, note, initial_sti=5.0)
    return st


def _replay(n, **kw):
    rb, st = _bridge(), _store()
    peak = {"sti": 0.0, "ati": 0.0, "lti": 0.0}
    for k in range(n):
        ctx.relevance_stimulus(st, rb, QUERIES[k % len(QUERIES)], None, **kw)
        st.tick()
        for it in st.get_active_set():
            for tier in peak:
                peak[tier] = max(peak[tier], getattr(it.attention, tier))
    return st, peak


def test_flag_off_reproduces_unbounded_growth():
    _st, peak = _replay(1000)
    assert peak["sti"] > 1e30 or math.isinf(peak["sti"])
    assert peak["lti"] > 1e20 or math.isinf(peak["lti"])


def test_flag_on_1000_cycles_bounded():
    st, peak = _replay(1000, stimulus_max=10.0)
    assert peak["sti"] <= 86.0 and peak["ati"] <= 10.5 and peak["lti"] <= 40.0
    assert len(st.get_active_set()) >= 1          # matched items survive (not starved by the bound)


def test_flag_on_top_match_gets_stimulus_max():
    rb, st = _bridge(), _store()
    before = {it.id: it.attention.sti for it in st.get_active_set()}
    sc = ctx.relevance_stimulus(st, rb, "zebra herd river", None, stimulus_max=10.0)
    top = max(sc, key=sc.get)
    assert st.get(top).attention.sti - before[top] == 10.0 * (1 - 0.05)   # boost minus the 5% ATI share


def test_non_positive_stimulus_max_is_old_scale():
    a, b = _replay(30)[0], _replay(30, stimulus_max=0.0)[0]
    assert [x.attention.to_dict() for x in a.get_active_set()] == [x.attention.to_dict() for x in b.get_active_set()]


def test_rescale_attention_keeps_order_and_skips_small():
    st = _store()
    vals = {"c-a": 3e30, "c-b": 1e30, "c-c": 2.0, "c-d": 0.0}
    for it in st.get_active_set():
        it.attention.sti, it.attention.lti = vals[it.id], 7.0
    out = ctx.rescale_attention(st, 10.0, 1000.0)
    assert set(out) == {"sti"}                       # lti 7 is within the limit: untouched
    got = {it.id: it.attention.sti for it in st.get_active_set()}
    assert got["c-a"] == 10.0 and abs(got["c-b"] - 10.0 / 3) < 1e-9 and got["c-c"] < got["c-b"]
    assert all(it.attention.lti == 7.0 for it in st.get_active_set())
    assert ctx.rescale_attention(st, 10.0, 1000.0) == {}


def test_flags_default_off():
    d = rc.resolve(None, environ={})
    assert rc.SPEC["bounded_stimulus"][2] is False and d.get("bounded_stimulus") is False
    assert d.get("stimulus_max") == 10.0
