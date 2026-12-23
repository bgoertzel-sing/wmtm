"""t-2026-12-21-omega-collapse-wmtm-turnover (F4): wm_turnover (default off).

Off = eb34fb6 behaviour: a displayed item is recorded as used (so _reinforce boosts it +2 every cycle) and
re-admitting a resident boosts it again, so residents' STI grows past what any new turn is admitted at (<= 10) and
new turns are evicted first.  On: display is not use, and re-admit only lifts STI to the admit value.
"""
import math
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
    rec_on, it_on = _turns(b, {"bounded_stimulus": True, "wm_turnover": True})
    sti = lambda it: float(it["attention"]["sti"])
    # display no longer counts as use; the canary's STI here comes from the bounded relevance stimulus
    # (<= stimulus_max per turn), not from display, so on is never above off and stays finite.
    assert rec_on.get("use_count", 0) < rec_off["use_count"]
    assert sti(it_on) <= sti(it_off) and math.isfinite(sti(it_on))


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


def test_rent_free_unset_new_item_pays_rent():
    ctx, s, b = _rent_store()
    ctx.relevance_stimulus(s, b, "q", stimulus_max=10.0)
    assert s.get("new").attention.sti < 8.0 and s.get("old").attention.sti < 8.0


def test_r2_rent_free_spares_only_named_items():
    ctx, s, b = _rent_store()
    ctx.relevance_stimulus(s, b, "q", stimulus_max=10.0, rent_free={"new"})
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
    sti = _admit_sti_with_huge_score(tmp_path, {"bounded_stimulus": True, "wm_turnover": True}, monkeypatch)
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


# --- rules R1, R2, R4 (reports/t-2026-12-22-omega-collapse-memgen-turnover-general/RULES.md) ---

def _bridge(n):
    from wmtm.recall_bridge import RecallBridge, LTMCluster
    return RecallBridge([LTMCluster(id=f"ep-note-c{i}", event_note=f"turn {i}") for i in range(n)])


def test_r1_clusters_since_last_turn_newest_first():
    rb = _bridge(6)
    assert [c.id for c in rb.clusters_since("ep-note-c3")] == ["ep-note-c5", "ep-note-c4"]
    assert rb.clusters_since("ep-note-c5") == []
    assert len(rb.clusters_since(None)) == len(rb.clusters_since("gone")) == 6


def _wm(tmp_path, journal, **flags):
    (tmp_path / "_wmtm_flags.json").write_text(json.dumps(dict({"bounded_stimulus": True, "wm_turnover": True}, **flags)))
    return WMTM(WMTMConfig(state_dir=tmp_path, journal=journal, reasoner="off", use_pln=False, capacity=20,
                           journal_refresh_interval=0))


def _hear(m, i):
    line = f"[round {i}] S{i}: remark number{i} about subject{i}"
    m.journal.append(line, about=["heard"])
    m.observe({"user": line})
    return line


@pytest.mark.parametrize("gap", [1, 2, 5, 8])
def test_r1_every_message_since_last_turn_is_admitted(tmp_path, gap):
    # gap = messages between two turns of one agent; nothing tells the code what it is
    from wmtm.journal import PettaJournal
    m, i = _wm(tmp_path, PettaJournal(tmp_path / "j")), 0
    for _ in range(5):
        lines = []
        for _ in range(gap):
            lines.append(_hear(m, i)); i += 1
        m.context_for("what now?")
        held = " ".join(it.content for it in m.orchestrator.store.get_active_set())
        assert all(ln.split(": ")[1] in held for ln in lines)


def test_r1_position_survives_a_restart(tmp_path):
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"))
    _hear(m, 0); m.context_for("what now?")
    last = m.orchestrator.wm_turnover_last
    m2 = _wm(tmp_path, PettaJournal(tmp_path / "j"))
    m2._ensure_store_ready()
    assert last and m2.orchestrator.wm_turnover_last == last


