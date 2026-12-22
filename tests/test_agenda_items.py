"""t-2026-12-22-omega-collapse-t3: agenda items + WMTM.credit() (flag agenda_items, default off)."""
import json, math
import pytest

from wmtm.api import WMTM, WMTMConfig
from wmtm import agenda_items as ag


class ListJournal:
    def __init__(self, text=""):
        self.lines = text.splitlines()
    def read_lines(self):
        return list(self.lines)
    def append(self, *a, **k):
        pass


def _wmtm(tmp_path, on=True, **flags):
    if on:
        (tmp_path / "_wmtm_flags.json").write_text(json.dumps({"agenda_items": True, **flags}))
    return WMTM(WMTMConfig(state_dir=tmp_path, journal=ListJournal()))


def test_flag_off_does_nothing(tmp_path, monkeypatch):
    monkeypatch.delenv("WMTM_AGENDA_ITEMS", raising=False)
    m = _wmtm(tmp_path, on=False)
    assert m.credit(["P1"], 3.0) == {"disabled": True}
    assert m.agenda is None
    assert m._orchestrator is None          # nothing created


def test_types_links_closure(tmp_path):
    m = _wmtm(tmp_path)
    a = m.agenda
    a.add("P1", "Proposal", "use sheaves", speaker="ben", round=1)
    a.add("Q1", "OpenQuestion", "which site?", round=1, links=[("about", "P1")])
    a.add("O1", "Objection", "too heavy", round=1, links=[("objects", "P1")])
    assert {i.item_id for i in a.open_items()} == {"P1", "Q1", "O1"}
    a.add("P2", "Proposal", "the Zariski site", round=2, links=[("answers", "Q1")])
    assert a.items["Q1"].status == "closed" and a.items["Q1"].closed_by == "P2"
    a.add("P3", "Proposal", "light version", round=2, links=[("meets", "O1"), ("connects", "P1")])
    assert a.items["O1"].status == "closed"
    assert ("connects", "P3") in a.items["P1"].links
    a.add("D1", "DeadEnd", "drop it", round=3, links=[("abandons", "P1")])
    assert a.items["P1"].status == "closed"
    assert not a.close("P1")                # idempotent, one-way
    # answers to a non-question does not close
    a.add("P4", "Proposal", "x", links=[("answers", "P2")])
    assert a.items["P2"].status == "open"
    # forward link resolves when the target arrives
    a.add("P5", "Proposal", "y", links=[("answers", "Q9")])
    a.add("Q9", "OpenQuestion", "later?")
    assert a.items["Q9"].status == "closed"
    assert "agenda:P1" in m._orchestrator.store
    with pytest.raises(ValueError):
        a.add("X", "Link", "no")
    with pytest.raises(ValueError):
        a.link("P2", "likes", "P3")


def test_credit_boost_use_cap_ceiling(tmp_path):
    m = _wmtm(tmp_path, agenda_credit_cap=5.0, agenda_sti_ceiling=100.0)
    m.agenda.add("P1", "Proposal", "p")
    st = m._orchestrator.store.get("agenda:P1")
    s0 = st.attention.sti
    r = m.credit(["P1"], 3.0, round=1)
    assert r["boosted"]["agenda:P1"] == 3.0 and r["used"] == ["agenda:P1"]
    r = m.credit(["P1"], 3.0, round=1)
    assert r["boosted"]["agenda:P1"] == 2.0       # cap 5 per round
    r = m.credit(["P1"], 3.0, round=1)
    assert r["boosted"]["agenda:P1"] == 0.0
    assert m.credit(["P1"], 3.0, round=2)["boosted"]["agenda:P1"] == 3.0
    rec = m._orchestrator.utility.get_record("agenda:P1")
    assert rec.use_count == 4
    assert st.attention.sti <= 100.0 and st.attention.sti > s0
    # ceiling
    for rnd in range(3, 200):
        m.credit(["P1"], 5.0, round=rnd)
    assert st.attention.sti <= 100.0 + 1e-9


def test_credit_miss_skip_nonfinite(tmp_path):
    m = _wmtm(tmp_path)
    m.agenda.add("Q1", "OpenQuestion", "q")
    st = m._orchestrator.store.get("agenda:Q1")
    s0 = st.attention.sti
    r = m.credit(["Q1", "nope"], 0.0)
    assert r["missed"] == ["agenda:Q1"] and r["skipped"] == ["nope"] and r["boosted"] == {}
    assert st.attention.sti == s0
    assert m._orchestrator.utility.get_record("agenda:Q1").miss_count == 1
    for bad in (math.nan, math.inf):
        with pytest.raises(ValueError):
            m.credit(["Q1"], bad)


def test_wage():
    assert ag.wage(0.8, 0.5, 2.0) == pytest.approx(0.6)
    assert ag.wage(0.5, 0.8) == 0.0 and ag.wage(0.5, 0.5) == 0.0
    assert ag.wage(math.nan, 0.1) == 0.0


def test_agenda_survives_restart(tmp_path):
    """Review 1 finding 1: types, links, closure and this round's caps survive save + a new WMTM."""
    m = _wmtm(tmp_path, agenda_credit_cap=5.0)
    a = m.agenda
    a.add("P1", "Proposal", "use sheaves", round=1)
    a.add("Q1", "OpenQuestion", "which site?", round=1, links=[("about", "P1")])
    a.add("P2", "Proposal", "Zariski", round=2, links=[("answers", "Q1")])
    r = m.credit(["P1"], 4.0, round=7)
    assert r["boosted"]["agenda:P1"] == pytest.approx(4.0)
    m.save()
    m2 = WMTM(WMTMConfig(state_dir=tmp_path, journal=ListJournal()))
    b = m2.agenda
    assert set(b.items) == {"P1", "Q1", "P2"}
    assert b.items["Q1"].status == "closed" and b.items["Q1"].closed_by == "P2"
    assert b.items["Q1"].close_reason == "answers"
    assert ("about", "P1") in b.items["Q1"].links
    assert {i.item_id for i in b.open_items()} == {"P1", "P2"}
    # the per-round cap is not reset by the restart: only 1.0 room left in round 7
    r2 = m2.credit(["P1"], 4.0, round=7)
    assert r2["boosted"]["agenda:P1"] == pytest.approx(1.0)
    # restored but untouched in a turn: a second save/restart keeps it
    m2.save()
    m3 = WMTM(WMTMConfig(state_dir=tmp_path, journal=ListJournal()))
    m3._ensure_store_ready(); m3.save()
    m4 = WMTM(WMTMConfig(state_dir=tmp_path, journal=ListJournal()))
    assert m4.agenda.items["Q1"].status == "closed"


def test_connects_both_ways_when_target_added_later(tmp_path):
    a = _wmtm(tmp_path).agenda
    a.add("P1", "Proposal", "x", links=[("connects", "P2")])
    a.add("P2", "Proposal", "y")
    assert ("connects", "P2") in a.items["P1"].links
    assert ("connects", "P1") in a.items["P2"].links
