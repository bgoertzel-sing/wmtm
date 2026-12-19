"""WP1.  Counting by conversation (document A.8), with the stretch (one day) as the unit.

Applies the A.8 formula only, through truth.effective:
    n_eff = p(1-p) / (p(1-p)/n + tau^2/G),  tau^2 = var(per-unit rates, ddof=1) - mean(p(1-p)/n_j), floored at 0.
Same computation as by_conversation() in experiments/e2_time.py; kept here so that WP1 does not wait for the
by-conversation mode of e1_one_change.py (t-2026-12-18-selfpln-wp2-round2).
"""
import numpy as np
from . import truth as tv


def by_unit(groups):
    """groups: one boolean array per unit (stretch).  -> (k_eff, n_eff), to be entered as (Counted k_eff n_eff)."""
    groups = [np.asarray(g, dtype=float) for g in groups if np.size(g)]
    if not groups: return 0., 0.
    p = np.concatenate(groups).mean(); sizes = np.array([g.size for g in groups]); rates = np.array([g.mean() for g in groups])
    if len(groups) < 2: return round(p * sizes.sum(), 3), round(float(sizes.sum()), 3)
    between = max(0., rates.var(ddof=1) - np.mean(p * (1 - p) / sizes))**.5
    n = tv.effective(sizes.sum(), len(groups), between, p)
    return round(p * n, 3), round(n, 3)


def both_ways(cases, unit):
    """cases: boolean outcomes; unit: the stretch of each case.  -> dict with the script's count and the by-stretch count."""
    cases, unit = np.asarray(cases, dtype=bool), np.asarray(unit)
    k, n = by_unit([cases[unit == u] for u in sorted(set(unit.tolist()))])
    return {'as_counted': (int(cases.sum()), int(cases.size)), 'by_stretch': (k, n)}
