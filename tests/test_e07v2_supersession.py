"""t-2026-12-12-wmtm-m04-e07-v2: E-07 v2 cue patterns, window, subject+slot match; M-04 value supersession; flags off."""
from dataclasses import dataclass

from wmtm import corrections_v2 as C2, supersession as S, runtime_config as rc


@dataclass(frozen=True)
class Cl:
    id: str
    event_note: str


def _run(mod, notes):
    cls = [Cl(i, t) for i, t in notes]
    return mod.apply(cls)


def test_flags_default_off():
    for k in ("statement_corrections_v2", "value_supersession", "statement_corrections", "contradiction_resolution"):
        assert rc.SPEC[k][2] is False


def test_cue_label_not_form():
    c = C2.cue("Correction: S1=1 is at 31/72, not 30/72.")
    assert c["kind"] == "label" and c["new"] == "31/72" and c["old"] == "30/72" and C2.slot(c["new"]) == "count"
    c = C2.cue("09:09Z CORRECTION: the task is blocked (not done).")
    assert c["kind"] == "label" and c["old"] == "done" and C2.slot(c["new"]) == "status"
    c = C2.cue("LTM-042 correction: the manifest is at a/b.json (not root).")
    assert c is not None and c["old"] == "root"


def test_cue_short_forms():
    for t in ("Make that 5.", "No, make that 01:34.", "Actually, make that 04:20.", "Sorry, make that 1723."):
        assert C2.cue(t)["kind"] == "short"
    assert C2.cue("The shard count is at 30.") is None


def test_label_with_old_retires_matching_subject():
    out, log = _run(C2, [("ep-1", "Zq9=4 is at 30/72, 0 blue."), ("ep-2", "Correction: Zq9=4 is at 31/72, not 30/72.")])
    assert [(r["cluster"], r["by_cluster"]) for r in log] == [("ep-1", "ep-2")]
    assert [c.id for c in out] == ["ep-2"]


def test_subject_mismatch_not_retired():
    _, log = _run(C2, [("ep-1", "The cycle count is at 30."), ("ep-2", "Correction: the shard count is at 31, not 30.")])
    assert log == []


def test_window_skips_writeback_clusters():
    notes = [("ep-1", "The shard count is at 30.")] + [("wmtm-derived-%d" % i, "x is 1.") for i in range(5)] + \
            [("ep-2", "Correction: the shard count is at 31, not 30.")]
    _, log = _run(C2, notes)
    assert [r["cluster"] for r in log] == ["ep-1"]


def test_window_limit_journal_notes():
    notes = [("ep-0", "The shard count is at 30.")] + [("ep-%d" % i, "Nothing here.") for i in range(1, 4)] + \
            [("ep-9", "Correction: the shard count is at 31, not 30.")]
    _, log = _run(C2, notes)
    assert log == []


def test_bare_make_that_ambiguous_refused():
    # SA28 / SX26 / SC28 shape: two subjects of the same slot alive, the bare cue must not pick either
    notes = [("seed-SA28", "The rerun progress is at 4."), ("seed-SX26", "The identical count is at 0."),
             ("seed-SC28", "Make that 5.")]
    _, log = _run(C2, notes)
    assert all(r["reason"] != C2.REASON for r in log)


def test_bare_make_that_ambiguous_refused_with_unkeyed_notes_between():
    # review 1 finding 2 (turn-73 layout): notes without a keyed value between the rival and the cue must not
    # push the rival out of view; the guard must not depend on journal layout
    notes = [("r-a", "The rerun progress is at 4.")] + [("r-n%d" % i, "Nothing here.") for i in range(7)] + \
            [("r-x", "The identical count is at 0."), ("r-c", "Make that 5.")]
    _, log = _run(C2, notes)
    assert all(r["reason"] != C2.REASON for r in log)
    assert any(r["reason"] == "skipped-ambiguous" for r in log)