def test_r1_new_messages_do_not_use_the_recall_budget(tmp_path):
    # capacity 20, share 0.5: 25 new messages -> the newest 10 enter; the one recall place still serves an old item
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"), recall_budget=1)
    m.journal.append("[round 0] A: the walrus lives in Tromso", about=["heard"])
    for i in range(1, 25):
        _hear(m, i)
    m.context_for("where is that walrus?")
    held = [it.content for it in m.orchestrator.store.get_active_set() if it.source_type == "recalled"]
    assert all(any(f"number{i} " in c for c in held) for i in range(15, 25))
    assert any("Tromso" in c for c in held) and len(held) == 11


def test_r2_newest_ids():
    rb = _bridge(6)
    assert rb.newest_ids(2) == {"ep-note-c4", "ep-note-c5"} and rb.newest_ids(0) == set()


def test_r2_protected_item_is_not_the_capacity_victim():
    s = WMTMStore(capacity=2)
    s.admit("new", "n", initial_sti=1.0); s.admit("old", "o", initial_sti=9.0)
    s.turnover_protected = {"new"}
    s.admit("x", "x", initial_sti=5.0)
    assert "new" in s and "old" not in s


def test_r2_all_protected_falls_back_to_lowest_sti():
    s = WMTMStore(capacity=2)
    s.admit("a", "a", initial_sti=1.0); s.admit("b", "b", initial_sti=9.0)
    s.turnover_protected = {"a", "b"}
    s.admit("x", "x", initial_sti=5.0)
    assert "a" not in s and "b" in s and len(s.get_active_set()) == 2


def test_r4_entry_sti_ignores_residents(tmp_path, monkeypatch):
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"))
    m._ensure_store_ready()
    for j in range(5):
        m.orchestrator.store.admit(f"res{j}", f"resident {j}", source_type="recalled", initial_sti=400.0)
    seen, orig = [], WMTMStore.admit

    def spy(self, item_id, *a, **k):
        if k.get("source_type") == "recalled" and item_id not in self:
            seen.append(k["initial_sti"])
        return orig(self, item_id, *a, **k)
    monkeypatch.setattr(WMTMStore, "admit", spy)
    _hear(m, 0); m.context_for("what now?")
    assert seen and set(seen) == {float(rc.resolve(tmp_path)["stimulus_max"])}


# --- embedding speed-up (flag on only) ---

class _CountingModel:
    def __init__(self):
        self.batches = []

    def encode(self, texts, **kw):
        import numpy as np
        self.batches.append(len(texts))
        return np.array([[float(len(t)), 1.0] for t in texts])


@pytest.mark.parametrize("share,batches", [(False, [3, 3]), (True, [1, 1, 1])])
def test_embedding_vectors_shared_between_indexes_only_with_flag(tmp_path, monkeypatch, share, batches):
    from wmtm import embed_index as ei
    model = _CountingModel()
    monkeypatch.setattr(ei, "_get_model", lambda: model)
    monkeypatch.setattr(ei, "share_vectors", share)
    monkeypatch.setattr(ei, "_shared", {})
    a, b = ei.EmbedIndex(tmp_path / "a.npz"), ei.EmbedIndex(tmp_path / "b.npz")
    assert a.ensure(["x", "yy", "zzz"]) and b.ensure(["x", "yy", "zzz"])
    assert model.batches == batches
    assert [v.tolist() for v in a._vecs.values()] == [v.tolist() for v in b._vecs.values()]


# --- rule R3 ---

def test_r3_stay_window_and_dropped_items():
    from wmtm.orchestrator import WMTMOrchestrator
    s = WMTMStore(capacity=5)
    for k in ("now", "old", "future"):
        s.admit(k, k)
    o = WMTMOrchestrator(s, use_pln=False)
    o._cycle = 10
    o.wm_turnover_recalled = {"now": [8, 0], "old": [7, 0], "gone": [10, 0], "future": [11, 0]}
    assert set(o.wm_turnover_stays(3)) == {"now"}
    assert o.wm_turnover_stays(0) == {}


