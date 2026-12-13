"""E-07 v3 (t-2026-12-12-wmtm-e07-v3): v2 plus window fix (notes with no statements are not counted in WINDOW).

Based on E-07 v2 (t-2026-12-12-wmtm-m04-e07-v2): statement corrections in the cue forms seen in the real journal.

Idea from Khellar Crawford's Parser Clerk (E-07); built from scratch here (no Clerk code).

Off unless the runtime flag statement_corrections_v3 is on (statement_corrections keeps the v1 path).

Cue forms (unchanged from v2: derived from the fit split of the 41 real cue sentences; v3 adds no cue forms and the held-out third is not used for fitting):
  * a correction label: "Correction:", "CORRECTION:", "LTM-NNN correction:", "LTM correction:", optionally after a
    time stamp ("HH:MMZ", "MonD HH:MM") -- the rest is the correcting statement;
  * the old value given inline: "<stmt>, not <old>", "<stmt> (not <old>)", "was <old>" at the end;
  * the v1 short form "(no|sorry|actually...) make that <value>".
A correcting statement corrects the latest earlier statement that is alive, in the same note or the previous
non-writeback note (writeback / consolidation clusters in between are skipped, WINDOW counts journal notes only),
and that shares subject and slot with it: the same subject (content words before the value) and the same slot
(value kind: date, time, count, status, name).  If the old value is given, the target must contain it.  A bare
"make that <v>" has no subject of its own: it takes the subject of the latest keyed statement in the same note
or the previous journal note, and only if that statement is alive and of the same slot.  The corrected
statement is removed from the note before recall (as in v1).  No model calls.  Never raises.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import replace

REASON = "superseded-by-correction-v3"
WINDOW = 2                       # journal notes back (writeback clusters not counted); subject+slot(+shape) guard pairing
WRITEBACK_PREFIXES = ("wmtm-derived-", "wmtm-enrich-", "promo-", "meta-promo", "fact-evlink")

_STAMP = r"(?:(?:[A-Z][a-z]{2}\d{1,2}|\d{1,2}:\d{2}Z?|[A-Z][a-z]{2} \d{1,2})[:,]?\s+(?:[-\u2014]\s+)?)*"
_LABEL = re.compile(r"^" + _STAMP + r"(?:LTM(?:-\d+)?\s+)?(?:correction|convention correction)\s*[:\u2014-]\s*(?P<body>.+)$", re.I)
_NOTCL = re.compile(r"^(?P<stmt>.*?)(?:,\s*not\s+|\s*\(not\s+)(?P<old>[^,;()]{1,40}?)\)?\s*[.!]?$", re.I)
_SHORT = re.compile(r"^(?:(?:no|sorry|oops|actually|wait)[,!]?\s+)*make (?:that|it)\s+(?P<val>[^,;]{1,40}?)\s*[.!]?$", re.I)
_VERB = re.compile(r"\s(?:is|are|was|were|will be|had|has|have)\s+(?:(?:at|on|in|by|until|from|as|now|only|still)\s+)*", re.I)

_DATE = re.compile(r"^(?:\d{4}-\d{2}-\d{2}|(?:mon|tues|wednes|thurs|fri|satur|sun)day|\d{1,2}(?:st|nd|rd|th))$|"
                   r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}\b|\bon (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", re.I)
_TIME = re.compile(r"^~?\d{1,2}:\d{2}(?::\d{2})?(?:z| ?[ap]m)?$|^~?\d{1,2} ?[ap]m$|^noon$|^midnight$", re.I)
_COUNT = re.compile(r"^(?:only\s+)?~?\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)*(?:\s*(?:of \d+|gb|mb|kb|s|ms|min|%|x))?(?:\s+\w+)?$", re.I)
_STATUS = re.compile(r"^(?:not\s+)?(?:blocked|done|in progress|running|alive|stopped|crashed|closed|open|failed|passed|"
                     r"queued|launched|complete|completed|pending|skipped)$", re.I)
_NAME = re.compile(r"^(?:pid\s+)?\d{4,}$|^[\w./-]+\.(?:py|sh|json|md)$|^pid\s+\S+$|->", re.I)
_STOP = {"the", "a", "an", "my", "our", "your", "this", "that", "its", "of", "for", "to", "in", "on", "at", "and",
         "only", "real", "first", "correction", "s"}


def _n(s):
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def slot(val):
    """Functional slot of a value: date | time | count | status | name | None (free text: never matched)."""
    v = _n(val).strip(" .")
    if not v:
        return None
    if _TIME.match(v):
        return "time"
    if _DATE.search(v) or re.search(r"\d{1,2}:\d{2} on ", v):
        return "date"
    if _STATUS.match(v):
        return "status"
    if _NAME.search(v):
        return "name"
    if _COUNT.match(v):
        return "count"
    return None


def shape(val):
    """Value shape: digit runs -> 9, so 4 and 5 match but 4 and 44/90 do not."""
    return re.sub(r"9+", "9", re.sub(r"\d", "9", _n(val).strip(" .~")))


def _words(s):
    return {w for w in re.findall(r"[a-z][a-z0-9_=.-]*", _n(s)) if w not in _STOP and len(w) > 1}


def cue(text):
    """-> dict(kind='label'|'short', body, old, new) or None.  body: the correcting statement (label form)."""
    t = str(text or "").strip()
    m = _SHORT.match(t)
    if m:
        return {"kind": "short", "body": None, "old": None, "new": _n(m.group("val"))}
    m = _LABEL.match(t)
    if not m:
        return None
    body = m.group("body").strip()
    old = None
    mn = _NOTCL.match(body)
    if mn:
        body, old = mn.group("stmt").strip(), _n(mn.group("old"))
    subj, new = split_value(body)
    return {"kind": "label", "body": body, "old": old, "new": new, "subj": subj}


def split_value(stmt):
    """'Qk7=2 is at 44/90' -> ('qk7=2', '44/90'); value = text after the first copula/have-verb (to , or ;)."""
    s = _n(stmt).rstrip(" .!")
    m = _VERB.search(" " + s)
    if m:
        subj, val = s[:m.start()].strip(), s[m.end() - 1:].strip()
    else:
        toks = s.split(" ")                     # "7/19 widgets differ": leading value
        if toks and slot(toks[0]):
            return " ".join(toks[1:]), toks[0]
        return s, None
    val = re.split(r"[,;(]", val)[0].strip()
    return subj, val


_GENERIC = {"count", "number", "value", "time", "status", "eta", "total", "progress", "rate", "id", "pid", "name",
            "date", "is", "are", "was", "were", "at", "not"}    # slot words: shared alone they do not make one subject


def same_subject(a, b):
    wa, wb = _words(a) - _GENERIC, _words(b) - _GENERIC
    if not wa or not wb:
        return False
    return len(wa & wb) >= max(1, (min(len(wa), len(wb)) + 1) // 2)


def _contains(text, val):
    v = _n(val).strip(" .~")
    return bool(v) and re.search(r"(?<![\w/.])~?" + re.escape(v) + r"(?![\w/])", _n(text)) is not None


def is_writeback(cid):
    return str(cid or "").startswith(WRITEBACK_PREFIXES)


def shash(text):
    return hashlib.sha256(_n(text).encode()).hexdigest()[:12]


def apply(clusters):
    """-> (clusters, log); log rows: ids and hashes only.  Never raises."""
    try:
        return _apply(clusters)
    except Exception:
        return clusters, []


def _apply(clusters):
    from .semparse_sentence import sentences
    sents, log, jpos = [], [], []          # jpos: journal-note index per cluster (writeback clusters: None)
    keyed = []                             # (ci, si, subj, val, slot) in journal order
    allst = []                             # every journal-note statement (ci, si) in journal order
    jn = -1
    for ci, cl in enumerate(clusters):
        ss = [[s, True] for s in sentences(cl.event_note)] if cl.event_note else []
        sents.append(ss)
        if is_writeback(cl.id) or not ss:   # v3: a note with no statements is skipped like writeback (window fix)
            jpos.append(None)
            continue
        jn += 1
        jpos.append(jn)
        for si, rec in enumerate(ss):
            c = cue(rec[0])
            tgt = None
            if c is not None and c["kind"] == "label" and c["old"] is not None:
                ns = slot(c["new"]) or slot(c["old"])
                for (oci, osi) in reversed(allst):
                    if jpos[oci] < jn - WINDOW:
                        break
                    t = sents[oci][osi][0]
                    if not sents[oci][osi][1] or cue(t) is not None:
                        continue
                    if ns is not None and _contains(t, c["old"]) and not _contains(t, c["new"]) \
                            and same_subject(t, c["subj"]):
                        tgt = (oci, osi)
                        break
            elif c is not None:
                for (oci, osi, osubj, oval, oslot) in reversed(keyed):
                    if jpos[oci] < jn - WINDOW:
                        break
                    if not sents[oci][osi][1]:
                        continue
                    if c["kind"] == "short":
                        # the subject is the latest keyed statement's; it must be alive and of the same slot, and
                        # unambiguous: no other alive same-slot statement with a different subject in the last
                        # WINDOW+1 journal notes (else a bare "make that" could hit the wrong subject: SA28/SX26/SC28)
                        ns = slot(c["new"])
                        nsh = shape(c["new"])
                        if oslot != ns or shape(oval) != nsh or oval == c["new"]:
                            continue                       # other slot/shape: not this cue's subject, look further back
                        if True:
                            # review 1 finding 2: journal notes without a keyed value (e.g. notes the runtime
                            # appends between two seeds) must not push a rival out of view.  The rival window is the
                            # union of the last WINDOW+1 journal notes and the last WINDOW+1 notes that hold a keyed
                            # statement, so the guard no longer depends on journal layout.
                            _kc = []
                            for k in keyed:
                                if jpos[k[0]] is not None and k[0] != ci and (not _kc or _kc[-1] != k[0]):
                                    _kc.append(k[0])
                            _recent = set(_kc[-(WINDOW + 1):])
                            rivals = [k for k in keyed if jpos[k[0]] is not None
                                      and (jpos[k[0]] >= jn - WINDOW - 1 or k[0] in _recent)
                                      and sents[k[0]][k[1]][1] and k[4] == ns and shape(k[3]) == nsh   # alive, same slot, same shape (review 2 finding 1)
                                      and (k[0], k[1]) != (oci, osi) and not same_subject(k[2], osubj)
                                      and k[3].strip(" ~.") != c["new"].strip(" ~.")]   # a rival already holding the new value is no rival
                            if rivals:
                                log.append({"cluster": clusters[oci].id, "stmt": osi, "hash": shash(sents[oci][osi][0]),
                                            "by_cluster": cl.id, "by_stmt": si, "reason": "skipped-ambiguous",
                                            "rivals": sorted({clusters[k[0]].id for k in rivals})})
                            if not rivals:
                                tgt = (oci, osi)
                        break
                    ns = slot(c["new"]) or (slot(c["old"]) if c["old"] else None)
                    if ns is None or oslot != ns or not same_subject(osubj, c["subj"]):
                        continue
                    if c["old"] is not None and not _contains(sents[oci][osi][0], c["old"]):
                        continue
                    if c["old"] is None and oval == c["new"]:
                        continue
                    tgt = (oci, osi)
                    break
            if tgt is not None:                    # applies to both cue paths (label-with-old and keyed)
                sents[tgt[0]][tgt[1]][1] = False
                log.append({"cluster": clusters[tgt[0]].id, "stmt": tgt[1], "hash": shash(sents[tgt[0]][tgt[1]][0]),
                            "by_cluster": cl.id, "by_stmt": si, "reason": REASON})
                if c["kind"] == "short":
                    osubj = next(k[2] for k in keyed if (k[0], k[1]) == tgt)
                    keyed.append((ci, si, osubj, c["new"], slot(c["new"])))
                    allst.append((ci, si))
                    continue
            allst.append((ci, si))
            body = c["body"] if c is not None and c["kind"] == "label" else rec[0]
            subj, val = split_value(body)
            sl = slot(val) if val else None
            if sl is not None and subj:
                keyed.append((ci, si, subj, _n(val), sl))
    out = []
    for cl, ss in zip(clusters, sents):
        orig = sentences(cl.event_note) if cl.event_note else []
        now = [s for s, alive in ss if alive]
        if now == orig:
            out.append(cl)
        elif now:
            out.append(replace(cl, event_note=" ".join(now)))
    return out, log