def test_bare_make_that_unambiguous():
    _, log = _run(C2, [("a", "The shard count is at 30."), ("b", "Actually, make that 31.")])
    assert [(r["cluster"], r["reason"]) for r in log] == [("a", C2.REASON)]


def test_supersession_same_subject_slot():
    out, log = _run(S, [("a", "The shard count is at 30."), ("b", "The shard count is at 28.")])
    assert [(r["cluster"], r["slot"]) for r in log] == [("a", "count")]
    assert [c.id for c in out] == ["b"]


def test_supersession_needs_same_subject_and_shape():
    _, log = _run(S, [("a", "The shard count is at 30."), ("b", "The cycle count is at 28."),
                      ("c", "The shard count is at 31/72.")])
    assert log == []


def test_supersession_free_text_never():
    _, log = _run(S, [("a", "The plan is to merge later."), ("b", "The plan is to drop it.")])
    assert log == []


def test_supersession_skips_writeback():
    _, log = _run(S, [("a", "The shard count is at 30."), ("wmtm-derived-1", "The shard count is at 28.")])
    assert log == []


def _api(tmp_path, monkeypatch, env):
    import os
    from wmtm.api import WMTM, WMTMConfig
    for k in list(os.environ):
        if k.startswith("WMTM_"):
            monkeypatch.delenv(k, raising=False)
    for k in env:
        monkeypatch.setenv(k, "1")
    notes = [("c1", "The shard count is at 30."), ("c2", "The shard count is at 28."),
             ("c3", "Correction: the shard count is at 31, not 28.")]
    lines = []
    for cid, n in notes:
        lines += [f";;; BEGIN MemoryCluster {cid}", f"(MemoryCluster {cid})", f"(About {cid} x)",
                  f'(EventNote ev-{cid} "{n}")', f";;; END MemoryCluster {cid}"]
    jd = tmp_path / "_journal"; jd.mkdir()
    (jd / "journal.metta").write_text("\n".join(lines) + "\n")
    w = WMTM(WMTMConfig(state_dir=str(tmp_path)))
    w._ensure_journal_ready()
    return w, lines


def test_api_flags_off_identical_to_plain_parse(tmp_path, monkeypatch):
    from wmtm.recall_bridge import parse_journal
    from wmtm.journal import resolve_supersedes
    w, lines = _api(tmp_path, monkeypatch, [])
    plain = parse_journal(resolve_supersedes(lines))
    assert [(c.id, c.event_note) for c in w._journal_clusters] == [(c.id, c.event_note) for c in plain]
    assert w.correction_log == [] and w.supersession_log == []


def test_api_v2_on(tmp_path, monkeypatch):
    w, _ = _api(tmp_path, monkeypatch, ["WMTM_STATEMENT_CORRECTIONS_V2"])
    assert [r["cluster"] for r in w.correction_log if r["reason"] == C2.REASON] == ["c2"]


def test_api_supersession_on(tmp_path, monkeypatch):
    w, _ = _api(tmp_path, monkeypatch, ["WMTM_VALUE_SUPERSESSION"])
    assert [(r["cluster"], r["by_cluster"]) for r in w.supersession_log if r["reason"] == S.REASON] == \
           [("c1", "c2"), ("c2", "c3")]


def test_supersession_series_of_readings_skipped():
    notes = [("a", "The load is at 21.5."), ("b", "The load is at 22.1."), ("c", "The load is at 23.4."),
             ("d", "The load is at 20.9.")]
    _, log = _run(S, notes)
    sup = [r["cluster"] for r in log if r["reason"] == S.REASON]
    assert sup == ["a"] and any(r["reason"] == "skipped-series" for r in log)


def test_supersession_explicit_correction_beats_series():
    notes = [("a", "The load is at 21.5."), ("b", "The load is at 22.1."), ("c", "The load is at 23.4."),
             ("d", "Correction: the load is at 23.9, not 23.4.")]
    _, log = _run(S, notes)
    assert ("c", "d") in [(r["cluster"], r["by_cluster"]) for r in log if r["reason"] == S.REASON]
