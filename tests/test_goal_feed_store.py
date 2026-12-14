"""g01b: goal_feed_store - the engine also gets open store items (synthetic data only)."""
import json, time
from wmtm.goals import engine
from wmtm import runtime_config as rc

NOW = 1765600000.0


def _state(tmp_path, items):
    # the worker reads the store and passes the items in (goal_store_items); the engine never opens it
    return {"goal_store_items": {d["id"]: d for d in items}, "goal_feed_n": 12, "goal_max_item_age_days": 7.0}


def _it(i, content, age_s=60, st="recalled"):
    return {"id": i, "content": content, "source_type": st, "origin_timestamp": NOW - age_s, "attention": {"sti": 1.0}}


OPEN = "Status of the build is fine. Still waiting on Ben for the approval of the release plan."


def test_default_off():
    assert rc.resolve(None)["goal_feed_store"] is False and rc.resolve(None)["goal_feed_n"] == 12


def test_feed_keeps_marker_items_only(tmp_path):
    cfg = _state(tmp_path, [_it("a", OPEN), _it("b", "Nothing to see here, just a plain long sentence.")])
    out = engine.store_feed(cfg, cfg["goal_store_items"], set(), NOW)
    assert [r["id"] for r in out] == ["a"] and out[0]["source_type"] == "recalled" and out[0]["feed"] == "store"


def test_feed_dedup_cap_age_type(tmp_path):
    items = [_it("x%d" % k, OPEN, age_s=60 * (k + 1)) for k in range(5)]
    items += [_it("old", OPEN, age_s=8 * 86400), _it("der", OPEN, st="derived"), _it("u", OPEN, st="user")]
    cfg = _state(tmp_path, items)
    out = engine.store_feed(cfg, cfg["goal_store_items"], {"x0"}, NOW, n=3)
    assert [r["id"] for r in out] == ["u", "x1", "x2"]          # newest first, x0 already in raw, cap 3
    ids = {r["id"] for r in engine.store_feed(cfg, cfg["goal_store_items"], set(), NOW, n=50)}
    assert "old" not in ids and "der" not in ids


def test_feed_errors_swallowed(tmp_path):
    assert engine.store_feed({}, None, set(), NOW) == []
    assert engine.store_feed({}, {}, set(), NOW) == []
    assert engine.store_feed({}, "not a store", set(), NOW) == []
    assert engine.store_feed({}, [None, 3], set(), NOW) == []
    assert engine.store_feed({"goal_feed_n": 0}, {"a": {"id": "a", "content": OPEN}}, set(), NOW) == []


def test_inputs_flag_gates_feed(tmp_path):
    cfg = _state(tmp_path, [_it("a", OPEN)])
    cfg.update(goal_journal_closure=False, goal_feed_source="store")
    raw = [{"id": "r1", "content": "top-K item", "source_type": "recalled"}]
    off = engine._inputs(raw, {}, dict(cfg), NOW)[0]
    on = engine._inputs(raw, {}, dict(cfg, goal_feed_store=True), NOW)[0]
    assert [r["id"] for r in off] == ["r1"] and [r["id"] for r in on] == ["r1", "a"]
    dup = engine._inputs([{"id": "a", "content": OPEN}], {}, dict(cfg, goal_feed_store=True), NOW)[0]
    assert [r["id"] for r in dup] == ["a"]


def _journal(tmp_path, notes):
    p = tmp_path / "j.metta"
    p.write_text("".join('(EventNote ev-ep-note-%s "%s")\n' % (i, c) for i, c in notes))
    return str(p)


def test_journal_marker_feed(tmp_path):
    from wmtm.goals import notes
    t = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(NOW - 3600))
    old = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(NOW - 30 * 86400))
    j = _journal(tmp_path, [(t, OPEN), (t.replace("Z", "Z-1"), "Plain status note, nothing open."), (old, OPEN)])
    cfg = {"goal_journal_path": j, "goal_feed_n": 12, "goal_max_item_age_days": 7.0}
    st = {}
    r = notes.marker_feed(cfg, NOW, (), stats=st)
    assert [x["id"] for x in r] == ["ep-note-" + t] and r[0]["feed"] == "journal" and st["candidates"] == 1
    assert notes.marker_feed(cfg, NOW, {"ep-note-" + t}) == []
    assert notes.marker_feed(dict(cfg, goal_journal_path=str(tmp_path / "none")), NOW) == []
    on = engine._inputs([{"id": "r1", "content": "x"}], {}, dict(cfg, goal_feed_store=True, goal_journal_closure=False), NOW)[0]
    assert [x["id"] for x in on] == ["r1", "ep-note-" + t]
    # journal-only replay inputs carry no sender: the fed item has no user/chat fields
    assert not any(k in r[0] for k in ("user_id", "chat_id", "who"))
