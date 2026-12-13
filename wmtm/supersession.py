"""M-04 value supersession (t-2026-12-12-wmtm-m04-e07-v2), off unless the runtime flag value_supersession is on.

Idea from Khellar Crawford's Parser Clerk (M-04); built from scratch here (no Clerk code).

M-04 (contradiction.py) needs opposite polarity; real corrections change a value instead.  Here a newer statement
(journal order, journal notes only; writeback clusters are skipped) with the same subject and the same functional slot
and a different value retires the older one, with a log row (ids and hashes only).

Functional slots (one value per subject at a time, so a newer value replaces the older):
  date, time   - a point in time of one event ("the restart was at 01:33")
  count        - one quantity of one thing at one moment ("the passed count is 1724")
  status       - one state of one task/process ("the task is blocked")
  name         - one identifier bound to one role ("the widget pid is 4242")
Free-text values have no slot and are never superseded (a different free text is more often a different fact).
The subject key is the normalised subject (determiners dropped) and must match exactly; the value shape (digit runs
collapsed) must match too, so "4" does not supersede "44/90".  No model calls.  Never raises.
"""
from __future__ import annotations

import re
from dataclasses import replace

from .corrections_v2 import split_value, slot, shape, shash, is_writeback, cue, _n

REASON = "value-superseded"
SERIES_MAX = 2      # a key with more distinct values than this so far is a series of readings; it is never superseded
_LEAD = re.compile(r"^(?:(?:[A-Z][a-z]{2}\d{1,2}|\d{1,2}:\d{2}(?::\d{2})?Z?|[A-Z][a-z]{2} \d{1,2})[:,]?\s+(?:[-\u2014]\s+)?)+")
_COPULA = re.compile(r"\s(?:is|are|was|were|will be)\s", re.I)
SLOTS = ("date", "time", "count", "status", "name")
_DROP = {"the", "a", "an", "my", "our", "your", "this", "that", "its"}


def subject_key(subj):
    w = [t for t in re.findall(r"[a-z0-9_=./#-]+", _n(subj)) if t not in _DROP]
    return " ".join(w)


def key_value(text):
    """-> (subject_key, value, slot) or None."""
    c = cue(text)
    if c is not None and c["kind"] == "short":
        return None
    body = c["body"] if c is not None else text
    body = _LEAD.sub("", str(body or "").strip())       # a leading journal time stamp is not the statement's value
    if not _COPULA.search(" " + _n(body)):
        return None                                      # need "<subject> <is|was|...> <value>"; no leading-value guess
    subj, val = split_value(body)
    if not val or not subj:
        return None
    sl = slot(val)
    if sl not in SLOTS:
        return None
    k = subject_key(subj)
    return (k, _n(val), sl) if k else None


def apply(clusters, series_v3=False):
    try:
        return _apply(clusters, series_v3)
    except Exception:
        return clusters, []


def _apply(clusters, series_v3=False):
    from .semparse_sentence import sentences
    sents, log, latest = [], [], {}            # latest: (subject_key, slot) -> (ci, si, value)
    seen_vals = {}                             # (subject_key, slot) -> distinct values seen so far (journal order)
    retracted = {}                             # (subject_key, slot) -> values an explicit correction said were wrong
    for ci, cl in enumerate(clusters):
        ss = [[s, True] for s in sentences(cl.event_note)] if cl.event_note else []
        sents.append(ss)
        if is_writeback(cl.id):
            continue
        for si, rec in enumerate(ss):
            kv = key_value(rec[0])
            if kv is None:
                continue
            k, val, sl = kv
            c = cue(rec[0])
            if c is not None and c.get("old"):
                retracted.setdefault((k, sl), set()).add(c["old"].strip(" ~."))
            if val.strip(" ~.") in retracted.get((k, sl), ()):
                log.append({"cluster": cl.id, "stmt": si, "hash": shash(rec[0]), "by_cluster": None, "by_stmt": None,
                            "slot": sl, "reason": "skipped-retracted-value"})
                continue                           # restating a value a correction retracted never wins
            prev = latest.get((k, sl))
            nvals = seen_vals.setdefault((k, sl), set())
            nvals.add(val)
            if series_v3:   # E-07 v3 (X03): only same-shape values count, and values a correction retracted do not
                _ret = retracted.get((k, sl), ())
                nvals = {v for v in nvals if shape(v) == shape(val) and v.strip(" ~.") not in _ret}
            explicit = c is not None and c.get("kind") == "label"   # an explicit correction is never "just a reading"
            if len(nvals) > SERIES_MAX and not explicit:   # a running reading (load, receipts, ...): history, not a correction
                if prev is not None and prev[2] != val:
                    log.append({"cluster": clusters[prev[0]].id, "stmt": prev[1], "hash": shash(sents[prev[0]][prev[1]][0]),
                                "by_cluster": cl.id, "by_stmt": si, "slot": sl, "reason": "skipped-series"})
                latest[(k, sl)] = (ci, si, val)
                continue
            if prev is not None and prev[2] != val and shape(prev[2]) == shape(val) and sents[prev[0]][prev[1]][1]:
                sents[prev[0]][prev[1]][1] = False
                log.append({"cluster": clusters[prev[0]].id, "stmt": prev[1], "hash": shash(sents[prev[0]][prev[1]][0]),
                            "by_cluster": cl.id, "by_stmt": si, "slot": sl, "reason": REASON})
            latest[(k, sl)] = (ci, si, val)
    out = []
    for cl, ss in zip(clusters, sents):
        orig = sentences(cl.event_note) if cl.event_note else []
        now = [s for s, alive in ss if alive]
        if now == orig:
            out.append(cl)
        elif now:
            out.append(replace(cl, event_note=" ".join(now)))
    return out, log
