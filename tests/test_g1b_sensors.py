"""Tests for the G1b sensors (t-2026-12-22-omega-collapse-g1b-sensor-redesign): each sensor responds to its event."""
import importlib.util as u
from pathlib import Path

_s = u.spec_from_file_location("g1b_sensors", Path(__file__).resolve().parents[1] / "tools" / "g1b_sensors.py")
m = u.module_from_spec(_s); _s.loader.exec_module(m)
S = m.Snap.make
C = {"novelty": (3, 0.2), "relatedness": (3, 0.2), "uptake": (3, 0.2), "closure": (3, 0.2)}


def test_link_threshold():
    a, b = S("a", "[round 1] A: alpha beta gamma delta", 1, 1, 0), S("b", "[round 2] B: alpha zeta eta theta", 1, 1, 0)
    assert m.link(a, b, 0.1) and not m.link(a, b, 0.5)


def test_novelty_fresh_vs_repeat():
    old = S("o", "[round 1] B: river delta sediment flows", 1, 1, 0)
    fresh = S("n", "[round 5] A: comet orbit telescope night", 1, 1, 9)
    rep = S("r", "[round 5] A: river delta sediment flows", 1, 1, 9)
    assert m.novelty([old, fresh], 10, 3, 0.2) == 0.0
    assert m.novelty([old, rep], 10, 3, 0.2) == 1.0
    assert m.novelty([old], 10, 3, 0.2) == 1.0  # nothing recent


def test_relatedness_top_link():
    top = S("t", "[round 1] B: migratory birds magnetic compass", 9, 1, 0)
    own_on = S("a", "[round 4] A: birds magnetic compass sense", 1, 1, 9)
    own_off = S("b", "[round 4] A: pastry recipe butter flour", 1, 1, 9)
    assert m.relatedness([top, own_on], "A", 10, 3, 0.2) == 0.0
    assert m.relatedness([top, own_off], "A", 10, 3, 0.2) == 1.0


def test_uptake_event_based():
    own = S("a", "[round 4] A: birds use magnetic compass", 1, 1, 9)
    reply = S("b", "[round 5] B: magnetic compass birds indeed", 1, 1, 10)
    other = S("c", "[round 5] B: pastry recipe butter flour", 1, 1, 10)
    assert m.uptake([own, reply], "A", 10, 3, 0.2) == 0.0
    assert m.uptake([own, other], "A", 10, 3, 0.2) == 1.0


def test_closure_open_answered():
    q = S("q", "[round 4] A: how do birds navigate at night?", 1, 1, 9)
    ans = S("b", "[round 5] B: birds navigate at night by stars", 1, 1, 10)
    assert m.closure([q], 10, 3, 0.2) == 1.0
    assert m.closure([q, ans], 10, 3, 0.2) == 0.0
    assert m.closure([], 10, 3, 0.2) == 0.0


def test_all_needs_in_range():
    items = [S(str(i), f"[round {i}] {'AB'[i % 2]}: word{i} shared topic text?", i, 1, i) for i in range(8)]
    n = m.all_needs(items, "A", 8, C)
    assert set(n) == set(m.NEEDS) and all(0 <= v <= 1 for v in n.values())
