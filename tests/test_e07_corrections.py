"""E-07: statement-level corrections, newer supersedes older (flag statement_corrections, off).

Idea from Khellar Crawford's Parser Clerk; built from scratch in wmtm.  Synthetic data only."""
from wmtm.recall_bridge import parse_journal, RecallBridge
from wmtm.store import WMTMStore
from wmtm import corrections as E


def _journal(clusters):
    out = []
    for cid, about, note in clusters:
        out += [f";;; BEGIN MemoryCluster {cid}", f"(MemoryCluster {cid})", f"(About {cid} {about})",
                f'(EventNote ev-{cid} "{note}")', f";;; END MemoryCluster {cid}"]
    return out


def test_c_make_that_correction_next_note():
    cl = parse_journal(_journal([("c1", "meeting", "The meeting is on the 12th."),
                                 ("c2", "meeting", "Make that the 14th.")]))
    out, log = E.apply(cl)
    assert [c.id for c in out] == ["c2"]
    assert "14th" in out[0].event_note and "12th" not in " ".join(c.event_note for c in out)
    assert log == [{"cluster": "c1", "stmt": 0, "hash": E.shash("The meeting is on the 12th."),
                    "by_cluster": "c2", "by_stmt": 0, "reason": "superseded-by-correction"}]
    ids = [c.cluster_id for c in RecallBridge(out).recall("meeting 12th", WMTMStore(), top_k=10)]
    assert "c1" not in ids


def test_c_same_note_keeps_other_statements():
    cl = parse_journal(_journal([("c1", "meeting", "Bring slides. The meeting is on the 12th. No, make that the 14th.")]))
    out, log = E.apply(cl)
    assert out[0].event_note == "Bring slides. The meeting is on the 14th." and len(log) == 1


def test_restated_full_statement_supersedes():
    cl = parse_journal(_journal([("c1", "x", "The launch is at 3pm."), ("c2", "x", "The launch is at 5pm.")]))
    out, log = E.apply(cl)
    assert [c.id for c in out] == ["c2"] and log[0]["cluster"] == "c1"


def test_different_keys_or_kinds_untouched():
    cl = parse_journal(_journal([("c1", "x", "The meeting is on the 12th."), ("c2", "x", "The party is on the 14th."),
                                 ("c3", "x", "The meeting is in room 4."), ("c4", "x", "Make that 5pm.")]))
    out, log = E.apply(cl)
    assert [c.id for c in out] == ["c1", "c2", "c3", "c4"] and log == []


def test_correction_far_away_ignored():
    cl = parse_journal(_journal([("c1", "x", "The meeting is on the 12th."), ("c2", "x", "unrelated"),
                                 ("c3", "x", "Make that the 14th.")]))
    out, log = E.apply(cl)
    assert log == [] and len(out) == 3


def _api(tmp_path, monkeypatch, on):
    import os
    from wmtm.api import WMTM, WMTMConfig
    for k in list(os.environ):
        if k.startswith("WMTM_"):
            monkeypatch.delenv(k, raising=False)
    if on:
        monkeypatch.setenv("WMTM_STATEMENT_CORRECTIONS", "1")
    jd = tmp_path / "_journal"; jd.mkdir()
    (jd / "journal.metta").write_text("\n".join(_journal([("c1", "meeting", "The meeting is on the 12th."),
                                                          ("c2", "meeting", "Make that the 14th.")])) + "\n")
    w = WMTM(WMTMConfig(state_dir=str(tmp_path)))
    w._ensure_journal_ready()
    return w


def test_c_api_flag_on_only_new_value(tmp_path, monkeypatch):
    w = _api(tmp_path, monkeypatch, True)
    notes = [c.event_note for c in w._journal_clusters]
    assert notes == ["The meeting is on the 14th."] and w.correction_log[0]["reason"] == "superseded-by-correction"


def test_c_api_flag_off_unchanged(tmp_path, monkeypatch):
    w = _api(tmp_path, monkeypatch, False)
    assert [c.id for c in w._journal_clusters] == ["c1", "c2"] and w.correction_log == []


def test_coarse_key_far_or_freetext_not_superseded():
    """Useless-if guard: the same coarse key in distant notes, or with free-text values, is not a correction."""
    cl = parse_journal(_journal([("c1", "x", "The progress post is at position 10."), ("c2", "x", "unrelated"),
                                 ("c3", "x", "The launch is at 3pm."), ("c4", "x", "x"), ("c5", "x", "y"),
                                 ("c6", "x", "The launch is at 5pm."),
                                 ("c7", "x", "The progress post is at position 12.")]))
    out, log = E.apply(cl)
    assert log == [] and len(out) == 7


def test_make_that_freetext_value_next_note():
    cl = parse_journal(_journal([("c1", "x", "The meeting is in room 4."), ("c2", "x", "Make that room 5.")]))
    out, log = E.apply(cl)
    assert [c.event_note for c in out] == ["The meeting is in room 5."] and len(log) == 1
