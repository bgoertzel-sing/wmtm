"""M-04 (S2 design part a; design s7.1d, s10 contradiction_penalty, s12.4): contradictions in WMTM.

Idea from Khellar Crawford's Parser Clerk; built from scratch here (no Clerk code).

A belief's conflict keys are its text with a leading "unlikely: " removed (normalised: lower case, single spaces)
and, for reasoner items, the provenance goal with an outer (Not ...) removed.  Two beliefs contradict when they share
a key and have opposite polarity.  Polarity is negative for "unlikely: ..." text, provenance polarity "negative" or
a (Not ...) goal; positive otherwise.  Confidence is the provenance stv confidence; items without one (recalled,
user) count as cfg["recalled_confidence"] (an ASSUMPTION, runtime flag contradiction_recalled_confidence).

Deterministic, no model calls.  Off unless the runtime flag contradiction_resolution is on.
"""
from __future__ import annotations

import re

NEG_PREFIX = "unlikely:"
REASON = "contradiction"


def settings(cfg):
    """-> dict or None (flag off / unreadable).  Never raises."""
    try:
        if not cfg or not cfg.get("contradiction_resolution"):
            return None
        pen = float(cfg.get("contradiction_penalty", 0.5))
        rc = float(cfg.get("contradiction_recalled_confidence", 0.8))
        return {"penalty": min(1.0, max(0.0, pen)), "recalled_confidence": min(1.0, max(0.0, rc))}
    except Exception:
        return None


def _norm(text):
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def _strip_not(goal):
    g = _norm(goal)
    m = re.fullmatch(r"\(not\s+(.*)\)", g)
    return (m.group(1).strip(), True) if m else (g, False)


def polarity(content, provenance=None):
    """-> "negative" | "positive"."""
    prov = provenance if isinstance(provenance, dict) else {}
    if prov.get("polarity") in ("negative", "positive"):
        return prov["polarity"]
    if _norm(content).startswith(NEG_PREFIX):
        return "negative"
    if isinstance(prov.get("goal"), str) and _strip_not(prov["goal"])[1]:
        return "negative"
    return "positive"


def keys(content, provenance=None):
    """-> set of conflict keys ("t:" text key, "g:" goal key)."""
    t = _norm(content)
    if t.startswith(NEG_PREFIX):
        t = t[len(NEG_PREFIX):].strip()
    out = {"t:" + t} if t else set()
    prov = provenance if isinstance(provenance, dict) else {}
    if isinstance(prov.get("goal"), str) and prov["goal"].strip():
        out.add("g:" + _strip_not(prov["goal"])[0])
    return out


def confidence(provenance, default):
    prov = provenance if isinstance(provenance, dict) else {}
    stv = prov.get("stv")
    try:
        return float(stv[1]) if stv is not None and len(stv) > 1 else float(default)
    except (TypeError, ValueError):
        return float(default)


def conflicts(cand, residents):
    """Residents that contradict cand (shared key, opposite polarity)."""
    prov = getattr(cand, "provenance", None)
    ck, cp = keys(cand.content, prov), polarity(cand.content, prov)
    return [it for it in residents
            if it.id != getattr(cand, "id", None) and keys(it.content, it.provenance) & ck
            and polarity(it.content, it.provenance) != cp]


def penalise(item, penalty):
    """Kept derived belief: confidence x penalty (in provenance stv; marked)."""
    prov = item.provenance if isinstance(item.provenance, dict) else None
    if prov is None or item.source_type != "derived":
        return
    stv = prov.get("stv")
    if stv is not None and len(stv) > 1:
        prov["stv"] = [stv[0], round(float(stv[1]) * penalty, 6)] + list(stv[2:])
    prov["contradiction_penalised"] = int(prov.get("contradiction_penalised") or 0) + 1
