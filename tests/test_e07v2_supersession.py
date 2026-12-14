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
    # backport onto d24220e: contradiction_resolution (M-04 polarity, 8bda09e) is not on this branch, so not checked here
    for k in ("statement_corrections_v2", "value_supersession", "statement_corrections", "statement_corrections_v3"):
        assert rc.SPEC[k][2] is False


def test_cue_label_not_form():
    c = C2.cue("Correction: Qk7=2 is at 44/90, not 43/90.")
    assert c["kind"] == "label" and c["new"] == "44/90" and c["old"] == "43/90" and C2.slot(c["new"]) == "count"
    c = C2.cue("99:99Z CORRECTION: the gizmo is blocked (not done).")
    assert c["kind"] == "label" and c["old"] == "done" and C2.slot(c["new"]) == "status"
    c = C2.cue("LTM-917 correction: the zorbl file is at a/b.json (not home).")
    assert c is not None and c["old"] == "home"


def test_cue_short_forms():
    for t in ("Make that 5.", "No, make that 01:34.", "Actually, make that 04:20.", "Sorry, make that 1723."):
        assert C2.cue(t)["kind"] == "short"
    assert C2.cue("The blip count is at 30.") is None


def test_label_with_old_retires_matching_subject():
    out, log = _run(C2, [("ep-1", "Zq9=4 is at 43/90, 0 blue."), ("ep-2", "Correction: Zq9=4 is at 44/90, not 43/90.")])
    assert [(r["cluster"], r["by_cluster"]) for r in log] == [("ep-1", "ep-2")]
    assert [c.id for c in out] == ["ep-2"]


def test_subject_mismatch_not_retired():
    _, log = _run(C2, [("ep-1", "The vorn count is at 30."), ("ep-2", "Correction: the blip count is at 31, not 30.")])
    assert log == []


def test_window_skips_writeback_clusters():
    notes = [("ep-1", "The blip count is at 30.")] + [("wmtm-derived-%d" % i, "x is 1.") for i in range(5)] + \
            [("ep-2", "Correction: the blip count is at 31, not 30.")]
    _, log = _run(C2, notes)
    assert [r["cluster"] for r in log] == ["ep-1"]


def test_window_limit_journal_notes():
    notes = [("ep-0", "The blip count is at 30.")] + [("ep-%d" % i, "Nothing here.") for i in range(1, 4)] + \
            [("ep-9", "Correction: the blip count is at 31, not 30.")]
    _, log = _run(C2, notes)
    assert log == []


def test_bare_make_that_ambiguous_refused():
    # two subjects of the same slot alive, the bare cue must not pick either
    notes = [("p-a", "The flurb tally is at 4."), ("p-x", "The quix count is at 0."),
             ("p-c", "Make that 5.")]
    _, log = _run(C2, notes)
    assert all(r["reason"] != C2.REASON for r in log)


def test_bare_make_that_ambiguous_refused_with_unkeyed_notes_between():
    # review 1 finding 2 (turn-73 layout): notes without a keyed value between the rival and the cue must not
    # push the rival out of view; the guard must not depend on journal layout
    notes = [("r-a", "The flurb tally is at 4.")] + [("r-n%d" % i, "Nothing here.") for i in range(7)] + \
            [("r-x", "The quix count is at 0."), ("r-c", "Make that 5.")]
    _, log = _run(C2, notes)
    assert all(r["reason"] != C2.REASON for r in log)
    assert any(r["reason"] == "skipped-ambiguous" for r in log)


def test_bare_make_that_unambiguous():
    _, log = _run(C2, [("a", "The blip count is at 30."), ("b", "Actually, make that 37.")])
    assert [(r["cluster"], r["reason"]) for r in log] == [("a", C2.REASON)]


def test_supersession_same_subject_slot():
    out, log = _run(S, [("a", "The blip count is at 30."), ("b", "The blip count is at 28.")])
    assert [(r["cluster"], r["slot"]) for r in log] == [("a", "count")]
    assert [c.id for c in out] == ["b"]


def test_supersession_needs_same_subject_and_shape():
    _, log = _run(S, [("a", "The blip count is at 30."), ("b", "The vorn count is at 28."),
                      ("c", "The blip count is at 44/90.")])
    assert log == []


def test_supersession_free_text_never():
    _, log = _run(S, [("a", "The plan is to merge later."), ("b", "The plan is to drop it.")])
    assert log == []


def test_supersession_skips_writeback():
    _, log = _run(S, [("a", "The blip count is at 30."), ("wmtm-derived-1", "The blip count is at 28.")])
    assert log == []


def _api(tmp_path, monkeypatch, env):
    import os
    from wmtm.api import WMTM, WMTMConfig
    for k in list(os.environ):
        if k.startswith("WMTM_"):
            monkeypatch.delenv(k, raising=False)
    for k in env:
        monkeypatch.setenv(k, "1")
    notes = [("c1", "The blip count is at 30."), ("c2", "The blip count is at 28."),
             ("c3", "Correction: the blip count is at 31, not 28.")]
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


# review 2 finding 1: a rival must be alive, of the same slot and of the same value shape
def test_rival_other_slot_is_no_rival():
    _, log = _run(C2, [("a", "The blip count is at 30."), ("b", "The flurb time is at 04:20."), ("c", "Make that 37.")])
    assert [(r["cluster"], r["reason"]) for r in log] == [("a", C2.REASON)]


def test_rival_other_shape_is_no_rival():
    _, log = _run(C2, [("a", "The blip count is at 30."), ("b", "The quix count is at 44/90."), ("c", "Make that 37.")])
    assert [(r["cluster"], r["reason"]) for r in log] == [("a", C2.REASON)]


def test_dead_statement_is_no_rival():
    _, log = _run(C2, [("r", "The quix count is at 7."), ("q", "Correction: the quix count is at 8, not 7."),
                       ("s", "The blip count is at 30."), ("m", "Make that 37.")])
    assert ("r", C2.REASON) in [(x["cluster"], x["reason"]) for x in log]
    assert all("r" not in x.get("rivals", []) for x in log)
