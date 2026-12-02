"""E-07 (IMPROVEMENTS; S2 with M-04): statement-level corrections, newer supersedes older.

Idea from Khellar Crawford's Parser Clerk; built from scratch here (no Clerk code).

Journal notes are split into statements (semparse_sentence.sentences).  A statement with a narrow, deterministic
shape "<the|my|our|...> <subject> <is|are|was|were|will be> <on|at|in|by|until|from> <value>" has the key
(subject, preposition) and a value.  A later statement (journal order) with the same key and a different value of the
same kind supersedes the earlier one only when it is in the same note or the next note and the value is a date, time
or number (a restatement far away, or of a free-text value, is more likely a different fact under a coarse key).  A short correction "make that <value>" (also
after "no,", "sorry,", "actually,") corrects the latest earlier keyed statement of the same value kind in the same
note or the note just before; it is rewritten as the full corrected statement, so the new value can be parsed and
proved.  Superseded statements are removed from the note text before recall: they are never recalled, never shown and
never parsed as evidence.  A note left with no statement is dropped.  No model calls.  Off unless the runtime flag
statement_corrections is on.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import replace

REASON = "superseded-by-correction"
WINDOW = 1                                   # same note or the note just before (journal order)
RESTATE_KINDS = ("date", "time", "number")    # a plain restatement supersedes only these value kinds


def _orig_text(cl, si):
    from .semparse_sentence import sentences
    ss = sentences(cl.event_note) if cl.event_note else []
    return ss[si] if si < len(ss) else None

_DET = r"(?:the|my|our|your|his|her|their|this|that)"
_STMT = re.compile(r"^(?P<subj>" + _DET + r"\s+[a-z][a-z0-9' -]{0,40}?)\s+(?P<verb>is|are|was|were|will be)\s+"
                   r"(?P<prep>on|at|in|by|until|from)\s+(?P<val>[^,;:]{1,40}?)\s*[.!]?$", re.I)
_CORR = re.compile(r"^(?:(?:no|sorry|oops|actually|wait)[,!]?\s+)*make (?:that|it)\s+(?P<val>[^,;:]{1,40}?)\s*[.!]?$",
                   re.I)
_ORD = re.compile(r"^(?:the\s+)?\d{1,2}(?:st|nd|rd|th)$|^(?:mon|tues|wednes|thurs|fri|satur|sun)day$|"
                  r"^\d{4}-\d{2}-\d{2}$", re.I)
_TIME = re.compile(r"^\d{1,2}(?::\d{2})?\s*(?:am|pm)$|^\d{1,2}:\d{2}$|^noon$|^midnight$", re.I)
_NUM = re.compile(r"^\d+(?:\.\d+)?$")


def _n(s):
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def kind(val):
    v = _n(val)
    if _ORD.match(v):
        return "date"
    if _TIME.match(v):
        return "time"
    if _NUM.match(v):
        return "number"
    return "other"


def statement(text):
    """-> (key, value, match) or None."""
    m = _STMT.match(str(text or "").strip())
    if not m:
        return None
    return (_n(m.group("subj")), _n(m.group("prep"))), _n(m.group("val")), m


def correction_value(text):
    m = _CORR.match(str(text or "").strip())
    return _n(m.group("val")) if m else None


def shash(text):
    return hashlib.sha256(_n(text).encode()).hexdigest()[:12]


def apply(clusters):
    """-> (clusters, log).  clusters: parse_journal output (journal order).  Rewrites event_note of clusters with a
    superseded / rewritten statement; drops clusters left empty.  log: [{cluster, stmt, hash, by_cluster, by_stmt,
    reason}] (ids and hashes only).  Never raises (returns the input unchanged on error)."""
    try:
        return _apply(clusters)
    except Exception:
        return clusters, []


def _apply(clusters):
    from .semparse_sentence import sentences
    sents = []                    # per cluster: list of [text, alive]
    latest = {}                   # key -> (ci, si, value, kind)
    order = []                    # keyed statements in journal order: (ci, si, key, value, kind)
    log = []
    for ci, cl in enumerate(clusters):
        ss = [[s, True] for s in sentences(cl.event_note)] if cl.event_note else []
        sents.append(ss)
        for si, rec in enumerate(ss):
            st = statement(rec[0])
            if st is None:
                cv = correction_value(rec[0])
                if cv is None:
                    continue
                ck = kind(cv)
                tgt = None
                for (oci, osi, okey, oval, okind) in reversed(order):
                    if oci < ci - 1:
                        break
                    if okind == ck and sents[oci][osi][1]:
                        tgt = (oci, osi, okey, oval, okind)
                        break
                if tgt is None or tgt[3] == cv:
                    continue
                _, _, m = statement(sents[tgt[0]][tgt[1]][0])
                rec[0] = "%s %s %s %s." % (m.group("subj"), m.group("verb"), m.group("prep"), cv)
                st = statement(rec[0])
            key, val, _m = st
            k = kind(val)
            prev = latest.get(key)
            explicit = correction_value(sents[ci][si][0]) is not None or rec[0] != _orig_text(cl, si)
            if (prev is not None and prev[3] == k and prev[2] != val and sents[prev[0]][prev[1]][1]
                    and prev[0] >= ci - WINDOW and (explicit or k in RESTATE_KINDS)):
                sents[prev[0]][prev[1]][1] = False
                log.append({"cluster": clusters[prev[0]].id, "stmt": prev[1], "hash": shash(sents[prev[0]][prev[1]][0]),
                            "by_cluster": cl.id, "by_stmt": si, "reason": REASON})
            latest[key] = (ci, si, val, k)
            order.append((ci, si, key, val, k))
    out = []
    for cl, ss in zip(clusters, sents):
        orig = sentences(cl.event_note) if cl.event_note else []
        now = [s for s, alive in ss if alive]
        if now == orig:
            out.append(cl)
        elif now:
            out.append(replace(cl, event_note=" ".join(now)))
    return out, log
