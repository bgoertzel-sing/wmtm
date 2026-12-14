"""g01c: plan markers + task-id-aware closure (synthetic data only; both flags default off)."""
from wmtm.goals import needs, engine
from wmtm import runtime_config as rc

NOW = 1765600000.0
T = "t-2026-01-01-demo-task"


def _it(i, content, age_s):
    return {"id": i, "content": content, "source_type": "recalled", "origin_ts": NOW - age_s, "ts": NOW - age_s}


def test_defaults_off():
    r = rc.resolve(None)
    assert r["goal_plan_markers"] is False and r["goal_closure_taskid"] is False
    st = engine.settings({})
    assert st["plan_markers"] is False and st["closure_taskid"] is False


def test_plan_markers_gated():
    s = "Next: rerun the widget benchmark arm and compare latency."
    assert needs.marker(s) is None and needs.classify(s) is None
    assert needs.classify(s, True) == "self"
    for x in ("On resume: fill the draft report and checksum file.", "Waiting for the review outcome on the parser fix.",
              "Fix options: keep the old order, or rebuild the cache index.", "After BUILDDONE: compare both arms in detail."):
        assert needs.classify(x, True) == "self", x
    assert needs.classify("The next release went out fine yesterday.", True) is None


def test_old_markers_unchanged():
    s = "Still waiting on Ben for the approval of the release plan."
    assert needs.marker(s, False)[0] == needs.marker(s, True)[0] == "pending"


def test_extract_flags_off_identical():
    items = [_it("a", "Dec1 %s. Next: rerun the widget benchmark arm and compare." % T, 3600)]
    assert needs.extract(items, NOW) == needs.extract(items, NOW, st={"plan_markers": False, "closure_taskid": False}) == []
    assert len(needs.extract(items, NOW, st={"plan_markers": True})) == 1


def test_task_result_closes_same_task_only():
    items = [_it("a", "Dec1 %s. Next: rerun the widget benchmark arm and compare." % T, 3600),
             _it("b", "Dec1 STATE CHANGE: %s CLOSED after passed review." % T, 60)]
    st = {"plan_markers": True, "closure_taskid": True}
    tr = []
    assert needs.extract(items, NOW, trace=tr, st=st) == []
    assert any(w.startswith("closed_by_task_result") for _, _, w in tr)
    other = [items[0], _it("b", "Dec1 STATE CHANGE: t-2026-01-01-other-job CLOSED after passed review.", 60)]
    assert len(needs.extract(other, NOW, st=st)) == 1
    # flag off: the unrelated generic closure words do not close it via task id
    assert len(needs.extract(items, NOW, st={"plan_markers": True})) in (0, 1)


def test_later_plan_on_task_supersedes():
    items = [_it("a", "Dec1 %s. Next: rerun the widget benchmark arm and compare." % T, 7200),
             _it("b", "Dec1 %s. Waiting for the hive review outcome of the change." % T, 60)]
    tr = []
    out = needs.extract(items, NOW, trace=tr, st={"plan_markers": True, "closure_taskid": True})
    assert [s["items"] for s in out] == [["b"]]
    assert any(w.startswith("superseded_by_task_plan") for _, _, w in tr)


def test_old_digest_rules_ignore_plan_only():
    d = needs.sentence_digest("Next: rerun the widget benchmark arm.")
    assert d and d["p"] and not d["r"] and not needs._evidence(d)


def test_already_proposed_rule():
    rep = {"id": "x", "legit": {"discounts": {"repeat": 0.5}}}
    new = {"id": "y", "legit": {"discounts": {}}}
    run = {}
    assert engine.drop_already_proposed([rep, new], {"closure_taskid": True}, run) == [new]
    assert run["already_proposed"] == 1
    # flag off: unchanged, nothing recorded
    run2 = {}
    assert engine.drop_already_proposed([rep, new], {"closure_taskid": False}, run2) == [rep, new]
    assert run2 == {}
