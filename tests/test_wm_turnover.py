import math
"""t-2026-12-21-omega-collapse-wmtm-turnover (F4): wm_turnover (default off).

Off = eb34fb6 behaviour: a displayed item is recorded as used (so _reinforce boosts it +2 every cycle) and
re-admitting a resident boosts it again, so residents' STI grows past what any new turn is admitted at (<= 10) and
new turns are evicted first.  On: display is not use, and re-admit only lifts STI to the admit value.
"""
import json
import os

import pytest

from wmtm import runtime_config as rc
from wmtm.api import WMTM, WMTMConfig
from wmtm.store import WMTMStore

import test_api as _ta


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for k in list(os.environ):
        if k.startswith("WMTM_") and k not in ("WMTM_PARSE_BUDGET_DIR",):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)


def test_flag_off_by_default_and_env_switch(tmp_path):
    assert rc.resolve(str(tmp_path)).get("wm_turnover") is False
    assert rc.resolve(str(tmp_path), environ={"WMTM_WM_TURNOVER": "1"}).get("wm_turnover") is True


def test_store_readmit_default_boosts():
    s = WMTMStore(capacity=10)
    it = s.admit("a", "x", initial_sti=5.0)
    for _ in range(5):
        s.admit("a", "x", initial_sti=5.0)
    assert it.attention.sti > 20.0 and it.attention.ati > 0.0


def test_store_bounded_readmit_lifts_to_admit_value_only():
    s = WMTMStore(capacity=10)
    it = s.admit("a", "x", initial_sti=5.0)
    ati0 = it.attention.ati
    for _ in range(5):
        s.admit("a", "x", initial_sti=5.0, bounded_readmit=True)
    assert it.attention.sti == 5.0 and it.attention.ati == ati0
    it.attention.sti = 2.0
    s.admit("a", "x", initial_sti=7.0, bounded_readmit=True)
    assert it.attention.sti == 7.0
    it.attention.sti = 9.0
    s.admit("a", "x", initial_sti=7.0, bounded_readmit=True)
    assert it.attention.sti == 9.0


def _turns(tmp_path, flags, n=8):
    if flags:
        (tmp_path / "_wmtm_flags.json").write_text(json.dumps(flags))
    q = "what is the canary codeword in the kestrel archive?"
    m = WMTM(WMTMConfig(state_dir=tmp_path, journal=_ta.ListJournal(_ta.CANARY + _ta.DECOY), reasoner="off",
                        use_pln=False))
    reply = None
    for _ in range(n):
        m.observe({"user": q, "assistant": reply})
        ctx = m.context_for(q)
        assert ctx and "zebra-quartz-41" in ctx
        reply = "I cannot say anything about that right now, sorry for the inconvenience."   # no echo
    st = json.loads((tmp_path / "_wmtm_state.json").read_text())
    return st["utility"]["records"][_ta.CANARY_ID], st["store"]["items"][_ta.CANARY_ID]


def test_api_flag_on_display_not_counted_as_use_sti_not_above_off(tmp_path):
    a = tmp_path / "off"; b = tmp_path / "on"; a.mkdir(); b.mkdir()
    # omega runs use bounded_stimulus on (stimulus_max 10); without it relevance_stimulus feeds top STI back (M-12).
    rec_off, it_off = _turns(a, {"bounded_stimulus": True})
    rec_on, it_on = _turns(b, {"bounded_stimulus": True, "wm_turnover": True, "wm_turnover_recent": 0})
    sti = lambda it: float(it["attention"]["sti"])
    # display no longer counts as use; the canary's STI here comes from the bounded relevance stimulus
    # (<= stimulus_max per turn), not from display, so on is never above off and stays finite.
    assert rec_on.get("use_count", 0) < rec_off["use_count"]
    assert sti(it_on) <= sti(it_off) and math.isfinite(sti(it_on))


def test_newest_clusters_journal_order_skips_resident():
    from wmtm.recall_bridge import RecallBridge, LTMCluster
    cl = [LTMCluster(id=f"ep-note-c{i}", event_note=f"turn {i}") for i in range(6)]
    rb = RecallBridge(cl)
    st = WMTMStore(capacity=10)
    st.admit("ep-note-c5", "turn 5", source_type="recalled", initial_sti=1.0)
    assert [c.id for c in rb.newest_clusters(st, 3)] == ["ep-note-c4", "ep-note-c3", "ep-note-c2"]
    assert rb.newest_clusters(st, 0) == []


class _StubBridge:
    """Minimal recall bridge: item 'hit' matches the query, 'new' and 'old' do not."""
    def __init__(self, ids):
        self._by_id = {i: object() for i in ids}

    def _tokenize(self, msg):
        return ["q"]

    def _score_cluster(self, cl, qterms, active_ids, store):
        return 1.0 if cl is self._by_id["hit"] else 0.0