def test_r3_recalled_item_is_held_for_its_stay(tmp_path):
    # capacity 20, share 0.5, budget 5 -> T = 2 turns; the other residents all have far higher STI
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"), recall_budget=5)
    for i in range(40):
        _hear(m, i)
    m._ensure_store_ready()
    o = m.orchestrator
    for j in range(20):
        o.store.admit(f"res{j}", f"resident {j}", source_type="recalled", initial_sti=400.0)
    m._ensure_journal_ready()
    o.wm_turnover_last = m._journal_clusters[-1].id           # nothing new: every slot is recall's
    m.context_for("remark number3 about subject3")
    stay = dict(o.wm_turnover_recalled)
    assert stay and all(k in o.store for k in stay)
    for i in range(40, 45):
        _hear(m, i)
    m.context_for("something else entirely")
    assert all(k in o.store for k in stay)


# --- rule R5 ---

def test_r5_every_cue_recalls_and_excluded_ids_do_not():
    from wmtm.recall_bridge import RecallBridge, LTMCluster
    rb = RecallBridge([LTMCluster(id=f"ep-note-{w}", event_note=f"{w} fact")
                       for w in ("walrus", "comet", "teapot")])
    st = WMTMStore(capacity=5)
    ids = lambda cues, **k: {c.cluster_id for c in rb.recall_cues(cues, st, 5, **k)}
    assert ids(["walrus"]) == {"ep-note-walrus"}
    assert ids(["walrus", "comet"]) == {"ep-note-walrus", "ep-note-comet"}
    assert ids(["walrus", "comet"], exclude=frozenset({"ep-note-comet"})) == {"ep-note-walrus"}
    assert len(rb.recall_cues(["walrus", "comet"], st, 1)) == 1


def test_r5_old_item_named_by_an_earlier_new_message_is_recalled(tmp_path):
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"), recall_budget=6)
    m.journal.append("[round 0] A: the walrus lives in Tromso", about=["heard"])
    for i in range(1, 40):
        _hear(m, i)
    m.context_for("what now?")
    held = lambda: any("Tromso" in it.content for it in m.orchestrator.store.get_active_set())
    assert not held()
    m.journal.append("[round 40] B: where is that walrus?", about=["heard"])
    _hear(m, 41)
    m.context_for("[round 41] S41: remark number41 about subject41")      # the last message does not name it
    assert held()


# --- rule R6 ---

def _entries(n_rest, n_stay):
    e = lambda i, k: {"id": f"{k}{i}", "src": "recalled", "content": f"{k} item {i}", "sti": 1.0, "total": 1.0, "age": i}
    return [e(i, "rest") for i in range(n_rest)] + [e(i, "stay") for i in range(n_stay)]


@pytest.mark.parametrize("n_rest,n_stay,want", [(30, 30, 7), (30, 3, 3), (4, 30, 11)])
def test_r6_shown_lines_are_shared(monkeypatch, n_rest, n_stay, want):
    from wmtm import context as ctx
    monkeypatch.setattr(ctx, "_belief_tag", lambda e, *a: "recalled")
    rel = {"scores": {f"rest{i}": 1.0 for i in range(n_rest)}, "terms": {"item": 1.0}, "smax": 1.0,
           "stay": [f"stay{i}" for i in range(n_stay)]}
    text, shown = ctx.render_ranked(_entries(n_rest, n_stay), rel, 1, {})
    stay = [i for i in shown if i.startswith("stay")]
    assert len(shown) == 15 and stay == [f"stay{i}" for i in range(want)]     # best recall rank first
    rel.pop("stay")
    assert not any(i.startswith("stay") for i in ctx.render_ranked(_entries(n_rest, n_stay), rel, 1, {})[1])


def test_r6_stay_survives_a_restart(tmp_path):
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"), recall_budget=6)
    m.journal.append("[round 0] A: the walrus lives in Tromso", about=["heard"])
    for i in range(1, 40):
        _hear(m, i)
    m.context_for("what now?")
    _hear(m, 40)
    text = m.context_for("where is that walrus?")
    assert "Tromso" in str(text) and m.orchestrator.context_rel["stay"]
    m2 = _wm(tmp_path, PettaJournal(tmp_path / "j"))
    m2._ensure_store_ready()
    assert m2.orchestrator.wm_turnover_recalled == m.orchestrator.wm_turnover_recalled != {}


# --- WMTM's own writeback notes are not messages ---

