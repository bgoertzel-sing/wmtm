"""Unit tests for tools/g1_sensors.py (G1 replay falsifier). Known-answer cases on small constructed stores."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import g1_sensors as g  # noqa: E402


def S(iid, content, sti=1.0, lti=0.0, cyc=0):
    return g.Snap.make(iid, content, sti, lti, cyc)


def test_parse_and_open_atoms():
    r, sp, tx = g.parse("[round 7] Ana: But that claim is plainly flawed here.")
    assert (r, sp) == (7, "Ana")
    assert g.open_atoms(tx) == ["But that claim is plainly flawed here."]
    assert g.open_atoms("Why does entropy rise in closed systems?")
    assert g.open_atoms("Fine.") == []


def test_novelty():
    old = S("a", "[round 1] A: entropy rises", sti=3, cyc=0)
    fresh = S("b", "[round 9] B: penguins migrate", sti=1, cyc=15)
    linked = S("c", "[round 9] B: entropy again", sti=1, cyc=15)
    assert g.novelty([old, fresh], cycle=16) == 1 - 1 / 4
    assert g.novelty([old, linked], cycle=16) == 1.0
    assert g.novelty([old, fresh], cycle=40) == 1.0   # outside the window
    assert g.novelty([], cycle=0) == 1.0


def test_relatedness():
    top = S("t", "[round 1] B: entropy thermodynamics", sti=50)
    filler = [S(f"f{i}", f"[round 1] C: filler{i}", sti=0.1) for i in range(9)]
    own_l = S("o1", "[round 2] A: entropy matters", sti=0.1)
    own_u = S("o2", "[round 3] A: penguins", sti=0.1)
    assert g.relatedness([top, own_l, own_u] + filler, "A") == 0.5
    assert g.relatedness([top] + filler, "A") == 1.0


def test_uptake():
    a1 = S("o1", "[round 2] A: x claim", sti=2.0)
    a2 = S("o2", "[round 3] A: y claim", sti=1.0)
    assert g.uptake([a1, a2], "A", {"o1": 1.0, "o2": 1.0}) == 0.5
    assert g.uptake([a1, a2], "A", {"o1": 5.0, "o2": 5.0}) == 1.0


def test_closure():
    q = S("q", "[round 1] A: Why does entropy rise here?", sti=2, cyc=0)
    other = S("x", "[round 1] B: penguins migrate", sti=2, cyc=0)
    assert g.closure([q, other], cycle=6) == 0.5
    assert g.closure([q, other], cycle=3) == 0.25
    ans = S("r", "[round 2] B: entropy rises from mixing", sti=0, cyc=1)
    assert g.closure([q, other, ans], cycle=6) == 0.0
    self_ans = S("s", "[round 2] A: entropy note", sti=0, cyc=1)
    assert g.closure([q, other, self_ans], cycle=6) == 0.5   # own reply does not close


def test_coverage_and_range():
    items = [S("a", "x", sti=5, lti=1), S("b", "y", sti=1, lti=3), S("c", "z", sti=3, lti=0)]
    assert g.coverage(items) == 0.75
    assert g.coverage([S("a", "x")]) == 0.0
    d = g.all_needs(items, "A", 3, {})
    assert set(d) == {"novelty", "relatedness", "uptake", "closure", "coverage"}
    assert all(0.0 <= v <= 1.0 for v in d.values())
