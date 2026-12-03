"""M-06 (t-2026-12-02-wmtm-m06-lti-recall): persisted long-term importance in recall, weight 0 by default."""
import json

from wmtm.attention import AttentionValue
from wmtm.item import WMTMItem
from wmtm.journal import PettaJournal
from wmtm.recall_bridge import RecallBridge, parse_journal
from wmtm.store import WMTMStore
from wmtm.writeback import WritebackManager, format_derived_metta, format_enrichment_metta

PROPOSED_W = 0.1          # the weight proposed in the report; max term = 0.1 * cap 8 = 0.8


def _cl(cid, note, extra=""):
    return [f";;; BEGIN MemoryCluster {cid}", f"(MemoryCluster {cid})", f"(ClusterType {cid} Episode)",
            f"(Contains {cid} ev-{cid})", f'(EventNote ev-{cid} "{note}")'] + ([extra] if extra else []) + \
           [f";;; END MemoryCluster {cid}"]


def _bridge(rows):
    lines = []
    for r in rows:
        lines += _cl(*r)
    return RecallBridge(parse_journal(lines))


def _ids(b, q, **kw):
    return [c.cluster_id for c in b.recall(q, WMTMStore(capacity=10), top_k=10, **kw)]


def test_identical_keyword_scores_lti_breaks_tie_only_with_weight():
    b = _bridge([("c-a", "zebra harness report"), ("c-b", "zebra harness report", "(WMTMLTI c-b 5)"),
                 ("c-x", "unrelated filler text")])
    assert [c.lti for c in b._clusters] == [0.0, 5.0, 0.0]
    base = b.recall("zebra harness", WMTMStore(capacity=10), top_k=10)
    assert [c.cluster_id for c in base] == ["c-a", "c-b"] and base[0].score == base[1].score
    assert _ids(b, "zebra harness", lti_weight=0.0) == ["c-a", "c-b"]
    assert _ids(b, "zebra harness", lti_weight=PROPOSED_W) == ["c-b", "c-a"]


def test_weight_zero_scores_identical_to_no_argument():
    b = _bridge([("c-a", "alpha beta gamma", "(WMTMLTI c-a 1e8)"), ("c-b", "alpha delta"), ("c-c", "beta")])
    a = [(c.cluster_id, c.score) for c in b.recall("alpha beta", WMTMStore(capacity=10), top_k=10)]
    z = [(c.cluster_id, c.score) for c in b.recall("alpha beta", WMTMStore(capacity=10), top_k=10, lti_weight=0)]
    n = [(c.cluster_id, c.score) for c in b.recall("alpha beta", WMTMStore(capacity=10), top_k=10, lti_weight=-1)]
    assert a == z == n


def test_irrelevant_huge_lti_never_recalled():
    b = _bridge([("c-rel", "quarterly budget review"), ("c-irr", "picnic weather", "(WMTMLTI c-irr 1e12)")])
    assert _ids(b, "budget review", lti_weight=PROPOSED_W) == ["c-rel"]
    assert _ids(b, "budget review", lti_weight=100.0) == ["c-rel"]       # score 0 never gets the term


def test_weak_match_huge_lti_does_not_beat_relevant_at_default_cap():
    # c-weak shares one common token ("the" is not stripped here: "report"), c-rel matches every query term.
    rows = [("c-rel", "migration plan for the archive server"),
            ("c-weak", "weekly plan", "(WMTMLTI c-weak 1e12)")] + [(f"c-f{i}", f"plan filler {i}") for i in range(20)]
    b = _bridge(rows)
    got = _ids(b, "archive server migration plan", lti_weight=PROPOSED_W)
    assert got.index("c-rel") < got.index("c-weak")
    assert RecallBridge.lti_term(1e12, PROPOSED_W, 8.0) == PROPOSED_W * 8.0      # capped


def test_lti_term_bounds_and_bad_input():
    t = RecallBridge.lti_term
    assert t(0, 1, 8) == 0 and t(5, 0, 8) == 0 and t(-3, 1, 8) == 0 and t("x", 1, 8) == 0
    assert t(float("nan"), 1, 8) == 0 and t(5, float("inf"), 8) == 0
    assert abs(t(9, 1, 8) - 1.0) < 1e-12 and t(1e30, 2, 8) == 16


def test_old_journal_without_field_parses_unchanged():
    lines = _cl("c-old", "plain old note")
    (c,) = parse_journal(lines)
    assert c.lti == 0.0 and c.lti_for == {}
    for bad in ("(WMTMLTI c-old -4)", "(WMTMLTI c-old nan)", "(WMTMLTI c-old inf)", "(WMTMLTI c-old 1e9999)"):
        (c,) = parse_journal(_cl("c-old", "plain old note", bad))
        assert c.lti == 0.0
        assert RecallBridge([c])._clusters[0].lti == 0.0