def test_own_writeback_notes_are_not_messages():
    from wmtm.item import WMTMItem
    from wmtm.recall_bridge import RecallBridge, LTMCluster
    from wmtm.writeback import format_derived_metta, format_enrichment_metta
    it = WMTMItem(id="x", content="walrus fact", source_type="recalled")
    rb = RecallBridge([LTMCluster(id="m1", event_note="walrus one"),
                       LTMCluster(id="e", event_note=format_enrichment_metta(it)),
                       LTMCluster(id="m2", event_note="walrus two"),
                       LTMCluster(id="d", event_note=format_derived_metta(it))])
    assert [c.id for c in rb.clusters_since(None)] == ["m2", "m1"]
    assert rb.clusters_since("m2") == []
    assert rb.newest_ids(2) == {"m1", "m2"} and rb.newest_ids(0) == set()
    assert rb.enrichment_ids() == {"e"}


def test_r6_share_setting(monkeypatch):
    from wmtm import context as ctx
    monkeypatch.setattr(ctx, "_belief_tag", lambda e, *a: "recalled")
    rel = {"scores": {f"rest{i}": 1.0 for i in range(30)}, "terms": {"item": 1.0}, "smax": 1.0,
           "stay": [f"stay{i}" for i in range(30)]}
    n = lambda v: sum(i.startswith("stay") for i in ctx.render_ranked(_entries(30, 30), rel, 1, {"wm_turnover_show_share": v})[1])
    assert [n(0.25), n(0.5), n(1.0)] == [3, 7, 15]


@pytest.mark.parametrize("share,query_calls", [(False, 2), (True, 1)])
def test_query_vector_shared_only_with_flag(tmp_path, monkeypatch, share, query_calls):
    from wmtm import embed_index as ei
    from wmtm.recall_bridge import LTMCluster
    model = _CountingModel()
    monkeypatch.setattr(ei, "_get_model", lambda: model)
    monkeypatch.setattr(ei, "share_vectors", share)
    monkeypatch.setattr(ei, "_shared", {})
    cl = [LTMCluster(id="a", event_note="walrus")]
    ix = ei.EmbedIndex(tmp_path / "a.npz")
    ix.ensure(["walrus"])
    model.batches.clear()
    assert ix.rank("cue", cl) == ix.rank("cue", cl)
    assert len(model.batches) == query_calls


# --- held items can be recalled again (D6) ---

def test_held_item_is_a_candidate_only_when_asked():
    rb = _bridge(3)
    st = WMTMStore(capacity=5)
    st.admit("ep-note-c1", "turn 1")
    ids = lambda **k: {c.cluster_id for c in rb.recall_cues(["turn"], st, 5, **k)}
    assert "ep-note-c1" not in ids() and "ep-note-c1" in ids(include_held=True)


def test_held_item_named_by_a_new_message_gets_a_new_stay(tmp_path):
    # the held old item has the lowest STI, so without a stay this turn's admits evict it first
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"), recall_budget=5)
    m.journal.append("[round 0] A: the walrus lives in Tromso", about=["heard"])
    for i in range(1, 40):
        _hear(m, i)
    m._ensure_store_ready(); m._ensure_journal_ready()
    o, old = m.orchestrator, m._journal_clusters[0]
    for j in range(19):
        o.store.admit(f"res{j}", f"resident {j}", source_type="recalled", initial_sti=400.0)
    o.store.admit(old.id, old.event_note, source_type="recalled", initial_sti=1.0)
    o.wm_turnover_last = m._journal_clusters[-1].id
    m.journal.append("[round 40] B: where is that walrus?", about=["heard"])
    _hear(m, 41)
    m.context_for("what now?")
    assert old.id in o.store and old.id in o.wm_turnover_recalled
    assert len(o.wm_turnover_recalled) <= 5              # at most budget stays start per turn


# --- rule R7 ---

def _notes(*notes, ranker=None):
    from wmtm.recall_bridge import RecallBridge, LTMCluster
    return RecallBridge([LTMCluster(id=f"n{i}", event_note=x) for i, x in enumerate(notes)], semantic_ranker=ranker)