def _rent_store():
    from wmtm import context as ctx
    s = WMTMStore(capacity=10)
    for i in ("hit", "new", "old"):
        s.admit(i, i, initial_sti=8.0)
    s.get("old").age = 50
    s.get("new").age = 2
    return ctx, s, _StubBridge(["hit", "new", "old"])


def test_rent_grace_off_new_item_pays_rent():
    ctx, s, b = _rent_store()
    ctx.relevance_stimulus(s, b, "q", stimulus_max=10.0)
    assert s.get("new").attention.sti < 8.0 and s.get("old").attention.sti < 8.0


def test_rent_grace_on_spares_only_young_items():
    ctx, s, b = _rent_store()
    ctx.relevance_stimulus(s, b, "q", stimulus_max=10.0, rent_grace=30)
    assert s.get("new").attention.sti == 8.0
    assert s.get("old").attention.sti < 8.0
    assert s.get("hit").attention.sti > 8.0


def _ml_journal(tmp_path):
    from wmtm.journal import PettaJournal
    j = PettaJournal(tmp_path / "j")
    j.append('[round 3] A: line one\nline "two" \\ end"', about=["heard"])
    j.append("[round 4] B: single line", about=["self"])
    return j.read_lines()


def test_multiline_note_off_is_eb34fb6_behaviour(tmp_path):
    from wmtm.recall_bridge import parse_journal
    notes = [c.event_note for c in parse_journal(_ml_journal(tmp_path))]
    assert notes == ["", "[round 4] B: single line"]


def test_multiline_note_on_keeps_text(tmp_path):
    from wmtm.recall_bridge import parse_journal
    notes = [c.event_note for c in parse_journal(_ml_journal(tmp_path), multiline_notes=True)]
    assert notes[0].startswith("[round 3] A: line one\nline ")
    assert notes[0].endswith('end\\"')
    assert notes[1] == "[round 4] B: single line"


def test_multiline_unclosed_note_left_alone():
    from wmtm.recall_bridge import parse_journal
    lines = [";;; BEGIN MemoryCluster c1", "(MemoryCluster c1)", '(EventNote ev-c1 "open', "more",
             ";;; END MemoryCluster c1"]
    assert [c.event_note for c in parse_journal(lines, multiline_notes=True)] == [""]


def _admit_sti_with_huge_score(tmp_path, flags, monkeypatch):
    # A long multi-line turn gets a keyword score of hundreds (summed IDF, no upper bound); api admits score*10.
    from wmtm import recall_bridge as rbm
    orig = rbm.RecallBridge.recall

    def big(self, *a, **k):
        out = orig(self, *a, **k)
        for c in out:
            c.score = 770.0
        return out
    monkeypatch.setattr(rbm.RecallBridge, "recall", big)
    admitted = []
    orig_admit = WMTMStore.admit

    def spy(self, item_id, *a, **k):
        admitted.append((item_id, k.get("initial_sti")))
        return orig_admit(self, item_id, *a, **k)
    monkeypatch.setattr(WMTMStore, "admit", spy)
    (tmp_path / "_wmtm_flags.json").write_text(json.dumps(flags))
    m = WMTM(WMTMConfig(state_dir=tmp_path, journal=_ta.ListJournal(_ta.CANARY + _ta.DECOY), reasoner="off",
                        use_pln=False))
    q = "what is the canary codeword in the kestrel archive?"
    m.observe({"user": q, "assistant": None})
    assert m.context_for(q)
    return [s for i, s in admitted if i == _ta.CANARY_ID and s is not None]


def test_recall_admit_sti_off_is_unbounded_eb34fb6(tmp_path, monkeypatch):
    sti = _admit_sti_with_huge_score(tmp_path, {"bounded_stimulus": True}, monkeypatch)
    assert sti and max(sti) == 7700.0


def test_recall_admit_sti_on_clamped_to_stimulus_max(tmp_path, monkeypatch):
    sti = _admit_sti_with_huge_score(tmp_path, {"bounded_stimulus": True, "wm_turnover": True,
                                                "wm_turnover_recent": 0}, monkeypatch)
    assert sti and max(sti) <= 10.0


def _capacity_overflow_logged(cfg):
    # F4 fix 6: an api/recall admit over capacity leaves the victim in store._pending_evicted; eb34fb6 drains it
    # into the forgetting log only when eviction_writeback is on.
    from wmtm.orchestrator import WMTMOrchestrator
    orch = WMTMOrchestrator(WMTMStore(capacity=2), use_goalchainer=False)
    st = orch.store
    st.admit("old", "oldest turn", source_type="recalled", initial_sti=1.0)
    st.admit("mid", "middle turn", source_type="recalled", initial_sti=5.0)
    st.admit("new", "newest turn", source_type="recalled", initial_sti=5.0)
    assert "old" not in st
    orch.forget_phase(cfg=cfg)
    return [r.item_id for r in orch.forget_log.get_records()]