def _item(src, lti, **kw):
    return WMTMItem(id="i1", content="note text", source_type=src, attention=AttentionValue(sti=1.0, lti=lti),
                    utility=9.0, age=50, **kw)


def test_writeback_format_unchanged_when_off_and_line_when_on():
    e = _item("recalled", 7.5, origin_cluster="ep-note-x")
    d = _item("derived", 3.0, derived_from=["p"])
    assert "WMTMLTI" not in format_enrichment_metta(e) and "WMTMLTI" not in format_derived_metta(d)
    assert format_enrichment_metta(e, True).endswith("(WMTMLTI ep-note-x 7.5)")
    assert format_derived_metta(d, True).endswith("(WMTMLTI wmtm-derived-i1 3)")
    assert format_enrichment_metta(e, False) == format_enrichment_metta(e)
    assert format_enrichment_metta(_item("recalled", float("nan"), origin_cluster="o"), True).endswith("(WMTMLTI o 0)")


def test_writeback_manager_persist_flag_on_active_and_eviction_paths():
    wb = WritebackManager(min_age=1, min_utility=1.0)
    st = WMTMStore(capacity=5)
    it = st.admit("r1", "recalled note", source_type="recalled", initial_sti=2.0)
    it.origin_cluster, it.utility, it.age = "ep-note-o", 5.0, 40
    it.attention.lti = 12.0
    assert "WMTMLTI" not in wb.select_candidates(st)[0].metta_content
    wb.persist_lti = True
    assert "(WMTMLTI ep-note-o 12)" in wb.select_candidates(st)[0].metta_content
    ecfg = {"writeback_min_age": 1, "writeback_min_utility": 1.0, "promotion_min_age": 1, "promotion_min_utility": 1.0}
    assert "(WMTMLTI ep-note-o 12)" in wb.select_evicted(it, ecfg).metta_content


def test_round_trip_through_journal_append_credits_origin(tmp_path):
    j = PettaJournal(tmp_path)
    jp = j.path
    jp.write_text("\n".join(_cl("ep-note-o", "origin note about turbines") + _cl("ep-note-p", "other turbines")) + "\n")
    e = _item("recalled", 40.0, origin_cluster="ep-note-o")
    assert j.append(format_enrichment_metta(e, True))["ok"]
    d = _item("derived", 9.0)
    assert j.append(format_derived_metta(d, True))["ok"]
    cl = parse_journal(jp.read_text().splitlines())
    b = RecallBridge(cl)
    by = {c.id: c for c in b._clusters}
    assert by["ep-note-o"].lti == 40.0 and by["ep-note-p"].lti == 0.0
    holder = [c for c in b._clusters if "wmtm-derived-i1" in c.lti_for]
    assert len(holder) == 1 and holder[0].lti == 9.0      # target not a parsed cluster: the holding cluster


def test_api_kwargs_default_off():
    from wmtm.api import _recall_lti_kw
    from wmtm.runtime_config import SPEC
    assert SPEC["recall_lti_weight"][2] == 0.0 and SPEC["writeback_lti"][2] is False
    assert _recall_lti_kw({}) == {} and _recall_lti_kw({"recall_lti_weight": 0}) == {}
    assert _recall_lti_kw({"recall_lti_weight": "x"}) == {}
    assert _recall_lti_kw({"recall_lti_weight": 0.1}) == {"lti_weight": 0.1, "lti_cap": 8.0}
    assert _recall_lti_kw({"recall_lti_weight": 0.1, "recall_lti_cap": -1}) == {"lti_weight": 0.1, "lti_cap": 8.0}


def test_enrichment_without_origin_credits_item_id_cluster(tmp_path):
    """Live recalled items have id = journal cluster id and no origin_cluster: credit that cluster."""
    j = PettaJournal(tmp_path)
    j.path.write_text("\n".join(_cl("ep-note-live", "live origin note")) + "\n")
    it = WMTMItem(id="ep-note-live", content="live origin note", source_type="recalled",
                  attention=AttentionValue(sti=1.0, lti=2.5e29), utility=9.0, age=50)
    assert format_enrichment_metta(it, True).endswith("(WMTMLTI ep-note-live 2.5e+29)")
    assert j.append(format_enrichment_metta(it, True))["ok"]
    by = {c.id: c for c in RecallBridge(parse_journal(j.path.read_text().splitlines()))._clusters}
    assert by["ep-note-live"].lti == 2.5e29