def test_r7_one_sentence_of_a_long_message_is_enough():
    # n0 is named by one sentence; n1 shares more words with the message as a whole
    rb = _notes("walrus sleeps in Tromso harbour", "budget plan report meeting agenda invoice travel hotel ticket")
    cue = "The budget is late. The plan and report wait. Meeting agenda is open. Where does the walrus sleeps harbour?"
    st = WMTMStore(capacity=5)
    assert rb.recall_cues([cue], st, 2)[0].cluster_id == "n0"
    assert rb.recall(cue, st, top_k=2)[0].cluster_id == "n1"        # the whole-message sum prefers the other one


def test_r7_keyword_and_embedding_rankings_take_turns():
    rb = _notes("walrus alpha", "walrus beta gamma", "comet", ranker=lambda q, pool: [("n2", 0.9), ("n0", 0.8), ("n1", 0.1)])
    got = [c.cluster_id for c in rb.recall_cues(["walrus alpha"], WMTMStore(capacity=5), 3, semantic=True)]
    assert got == ["n0", "n2", "n1"]


def test_r7_ranker_failure_degrades_to_keywords():
    def broken(q, pool):
        raise RuntimeError("no model")
    got = _notes("walrus", ranker=broken).recall_cues(["walrus"], WMTMStore(capacity=5), 3, semantic=True)
    assert [c.cluster_id for c in got] == ["n0"]


def test_r7_current_message_is_one_cue(tmp_path, monkeypatch):
    from wmtm.journal import PettaJournal
    from wmtm.recall_bridge import RecallBridge
    m, seen, orig = _wm(tmp_path, PettaJournal(tmp_path / "j")), [], RecallBridge.recall_cues
    monkeypatch.setattr(RecallBridge, "recall_cues", lambda self, cues, *a, **k: (seen.append(cues), orig(self, cues, *a, **k))[1])
    _hear(m, 0); _hear(m, 1)
    m.context_for("remark number1 about subject1")
    assert [len(c) for c in seen] == [2] and "number1" in seen[0][0]


# --- R6 order: strength of match (D9) ---

def test_r6_order_is_match_strength_and_the_two_kinds_take_turns():
    from wmtm.orchestrator import WMTMOrchestrator
    s = WMTMStore(capacity=9)
    for k in ("k_weak", "k_strong", "k_tie_old", "k_tie_new", "e_weak", "e_strong"):
        s.admit(k, k)
    o = WMTMOrchestrator(s, use_pln=False)
    o.wm_turnover_recalled = {"k_weak": [5, 0, 0.2, False], "k_strong": [4, 6, 0.9, False], "gone": [5, 0, 1.0, False],
                              "k_tie_old": [3, 0, 0.5, False], "k_tie_new": [5, 9, 0.5, False],
                              "e_weak": [5, 0, 0.7, True], "e_strong": [5, 3, 0.8, True]}
    assert o.wm_turnover_order() == ["k_strong", "e_strong", "k_tie_new", "e_weak", "k_tie_old", "k_weak"]


def test_r6_candidates_say_which_ranking_found_them():
    rb = _notes("walrus alpha", "comet", ranker=lambda q, pool: [("n1", 0.9), ("n0", 0.8)])
    got = rb.recall_cues(["walrus alpha"], WMTMStore(capacity=5), 3, semantic=True)
    assert [(c.cluster_id, c.by_embedding) for c in got] == [("n0", False), ("n1", True)]


# --- D10: no made-up relevance for new messages ---

def test_new_message_without_a_word_match_has_no_relevance(tmp_path):
    from wmtm.journal import PettaJournal
    m = _wm(tmp_path, PettaJournal(tmp_path / "j"))
    m.journal.append("walrus sleeps", about=["heard"])
    m.journal.append("comet passes", about=["heard"])
    m.context_for("comet passes")
    o = m.orchestrator
    ids = {it.content: it.id for it in o.store.get_active_set() if it.source_type == "recalled"}
    scores = o.context_rel["scores"]
    assert "walrus sleeps" in ids and ids["walrus sleeps"] not in scores
    assert scores[ids["comet passes"]] == 1.0