def test_forget_log_capacity_eviction_off_not_logged_eb34fb6():
    assert "old" not in _capacity_overflow_logged({})


def test_forget_log_capacity_eviction_on_logged():
    assert "old" in _capacity_overflow_logged({"wm_turnover": True})


def test_newest_turn_admit_enters_at_resident_median_sti(tmp_path, monkeypatch):
    # F4 fix 5: with wm_turnover on, a newest-turn admit enters at the residents' median STI (floor 10); a fixed 10
    # made it the lowest-STI resident and the next capacity victim. Runs at the DEFAULT stimulus_max (10, as omega):
    # an earlier version clamped by stimulus_max, a no-op there, and passed only because this test raised it to 100.
    seen = []
    orig_admit = WMTMStore.admit

    def spy(self, item_id, *a, **k):
        if item_id in newest_ids and item_id not in self:
            res = sorted(x.attention.sti for x in self.get_active_set())
            seen.append((item_id, k.get("initial_sti"), res[len(res) // 2] if res else 10.0, res[-1] if res else 10.0))
        return orig_admit(self, item_id, *a, **k)
    (tmp_path / "_wmtm_flags.json").write_text(json.dumps({"bounded_stimulus": True, "wm_turnover": True,
                                                           "wm_turnover_recent": 2}))
    m = WMTM(WMTMConfig(state_dir=tmp_path, journal=_ta.ListJournal(_ta.CANARY + _ta.DECOY), reasoner="off",
                        use_pln=False))
    m._ensure_store_ready()
    orch = m.orchestrator
    for j in range(5):    # steady residents well above 10, as on the omega replays (median ~50)
        orch.store.admit(f"res{j}", f"resident note {j}", source_type="recalled", initial_sti=40.0)
    monkeypatch.setattr(WMTMStore, "admit", spy)
    from wmtm import recall_bridge as rbm
    newest_ids = set()
    orig_newest = rbm.RecallBridge.newest_clusters

    def newest_spy(self, *a, **k):    # only the newest-turn path, not the ordinary (clamped) recall admit
        out = orig_newest(self, *a, **k)
        newest_ids.update(c.id for c in out)
        return out
    monkeypatch.setattr(rbm.RecallBridge, "newest_clusters", newest_spy)
    q = "what is the canary codeword in the kestrel archive?"
    m.observe({"user": q, "assistant": None})
    m.context_for(q)
    smax = float(rc.resolve(tmp_path)["stimulus_max"])
    assert seen, "no newest-turn admit happened (test would be vacuous)"
    for _id, sti0, med, mx in seen:
        assert med > 10.0                       # non-vacuous: median differs from the old fixed 10
        assert sti0 == max(med, 10.0)
        assert sti0 > smax                      # default config: entry STI really above the old clamp
        assert sti0 <= mx                       # at admit time: never above the resident max


def test_newest_turns_reserved_before_semantic_recall(tmp_path, monkeypatch):
    # F4 fix 6: with wm_turnover on, the newest-turn path takes its recall slots BEFORE the semantic loop; before,
    # the semantic loop spent the whole recall budget and every newest turn was refused (on6 forget log: evicted
    # at age 0). Budget 1 here: the single slot must go to a newest cluster even though semantic recall has a match.
    (tmp_path / "_wmtm_flags.json").write_text(json.dumps({"bounded_stimulus": True, "wm_turnover": True,
                                                           "wm_turnover_recent": 1, "recall_budget": 1}))
    from wmtm import recall_bridge as rbm
    newest_ids, admitted = set(), []
    orig_newest = rbm.RecallBridge.newest_clusters

    def newest_spy(self, *a, **k):
        out = orig_newest(self, *a, **k)
        newest_ids.update(c.id for c in out)
        return out
    monkeypatch.setattr(rbm.RecallBridge, "newest_clusters", newest_spy)
    orig_admit = WMTMStore.admit

    def spy(self, item_id, *a, **k):
        if item_id not in self and k.get("source_type", a[1] if len(a) > 1 else None) == "recalled":
            admitted.append(item_id)
        return orig_admit(self, item_id, *a, **k)
    monkeypatch.setattr(WMTMStore, "admit", spy)
    m = WMTM(WMTMConfig(state_dir=tmp_path, journal=_ta.ListJournal(_ta.CANARY + _ta.DECOY), reasoner="off",
                        use_pln=False))
    q = "what is the canary codeword in the kestrel archive?"
    m.observe({"user": q, "assistant": None})
    m.context_for(q)
    assert newest_ids, "newest path offered nothing (test would be vacuous)"
    assert admitted, "nothing recalled at all (test would be vacuous)"
    assert admitted[0] in newest_ids
    assert getattr(m.orchestrator, "wm_turnover_refused", 0) == 0
