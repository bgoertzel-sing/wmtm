"""t-2026-12-12-wmtm-e07-v3: E-07 v3 window fix (notes with no statements not counted), flags off; idea from Khellar Crawford's Parser Clerk (E-07)."""
from dataclasses import dataclass

from wmtm import corrections_v2 as C2, corrections_v3 as C3, runtime_config as rc


@dataclass(frozen=True)
class Cl:
    id: str
    event_note: str


def _run(mod, notes):
    return mod.apply([Cl(i, t) for i, t in notes])


def test_v3_flag_default_off():
    assert rc.SPEC["statement_corrections_v3"][2] is False


def test_v3_window_skips_empty_notes():
    notes = [("ep-1", "The blip count is at 30.")] + [("ep-e%d" % i, "") for i in range(4)] + \
            [("ep-2", "Correction: the blip count is at 31, not 30.")]
    _, l2 = _run(C2, notes)
    _, l3 = _run(C3, notes)
    assert l2 == []                                   # v2: empty notes count in WINDOW
    assert [r["cluster"] for r in l3 if r["reason"] == C3.REASON] == ["ep-1"]


def test_v3_window_still_counts_notes_with_statements():
    notes = [("ep-0", "The blip count is at 30.")] + [("ep-%d" % i, "Nothing here.") for i in range(1, 4)] + \
            [("ep-9", "Correction: the blip count is at 31, not 30.")]
    _, log = _run(C3, notes)
    assert log == []


def test_v3_matches_v2_without_empty_notes():
    notes = [("a", "The blip count is at 30."), ("b", "Actually, make that 37."),
             ("c", "Zq9=4 is at 43/90, 0 blue."), ("d", "Correction: Zq9=4 is at 44/90, not 43/90.")]
    o2, l2 = _run(C2, notes)
    o3, l3 = _run(C3, notes)
    assert [(c.id, c.event_note) for c in o2] == [(c.id, c.event_note) for c in o3]
    assert [(r["cluster"], r["by_cluster"]) for r in l2] == [(r["cluster"], r["by_cluster"]) for r in l3]


def test_v3_series_rule_same_shape():
    from wmtm import supersession as S
    notes = [("n1", "Qv7=2 is at 5/64 cells, 0 red tiles."), ("n2", "Qv7=2 is at 22/64, 0 red tiles."),
             ("c1", "Correction: Qv7=2 is at 23/64, not 22/64."), ("x1", "Qv7=2 is at 19/64, 0 red tiles.")]
    cl = [Cl(i, t) for i, t in notes]
    _, l_old = S.apply(cl)
    _, l_new = S.apply(cl, series_v3=True)
    assert any(r["reason"] == "skipped-series" and r["by_cluster"] == "x1" for r in l_old)   # v2both unchanged
    assert [(r["cluster"], r["by_cluster"]) for r in l_new if r["reason"] == S.REASON][-1] == ("c1", "x1")


def test_v3_series_rule_still_skips_real_series():
    from wmtm import supersession as S
    cl = [Cl("r%d" % i, "The load is at %d/90." % v) for i, v in enumerate((10, 20, 30, 40))]
    _, log = S.apply(cl, series_v3=True)
    assert any(r["reason"] == "skipped-series" for r in log)
