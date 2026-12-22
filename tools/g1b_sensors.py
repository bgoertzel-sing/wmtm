"""G1b: the ONE allowed sensor redesign (t-2026-12-22-omega-collapse-g1b-sensor-redesign).

Fixed and committed before any R replay with these sensors. Constants are chosen only by CALIBRATION_RULE on the
D2g runs. They are never fitted on R.
Change from G1 (g1_sensors.py): novelty, relatedness, uptake and closure are event rates over items admitted in the
agent's own last K cycles, not shares of total STI. Uptake is event-based: it no longer reads STI gains. Two items link
when the Jaccard overlap of their RecallBridge token sets is >= THETA (normalisation). G1 linked on any shared token,
which saturated the sensors. Coverage is unchanged from G1. The meaning of each need is kept:
- novelty: 1 - share of items admitted in the last K cycles that link to no older resident item.
- relatedness: 1 - share of the agent's own items admitted in the last K cycles that link to an item in the top-STI set.
- uptake: 1 - share of the agent's own items admitted in the last K cycles that a later other-speaker item links to.
- closure: share of open items (questions, objections) admitted in the last K cycles that no later other-speaker item links to.
Empty denominators keep G1's conventions: novelty, relatedness and uptake return 1.0; closure returns 0.0.
"""
from __future__ import annotations

import importlib.util as _ilu
import sys
from pathlib import Path

if "g1_sensors" in sys.modules:
    g1 = sys.modules["g1_sensors"]
else:
    _spec = _ilu.spec_from_file_location("g1_sensors", Path(__file__).resolve().parent / "g1_sensors.py")
    g1 = _ilu.module_from_spec(_spec); sys.modules["g1_sensors"] = g1; _spec.loader.exec_module(g1)

Snap = g1.Snap
TOP_FRAC = g1.TOP_FRAC
NEEDS = ["novelty", "relatedness", "uptake", "closure", "coverage"]

# Pre-registered grid (committed before calibration) and calibration rule.
GRID_K = [1, 2, 3, 5, 8, 13]
GRID_THETA = [0.02, 0.03, 0.05, 0.10, 0.15, 0.20, 0.30]
CALIBRATION_RULE = ("Per sensor (novelty, relatedness, uptake, closure) separately: over all before/after reads of the "
                    "D2g runs only, compute the mean deficit for each (K, THETA) in GRID_K x GRID_THETA; choose the "
                    "pair whose mean is closest to 0.5; ties go to the smaller K, then the smaller THETA. It passes if "
                    "that mean lies in (0.2, 0.8); otherwise report the sensor as not calibratable. Coverage is not "
                    "recalibrated.")
# Filled from the D2g calibration (g1b_calibrate.py) and committed before any R replay.
CONST = {"novelty": (13, 0.10), "relatedness": (5, 0.02), "uptake": (13, 0.02), "closure": (13, 0.30)}  # from D2g_s0+D2g_s1, calib_final.json


def link(a: Snap, b: Snap, theta: float) -> bool:
    if not a.toks or not b.toks:
        return False
    return len(a.toks & b.toks) / len(a.toks | b.toks) >= theta


def _recent(items, cycle, k, agent=None):
    return [i for i in items if cycle - i.admit_cycle < k and (agent is None or (i.speaker == agent and i.rnd is not None))]


def _answered(i, items, theta):
    return any(o.rnd is not None and i.rnd is not None and o.rnd > i.rnd and o.speaker != i.speaker and link(o, i, theta)
               for o in items)


def novelty(items, cycle, k, theta):
    new = _recent(items, cycle, k)
    if not new:
        return 1.0
    fresh = sum(1 for i in new if not any(o.admit_cycle < i.admit_cycle and link(i, o, theta) for o in items))
    return g1._clip(1 - fresh / len(new))


def relatedness(items, agent, cycle, k, theta):
    own = _recent(items, cycle, k, agent)
    if not own:
        return 1.0
    n = max(1, int(len(items) * TOP_FRAC))
    top = sorted(items, key=lambda i: -i.sti)[:n]
    linked = sum(1 for a in own if any(t.iid != a.iid and link(a, t, theta) for t in top))
    return g1._clip(1 - linked / len(own))


def uptake(items, agent, cycle, k, theta):
    own = _recent(items, cycle, k, agent)
    if not own:
        return 1.0
    return g1._clip(1 - sum(1 for a in own if _answered(a, items, theta)) / len(own))


def closure(items, cycle, k, theta):
    op = [i for i in _recent(items, cycle, k) if i.rnd is not None and g1.open_atoms(i.text)]
    if not op:
        return 0.0
    return g1._clip(sum(1 for i in op if not _answered(i, items, theta)) / len(op))


def all_needs(items, agent, cycle, const=None):
    c = const or CONST
    return {"novelty": novelty(items, cycle, *c["novelty"]),
            "relatedness": relatedness(items, agent, cycle, *c["relatedness"]),
            "uptake": uptake(items, agent, cycle, *c["uptake"]),
            "closure": closure(items, cycle, *c["closure"]),
            "coverage": g1.coverage(items)}
