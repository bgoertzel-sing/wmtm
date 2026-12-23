"""RecallBridge: LTM -> WMTM pull mechanism.

Selects which items to pull from the LTM archive (petta-memory journal)
into the WMTM based on current task context and ECAN attention signals.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
import logging
from typing import Optional

from .store import WMTMStore

logger = logging.getLogger(__name__)

# F27: Function words carry no topical signal. Without this filter, query words
# like "how"/"is"/"the" matched long consolidation notes with high IDF (rare in
# the terse journal) and outranked the actually relevant cluster.
_STOPWORDS: frozenset[str] = frozenset("""
a an the is are was were be been being am do does did done doing have has had
how what when where why who whom which whose that this these those there here
it its of to in on at by for from with about as into onto over under up down
out off and or but not no nor so if then than too very can could should would
will shall may might must just also any all some each every our your my me we
you he she they them his her their us i let get got going go work working
""".split())


_RE_CLUSTER_BEGIN = re.compile(r";;; BEGIN MemoryCluster (\S+)")
_RE_CLUSTER_END = re.compile(r";;; END MemoryCluster (\S+)")
_RE_ABOUT = re.compile(r"\(About (\S+) (\S+)\)")
_RE_EVENT_NOTE = re.compile(r'\(EventNote (\S+) "(.*)"\)')
_RE_EVIDENCE_FOR = re.compile(r"\(EvidenceFor (\S+) (\S+)\)")
_RE_CLUSTER_TYPE = re.compile(r"\(ClusterType (\S+) (\S+)\)")
_RE_EVIDENCE_SUPPORT = re.compile(r"\(EvidenceSupportCount (\S+) (\d+)\)")
_RE_PROMOTES_FROM = re.compile(r"\(PromotesFrom (\S+) (\S+)\)")
_RE_SUPERSEDES = re.compile(r"\(Supersedes (\S+) (\S+)\)")
# F27: explicit cluster open timestamp, e.g. (ClusterOpenedAt ep-x 2026-09-25T00:00:00Z)
_RE_WMTM_LTI = re.compile(r"\(WMTMLTI (\S+) ([0-9.eE+-]+)\)")   # M-06: optional, written by writeback_lti
_RE_CLUSTER_OPENED = re.compile(r"\(ClusterOpenedAt (\S+) (\S+)\)")


_LOOP_NOISE_RE = re.compile(r"\bAUTOCYCLE\b|\bNop\.|NO ADDITIONAL USER INPUT|CONTINUE THE CURRENT USER TASK", re.I)


def _parse_iso_utc(value: str) -> float:
    """Parse an ISO-8601 UTC timestamp to Unix seconds; 0.0 if unparseable."""
    import calendar, datetime
    v = value.strip().rstrip(")")
    if v.endswith("Z"):
        v = v[:-1]
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(v, fmt)
            return float(calendar.timegm(dt.timetuple()))
        except ValueError:
            continue
    return 0.0


@dataclass
class LTMCluster:
    """Parsed representation of a single LTM journal cluster for WMTM admission."""
    id: str
    cluster_type: str = "Unknown"
    about_tags: list[str] = field(default_factory=list)
    event_note: str = ""
    evidence_for: list[str] = field(default_factory=list)
    promotes_from: list[str] = field(default_factory=list)
    evidence_support_count: int = 0
    raw_lines: list[str] = field(default_factory=list)
    opened_at: float = 0.0  # F27: Unix ts from ClusterOpenedAt, 0.0 if absent
    lti: float = 0.0        # M-06: persisted long-term importance (WMTMLTI), 0.0 if absent
    lti_for: dict[str, float] = field(default_factory=dict)  # M-06: WMTMLTI target id -> value, as written

    @property
    def text(self) -> str:
        """Return concatenated about_tags and event_note as searchable text."""
        return " ".join(self.about_tags) + " " + self.event_note


def _collect_superseded(lines: list[str]) -> set[str]:
    """Scan all lines for Supersedes markers and return superseded cluster IDs."""
    superseded: set[str] = set()
    for line in lines:
        for m in _RE_SUPERSEDES.finditer(line):
            old_id: str = m.group(2)
            if old_id != "old-id":
                superseded.add(old_id)
    return superseded


def _populate_cluster_fields(cluster: LTMCluster, stripped: str) -> None:
    """Extract metadata from a single line into the current cluster."""
    for m in _RE_ABOUT.finditer(stripped):
        if m.group(1) == cluster.id:
            cluster.about_tags.append(m.group(2))
    _extract_simple(cluster, stripped, _RE_EVENT_NOTE, "event_note")
    for m in _RE_EVIDENCE_FOR.finditer(stripped):
        cluster.evidence_for.append(m.group(2))
    _extract_cluster_scoped(cluster, stripped, _RE_CLUSTER_TYPE, "cluster_type")
    _extract_cluster_scoped_int(cluster, stripped, _RE_EVIDENCE_SUPPORT, "evidence_support_count")
    for m in _RE_PROMOTES_FROM.finditer(stripped):
        cluster.promotes_from.append(m.group(2))
    for m in _RE_WMTM_LTI.finditer(stripped):     # M-06: a malformed or negative value is ignored
        try:
            v = float(m.group(2))
        except ValueError:
            continue
        if v == v and 0 <= v < float("inf"):
            cluster.lti_for[m.group(1)] = max(v, cluster.lti_for.get(m.group(1), 0.0))
            if m.group(1) == cluster.id:
                cluster.lti = max(cluster.lti, v)
    if not cluster.opened_at:
        for m in _RE_CLUSTER_OPENED.finditer(stripped):
            if m.group(1) == cluster.id:
                cluster.opened_at = _parse_iso_utc(m.group(2))


def _extract_simple(cluster: LTMCluster, stripped: str, regex, attr: str) -> None:
    """Set a simple string attribute from the first regex match."""
    m = regex.search(stripped)
    if m:
        setattr(cluster, attr, m.group(2))


def _extract_cluster_scoped(cluster: LTMCluster, stripped: str, regex, attr: str) -> None:
    """Set an attribute only if the regex match's group(1) equals the cluster ID."""
    for m in regex.finditer(stripped):
        if m.group(1) == cluster.id:
            setattr(cluster, attr, m.group(2))


def _extract_cluster_scoped_int(cluster: LTMCluster, stripped: str, regex, attr: str) -> None:
    """Set an int attribute only if the regex match's group(1) equals the cluster ID."""
    for m in regex.finditer(stripped):
        if m.group(1) == cluster.id:
            setattr(cluster, attr, int(m.group(2)))


_RE_EVENT_NOTE_ML = re.compile(r'\(EventNote (\S+) "(.*)"\)', re.S)


def _note_closed(text: str) -> bool:
    """True if an EventNote text ends with an unescaped closing quote + paren."""
    t = text.rstrip()
    if not t.endswith('")'):
        return False
    k, i = 0, len(t) - 3
    while i >= 0 and t[i] == "\\":
        k += 1
        i -= 1
    return k % 2 == 0


def _join_multiline_notes(lines: list[str]) -> list[str]:
    """F4 (wm_turnover on): PettaJournal.append writes a note's newlines raw, so a multi-line EventNote spans
    several journal lines and the line regex sees only '(EventNote ev "first line' -> event_note ''. Join the
    continuation lines (up to the line ending in an unescaped '")') back into one logical line. Unclosed at a
    cluster END or end of file -> left as it was."""
    out: list[str] = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        st = line.strip()
        if st.startswith("(EventNote ") and not _note_closed(st):
            j, buf = i + 1, [line.rstrip("\n")]
            while j < n and not lines[j].strip().startswith(";;; END MemoryCluster"):
                buf.append(lines[j].rstrip("\n"))
                if _note_closed(lines[j]):
                    out.append("\n".join(buf))
                    i = j + 1
                    break
                j += 1
            else:
                out.append(line)
                i += 1
            continue
        out.append(line)
        i += 1
    return out


def parse_journal(lines: list[str], multiline_notes: bool = False) -> list[LTMCluster]:
    """Parse journal lines into LTMCluster objects, skipping superseded.

    Two-pass parser:
    1. Collect all Supersedes markers to identify superseded cluster IDs.
    2. Walk lines, opening clusters on BEGIN markers, populating fields
       from metadata lines, and closing on END markers (skipping superseded).
    """
    superseded: set[str] = _collect_superseded(lines)

    clusters: list[LTMCluster] = []
    current: Optional[LTMCluster] = None
    current_lines: list[str] = []

    if multiline_notes:
        lines = _join_multiline_notes(lines)
    for line in lines:
        stripped = line.strip()
        begin_m = _RE_CLUSTER_BEGIN.match(stripped)
        if begin_m:
            cid: str = begin_m.group(1)
            current = LTMCluster(id=cid, raw_lines=[])
            current_lines = [line]
            continue

        end_m = _RE_CLUSTER_END.match(stripped)
        if end_m and current is not None:
            cid = end_m.group(1)
            if cid not in superseded:
                current.raw_lines = current_lines
                clusters.append(current)
            current = None
            current_lines = []
            continue

        if current is not None:
            current_lines.append(line)
            _populate_cluster_fields(current, stripped)
            if multiline_notes and "\n" in stripped and stripped.startswith("(EventNote "):
                m_ml = _RE_EVENT_NOTE_ML.search(stripped)
                if m_ml:
                    current.event_note = m_ml.group(2)

    return clusters


@dataclass
class RecallCandidate:
    """A cluster candidate for admission into WMTM, with computed priority score."""
    cluster_id: str
    content: str
    score: float
    source_cluster: str
    about_tags: list[str] = field(default_factory=list)
    by_embedding: bool = False      # wm_turnover R6: score is an embedding cosine, not a keyword cosine


_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+|\n+")       # wm_turnover R7


class RecallBridge:
    """Bridges LTM archive -> WMTM via keyword match + spreading activation."""

    def __init__(self, ltm_clusters: list[LTMCluster], semantic_ranker=None) -> None:
        """Initialize the recall bridge with store, forgetting policy, and inference engine.

        semantic_ranker (M-09): optional callable (query, clusters) -> [(cluster_id, cosine)] best first, used by
        recall(semantic=True) in place of embed_index.EmbedIndex.rank (tests pass a stub).  None = the real index,
        imported lazily on the first semantic recall.
        """
        self._clusters: list[LTMCluster] = ltm_clusters
        self._semantic_ranker = semantic_ranker
        self._by_id: dict[str, LTMCluster] = {c.id: c for c in ltm_clusters}
        self._evidence_for_targets: dict[str, list[str]] = {}
        # GAP-2 (t-2026-11-10-wmtm-graph-recall): reverse PromotesFrom index, so spreading activation follows that
        # edge in both directions, as it does EvidenceFor.
        self._promotes_from_targets: dict[str, list[str]] = {}
        # M-06: a WMTMLTI line credits its target cluster (the origin of an enrichment, or the derived cluster);
        # a target that is not a parsed cluster credits the cluster holding the line (journal.append wraps the
        # written block in an ep-note cluster).  Max wins.  No line = lti 0 (old journals unchanged).
        for c in ltm_clusters:
            for target, v in c.lti_for.items():
                t = self._by_id.get(target)
                if t is None:
                    t = c
                if v > t.lti:
                    t.lti = v
        for c in ltm_clusters:
            for target in c.evidence_for:
                self._evidence_for_targets.setdefault(target, []).append(c.id)
            for target in c.promotes_from:
                self._promotes_from_targets.setdefault(target, []).append(c.id)

    def get_cluster_timestamp(self, cluster_id: str) -> float:
        """Return the parsed Unix timestamp for a cluster ID, or 0.0 if unknown.

        F25: Used by the transformation to pass origin_timestamp when admitting
        recalled items, so staleness checks use the journal entry's real date
        instead of the re-admission timestamp.
        """
        c = self._by_id.get(cluster_id)
        if c is not None and c.opened_at > 0:
            return c.opened_at  # F27: explicit ClusterOpenedAt wins
        return self._parse_cluster_timestamp(cluster_id)

    def recall(
        self,
        query_context: str,
        store: WMTMStore,
        top_k: int = 20,
        floor: float = 0.0,
        spread_seeds: str = "all",
        request_id: Optional[str] = None,
        fallback_pct: float = 0.0,
        add_pct: float = 0.0,
        semantic: bool = False,
        semantic_min_sim: float = 0.6,
        lti_weight: float = 0.0,
        lti_cap: float = 8.0,
    ) -> list[RecallCandidate]:
        """Recall items from LTM matching query_context, or linked to the active set (design s3.3, s8.1).

        A cluster is a candidate when it matches the query (layers 1-2 of _score_cluster) or when spreading
        activation from the active items reaches it (GAP-1: graph=True), so a linked cluster is recalled without a
        shared keyword.  Active and superseded clusters are never candidates (parse_journal drops superseded ones);
        at most top_k are returned, best first.

        floor (design s8.2 "Relevance threshold: only admit items with activation above a floor"; the flag
        recall_relevance_floor, default 0.1, is passed by api.py): a candidate whose final score is not above floor is
        dropped.  The default 0.0 keeps the old behaviour (score > 0) for direct callers.

        spread_seeds (flag recall_spread_seeds, t-2026-11-11-wmtm-spread-seeds-probe): which items layer 5 (direct
        links + spreading activation) starts from; see spread_seed_ids.  Residents are never candidates whatever the
        seeds.  This argument's default "all" is the behaviour before the flag (every resident seeds) and is kept for
        direct callers, like floor's 0.0; the flag's default (runtime_config SPEC: turn + add_pct 10 since
        t-2026-11-13-wmtm-spread-seed-default) is what api.py passes.

        fallback_pct / add_pct (flags recall_spread_fallback_pct / recall_spread_add_pct,
        t-2026-11-13-wmtm-spread-seed-sweep): with spread_seeds="turn" only, see spread_seed_ids.  0 = off (the
        argument default; api.py passes the flags, whose add_pct default is 10).

        semantic / semantic_min_sim (flags recall_semantic, default off, and recall_semantic_min_sim; M-09, design
        s3.3 step 1 "keyword/semantic match", s8.1a): with semantic=True the keyword ranking below is fused with a
        sentence-embedding ranking (EmbedIndex.rank) by reciprocal rank fusion (embed_index.rrf), so a cluster that
        shares meaning but no token with the query can be recalled.  A cluster only the embedding ranking finds must
        have cosine > semantic_min_sim and > floor; its score is that cosine.  If the model is not available
        (sentence-transformers not installed, or the pinned model not cached), recall is keyword-only and this is
        logged once.  semantic=False (the default) never imports embed_index, sentence-transformers or torch and
        returns exactly the keyword result.

        lti_weight / lti_cap (flags recall_lti_weight, default 0, and recall_lti_cap; M-06, design s3.3 step 2):
        with lti_weight > 0 a scored cluster gets + lti_weight * min(log10(1 + lti), lti_cap) (see lti_term).  The
        term is added only to a cluster with score > 0, so persisted importance never makes an unmatched, unlinked
        cluster a candidate.  lti_weight <= 0 (the default) adds nothing: the ranking is exactly the old one.
        """
        query_terms: set[str] = self._tokenize(query_context)
        if lti_weight and lti_weight > 0:
            own_lti = {"lti": (float(lti_weight), float(lti_cap))}
        else:
            own_lti = {}
        active_ids: set[str] = {item.id for item in store.get_active_set()}
        candidates: list[RecallCandidate] = []
        if spread_seeds in (None, "all"):
            seeds, own = active_ids, {}
        else:
            pk = {k: v for k, v in (("fallback_pct", fallback_pct), ("add_pct", add_pct)) if v}
            seeds = self.spread_seed_ids(spread_seeds, query_terms, store, request_id, **pk)
            own = {"exclude_seed_self": True}   # a keyword hit seeding the spread is not "connected" to itself

        for cluster in self._clusters:
            if cluster.id in active_ids:
                continue
            score = self._score_cluster(cluster, query_terms, seeds, store, graph=True, **own, **own_lti)
            if score <= 0 or score <= floor:
                continue
            candidates.append(RecallCandidate(
                cluster_id=cluster.id,
                content=cluster.event_note or cluster.text,
                score=score,
                source_cluster=cluster.id,
                about_tags=cluster.about_tags,
            ))

        candidates.sort(key=lambda c: c.score, reverse=True)
        if semantic:
            fused = self._semantic_fuse(query_context, candidates, active_ids, floor, top_k, semantic_min_sim)
            if fused is not None:
                return fused
        return candidates[:top_k]

    def recall_cues(self, cues: list[str], store: WMTMStore, top_k: int, floor: float = 0.0,
                    exclude: frozenset = frozenset(), include_held: bool = False, semantic: bool = False,
                    semantic_min_sim: float = 0.6) -> list[RecallCandidate]:
        """wm_turnover R5 + R7: every cue ranks the clusters twice, by its best sentence (tf-idf cosine with the whole
        cluster) and by embedding.  The rankings take turns: each cue's keyword best, each cue's embedding best, then
        the seconds, ..., so an item one sentence names is not outvoted by items that match everything a little."""
        cues = [q for q in dict.fromkeys(cues) if q]
        skip = set(exclude) | (set() if include_held else {it.id for it in store.get_active_set()})
        pool = [c for c in self._clusters if c.id not in skip]
        if not cues or not pool:
            return []
        terms = [self._tokenize(c.event_note or c.text) for c in pool]
        df: dict[str, int] = {}
        for ts in terms:
            for w in ts:
                df[w] = df.get(w, 0) + 1
        sq = {w: (math.log(len(pool) / n) + 1.0) ** 2 for w, n in df.items()}       # squared idf
        weight = lambda ts: sum(sq.get(w, 0.0) for w in sorted(ts))      # sorted: same float sum in every process
        norms = [math.sqrt(weight(ts)) for ts in terms]
        by_kw = []
        for cue in cues:
            best = [0.0] * len(pool)
            for sentence in _SENTENCE_END_RE.split(cue):
                q = self._tokenize(sentence)
                qn = math.sqrt(weight(q))
                if qn == 0.0:
                    continue
                for k, ts in enumerate(terms):
                    if norms[k] and not q.isdisjoint(ts):
                        best[k] = max(best[k], weight(q & ts) / (qn * norms[k]))
            order = sorted((k for k in range(len(pool)) if best[k] > floor), key=lambda k: -best[k])[:top_k]
            by_kw.append([(pool[k].id, best[k]) for k in order])
        by_sem = []
        ranker = (self._semantic_ranker or _default_semantic_ranker()) if semantic else None
        if ranker is not None:
            try:
                by_sem = [[(i, float(s)) for i, s in ranker(cue, pool) if s > semantic_min_sim and s > floor][:top_k]
                          for cue in cues]
            except Exception as e:  # noqa: BLE001 - any model failure degrades to keyword-only
                _log_semantic_fallback(f"semantic ranker failed ({type(e).__name__}); keyword-only recall")
                by_sem = []
        ranked = by_kw + by_sem
        out: dict[str, RecallCandidate] = {}
        for r in range(max(map(len, ranked), default=0)):
            for n, lst in enumerate(ranked):
                if r < len(lst) and lst[r][0] not in out:
                    cl = self._by_id[lst[r][0]]
                    out[cl.id] = RecallCandidate(cluster_id=cl.id, content=cl.event_note or cl.text, score=lst[r][1],
                                                 source_cluster=cl.id, about_tags=cl.about_tags,
                                                 by_embedding=n >= len(by_kw))
        return list(out.values())[:top_k]

    def clusters_since(self, last_id: Optional[str]) -> list[LTMCluster]:
        """wm_turnover R1: clusters journalled after last_id, newest first; all of them if last_id is None/unknown."""
        out: list[LTMCluster] = []
        for c in reversed(self._clusters):
            if last_id is not None and c.id == last_id:
                break
            if not self._own_note(c):
                out.append(c)
        return out

    @staticmethod
    def _own_note(c: LTMCluster, kinds=("enrich", "derived")) -> bool:
        """wm_turnover: c is a note WMTM's writeback wrote (header from writeback.py), not a message."""
        return (c.event_note or "").startswith(tuple(f"(MemoryCluster wmtm-{k}-" for k in kinds))

    def enrichment_ids(self) -> frozenset:
        """wm_turnover: written-back copies of items whose own cluster is in the journal; no recall candidates."""
        return frozenset(c.id for c in self._clusters if self._own_note(c, ("enrich",)))

    def newest_ids(self, k: int) -> set[str]:
        """wm_turnover R2: ids of the k newest clusters (journal order), resident or not."""
        out: set[str] = set()
        for c in reversed(self._clusters):
            if len(out) >= k:
                break
            if not self._own_note(c):
                out.add(c.id)
        return out

    def _semantic_fuse(self, query, keyword, active_ids, floor, top_k, min_sim):
        """M-09: rrf(keyword ranking, embedding ranking); None = keyword-only (no model or ranker failure)."""
        ranker = self._semantic_ranker if self._semantic_ranker is not None else _default_semantic_ranker()
        if ranker is None:
            return None
        from .embed_index import rrf     # lazy: only with the flag on
        pool = [c for c in self._clusters if c.id not in active_ids]
        try:
            sem = [(cid, float(sim)) for cid, sim in ranker(query, pool)]
        except Exception as e:  # noqa: BLE001 - any model failure degrades to keyword-only
            _log_semantic_fallback(f"semantic ranker failed ({type(e).__name__}); keyword-only recall")
            return None
        by_kw = {c.cluster_id: c for c in keyword}
        sem = [(cid, sim) for cid, sim in sem
               if cid in self._by_id and cid not in active_ids and (cid in by_kw or (sim > min_sim and sim > floor))]
        sims = dict(sem)
        out: list[RecallCandidate] = []
        for cid in rrf([c.cluster_id for c in keyword], [cid for cid, _ in sem], top=max(top_k, 0)):
            c = by_kw.get(cid)
            if c is None:
                cl = self._by_id[cid]
                c = RecallCandidate(cluster_id=cid, content=cl.event_note or cl.text, score=sims[cid],
                                    source_cluster=cid, about_tags=cl.about_tags)
            out.append(c)
        return out

    def spread_seed_ids(
        self,
        mode: str,
        query_terms: set[str],
        store: WMTMStore,
        request_id: Optional[str] = None,
        fallback_pct: float = 0.0,
        add_pct: float = 0.0,
    ) -> set[str]:
        """Seeds of recall's layer 5 for a recall_spread_seeds mode (t-2026-11-11-wmtm-spread-seeds-probe).

        all:   every resident (the behaviour before the flag).
        focus: the attention focus, the top 50% of residents by STI (design s9.2 "top-50% STI (the attention
               focus)"; s3.1 get_active_set "sorted by STI"): ceil(n/2) of n residents, ties in get_active_set order.
        turn:  this turn only: every cluster (resident or not) matching the query by keyword (layers 1-2 of
               _score_cluster score > 0), plus the request item id.  The request item is not a journal cluster,
               so it has no EvidenceFor/PromotesFrom edges and spreads nothing in the LTM graph.
               turn only (t-2026-11-13-wmtm-spread-seed-sweep): plus the top x% of residents by STI
               (top_sti_ids), x = add_pct on every turn, or fallback_pct on a turn where no cluster matches the query
               by keyword (the larger of the two if both are set).  0 = nothing added (plain turn).
        Unknown mode = all.
        """
        residents = store.get_active_set()
        if mode == "focus":
            ranked = sorted(residents, key=lambda it: it.attention.sti, reverse=True)   # stable: ties keep order
            return {it.id for it in ranked[:(len(ranked) + 1) // 2]}
        if mode == "turn":
            seeds = {c.id for c in self._clusters if self._keyword_matches(c, query_terms)}
            pct = max(add_pct or 0.0, (fallback_pct or 0.0) if not seeds else 0.0)
            if request_id:
                seeds.add(request_id)
            if pct > 0:
                seeds |= self.top_sti_ids(residents, pct)
            return seeds
        return {it.id for it in residents}

    @staticmethod
    def top_sti_ids(residents, pct: float) -> set[str]:
        """The top pct% of residents by attention.sti: ceil(n * pct / 100) of n (at least 1 when pct > 0 and n > 0),
        ties in the given order (t-2026-11-13-wmtm-spread-seed-sweep; the same ranking as focus, which is pct 50)."""
        if pct <= 0 or not residents:
            return set()
        k = min(len(residents), max(1, math.ceil(len(residents) * min(pct, 100.0) / 100.0 - 1e-9)))
        ranked = sorted(residents, key=lambda it: it.attention.sti, reverse=True)   # stable: ties keep order
        return {it.id for it in ranked[:k]}

    def _keyword_matches(self, cluster: LTMCluster, query_terms: set[str]) -> bool:
        """True when layers 1-2 of _score_cluster give cluster a score > 0 (a shared token, or a query term of 4+
        characters inside its text).  Every IDF weight is >= 1, so a shared token alone is a match."""
        if query_terms & self._tokenize(cluster.text):
            return True
        raw = cluster.text.lower()
        return any(len(t) >= 4 and t in raw for t in query_terms)

    def _score_cluster(
        self,
        cluster: LTMCluster,
        query_terms: set[str],
        active_ids: set[str],
        store: WMTMStore,
        graph: bool = False,
        exclude_seed_self: bool = False,
        lti: Optional[tuple] = None,
    ) -> float:
        """Compute relevance score for a cluster against query terms.

        graph (GAP-1, t-2026-11-10-wmtm-graph-recall; design s3.3 "key insight", s13.5): recall() passes True.  A
        cluster with no keyword match (layers 1-2 score 0) is then scored by its links to the active set alone
        (layer 5, with the existing weights), followed by the noise and recency factors: a linked cluster is
        recalled without a shared keyword, an unlinked one still scores 0.  Layers 3-4 belong to a keyword match and
        are not applied to such a cluster.  The default (False) keeps the keyword gate for the resident relevance
        stimulus (context.relevance_stimulus), where each resident is itself an activation seed.

        Scoring layers:
        1. Term overlap with IDF-like weighting (rare terms score higher)
        2. Substring matching for multi-word phrases
        3. Bigram matching for contextual relevance
        4. Evidence support bonus
        5. Spreading activation from active WMTM items
        6. Recency bias (newer clusters get a small boost)
        """
        score: float = 0.0
        cluster_text: set[str] = self._tokenize(cluster.text)
        matching_terms: set[str] = query_terms & cluster_text

        # Layer 1: IDF-weighted term overlap
        # Terms that appear in fewer clusters are more distinctive
        for term in matching_terms:
            idf = self._idf(term)
            score += idf

        # Layer 2: Substring matching (catches multi-word terms)
        cluster_text_raw: str = cluster.text.lower()
        for term in query_terms:
            # F27: only substantive terms; short tokens substring-match noise
            if len(term) >= 4 and term in cluster_text_raw:
                score += 0.5

        if score == 0:
            if not graph:
                return 0.0
            # GAP-1: no keyword match; the graph alone (layer 5) decides.
            score = self._spreading_activation_for(cluster, active_ids, store, exclude_seed_self)
            if score <= 0:
                return 0.0
        else:
            # Layer 3: Bigram matching (consecutive word pairs)
            query_bigrams = self._bigrams(query_terms)
            cluster_bigrams = self._bigrams(cluster_text)
            bigram_matches = query_bigrams & cluster_bigrams
            score += len(bigram_matches) * 1.5  # bigrams are stronger signals

            # Layer 4: Evidence support
            score += min(cluster.evidence_support_count * 0.01, 2.0)

            # Layer 5: Spreading activation
            spread_score: float = self._spreading_activation_for(cluster, active_ids, store, exclude_seed_self)
            score += spread_score

        # F29: down-weight autonomous-loop heartbeat notes (AUTOCYCLE / Nop).
        # They match generic words like "status"/"check" without carrying
        # task information, and outrank substantive entries on short queries.
        if _LOOP_NOISE_RE.search(cluster.text):
            score *= 0.5

        # Layer 6: Recency bias (newer = slightly higher)
        # Extract timestamp from cluster ID format: ep-note-20250101T120000Z
        cluster_ts = cluster.opened_at or self._parse_cluster_timestamp(cluster.id)
        if cluster_ts > 0:
            import time as _time
            age_hours = (_time.time() - cluster_ts) / 3600
            if age_hours < 24:
                score *= 1.3  # last 24h: 30% boost
            elif age_hours < 168:
                score *= 1.1  # last week: 10% boost
            elif age_hours > 336:  # > 2 weeks
                # F01d: Decay old items so ancient operational noise doesn't
                # dominate over recent relevant entries. Items older than 2
                # weeks get progressively penalized (20% per extra week).
                extra_weeks = (age_hours - 336) / 168
                score *= max(0.3, 0.8 ** extra_weeks)  # floor at 30%

        # Layer 7 (M-06): persisted long-term importance, bounded; only with lti=(weight > 0, cap) from recall().
        if lti is not None and score > 0:
            score += self.lti_term(cluster.lti, lti[0], lti[1])

        return score

    @staticmethod
    def lti_term(lti: float, weight: float, cap: float) -> float:
        """M-06: weight * min(log10(1 + lti), cap).  log10 because live LTI values reach 1e7-1e8 (M-05 replay);
        the cap (default 8, about 1e8) bounds the term at weight * cap.  Bad input or weight <= 0 -> 0."""
        try:
            lti, weight, cap = float(lti), float(weight), float(cap)
        except (TypeError, ValueError):
            return 0.0
        if not (weight > 0) or not (lti > 0) or not (cap > 0) or weight == float("inf"):
            return 0.0
        return weight * min(math.log10(1.0 + lti), cap)

    def _idf(self, term: str) -> float:
        """Inverse document frequency: rare terms across clusters score higher."""
        if not hasattr(self, '_idf_cache'):
            self._idf_cache = {}
            total = max(len(self._clusters), 1)
            term_counts: dict[str, int] = {}
            for c in self._clusters:
                seen = set()
                for t in self._tokenize(c.text):
                    if t not in seen:
                        term_counts[t] = term_counts.get(t, 0) + 1
                        seen.add(t)
            import math
            for t, count in term_counts.items():
                self._idf_cache[t] = math.log(total / count) + 1.0
        return self._idf_cache.get(term, 1.0)

    @staticmethod
    def _bigrams(terms: set[str]) -> set[str]:
        """Generate bigrams from a set of terms (sorted for consistency)."""
        sorted_terms = sorted(terms)
        result: set[str] = set()
        for i in range(len(sorted_terms) - 1):
            result.add(f"{sorted_terms[i]}_{sorted_terms[i+1]}")
        return result

    @staticmethod
    def _parse_cluster_timestamp(cluster_id: str) -> float:
        """Extract a Unix timestamp from cluster IDs.

        F26: Handles multiple date formats found in journal cluster IDs:
        - ISO compact: ep-note-20250101T120000Z
        - Date-only: fact-example-2025-01-01, ep-20250101120000000000
        - Epoch micros: ep-20250101120000000000 (fallback)
        """
        import re
        # Format 1: ISO compact (most precise)
        m = re.search(r'(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z', cluster_id)
        if m:
            try:
                import calendar, datetime
                dt = datetime.datetime(
                    int(m.group(1)), int(m.group(2)), int(m.group(3)),
                    int(m.group(4)), int(m.group(5)), int(m.group(6)),
                )
                return calendar.timegm(dt.timetuple())
            except (ValueError, OverflowError):
                pass

        # Format 2: YYYY-MM-DD anywhere in the ID (e.g. fact-example-2025-01-01)
        m = re.search(r'(\d{4})-(\d{2})-(\d{2})', cluster_id)
        if m:
            try:
                import calendar, datetime
                dt = datetime.datetime(
                    int(m.group(1)), int(m.group(2)), int(m.group(3)),
                    12, 0, 0,  # noon UTC as reasonable midpoint
                )
                ts = calendar.timegm(dt.timetuple())
                if 1577836800 < ts < 1893456000:  # 2020-2030 sanity check
                    return ts
            except (ValueError, OverflowError):
                pass

        # Format 3: Compact YYYYMMDD prefix in numeric IDs
        # e.g. ep-20250101120000000000 → 20250101
        m = re.search(r'(20\d{2})(\d{2})(\d{2})\d{6,}', cluster_id)
        if m:
            try:
                import calendar, datetime
                dt = datetime.datetime(
                    int(m.group(1)), int(m.group(2)), int(m.group(3)),
                    12, 0, 0,
                )
                ts = calendar.timegm(dt.timetuple())
                if 1577836800 < ts < 1893456000:
                    return ts
            except (ValueError, OverflowError):
                pass

        return 0.0

    def spreading_activation(
        self,
        seed_ids: list[str],
        depth: int = 2,
        decay: float = 0.5,
    ) -> dict[str, float]:
        """Follow EvidenceFor/PromotesFrom edges from seed items (design s8.1b).

        EvidenceFor is followed in both directions at every hop up to depth.  PromotesFrom is followed in both
        directions at depth 1 only, i.e. from the seeds (GAP-2, t-2026-11-10-wmtm-graph-recall); a node reached that
        way still follows EvidenceFor on the next hop.  Supersedes is not an edge here.  Activation decays by
        decay per hop.
        """
        visited: set[str] = set()
        scores: dict[str, float] = {}
        frontier: list[tuple[str, float]] = [
            (sid, 1.0) for sid in seed_ids if sid in self._by_id
        ]

        for hop in range(depth + 1):
            frontier = self._activation_hop(
                frontier, visited, scores, decay, hop=hop
            )

        return scores

    def _activation_hop(
        self,
        frontier: list[tuple[str, float]],
        visited: set[str],
        scores: dict[str, float],
        decay: float,
        hop: int = 0,
    ) -> list[tuple[str, float]]:
        """Process one hop of spreading activation, updating visited/scores.

        hop is the depth of the frontier (0 = the seeds); PromotesFrom neighbours are collected only from hop 0.
        Returns the next frontier to explore.
        """
        next_frontier: list[tuple[str, float]] = []
        for cid, activation in frontier:
            if cid in visited:
                continue
            visited.add(cid)
            scores[cid] = scores.get(cid, 0.0) + activation
            cluster: Optional[LTMCluster] = self._by_id.get(cid)
            if not cluster:
                continue
            self._collect_activation_neighbors(
                cluster, activation, decay, visited, next_frontier,
                follow_promotes=(hop == 0),
            )
        return next_frontier

    def _collect_activation_neighbors(
        self,
        cluster: LTMCluster,
        activation: float,
        decay: float,
        visited: set[str],
        next_frontier: list[tuple[str, float]],
        follow_promotes: bool = False,
    ) -> None:
        """Add unvisited EvidenceFor targets and reverse-evidence sources; with follow_promotes, also PromotesFrom
        targets and reverse-promotion sources (GAP-2)."""
        for target in cluster.evidence_for:
            if target not in visited:
                next_frontier.append((target, activation * decay))
        for source_id in self._evidence_for_targets.get(cluster.id, []):
            if source_id not in visited:
                next_frontier.append((source_id, activation * decay))
        if follow_promotes:
            for target in cluster.promotes_from:
                if target not in visited:
                    next_frontier.append((target, activation * decay))
            for source_id in self._promotes_from_targets.get(cluster.id, []):
                if source_id not in visited:
                    next_frontier.append((source_id, activation * decay))

    def _spreading_activation_for(
        self,
        cluster: LTMCluster,
        active_ids: set[str],
        store: WMTMStore,
        exclude_seed_self: bool = False,
    ) -> float:
        """Compute spreading activation for a single token across the active set (the spread's seeds).

        exclude_seed_self (recall with recall_spread_seeds focus/turn): a cluster that is itself a seed gets no
        spread term (it would only be its own hop-0 activation 1.0, never a link).  Off by default: the resident
        relevance stimulus scores residents against the residents, as before."""
        boost: float = 0.0
        for target in cluster.evidence_for:
            if target in active_ids:
                boost += 0.5
        for source_id in self._evidence_for_targets.get(cluster.id, []):
            if source_id in active_ids:
                boost += 0.5
        # t-2026-11-10-wmtm-graph-recall-floor-replay: a direct PromotesFrom link (either direction) gets the same 0.5
        # direct weight as a direct EvidenceFor link, so recall_relevance_floor does not drop it (it scored only the
        # depth-1 spread 0.3 * 0.2 = 0.06 before).
        for target in cluster.promotes_from:
            if target in active_ids:
                boost += 0.5
        for source_id in self._promotes_from_targets.get(cluster.id, []):
            if source_id in active_ids:
                boost += 0.5
        # Track P: the spread depends only on the active set, not on the cluster: compute it once per active-set
        # object (recall / relevance stimulus score every cluster against the same set).  Same result as before
        # (same seed order); recall on a 7.9k-cluster journal with ~40 active items went from ~10 s to ~2 s.
        key = (id(active_ids), frozenset(active_ids))
        cached = getattr(self, "_spread_cache", None)
        if cached is None or cached[0] != key:
            cached = (key, self.spreading_activation(list(active_ids), depth=2, decay=0.3))
            self._spread_cache = cached
        spread: dict[str, float] = cached[1]
        if cluster.id in spread and not (exclude_seed_self and cluster.id in active_ids):
            boost += spread[cluster.id] * 0.2
        return boost

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Tokenize a text string into normalized lowercase tokens."""
        tokens: set[str] = set()
        for word in text.lower().split():
            word = word.strip(".,;:!?()[]{}\"'")
            # F32: strip English possessive so "H2's" matches "H2".
            for _pos in ("'s", "\u2019s"):
                if word.endswith(_pos) and len(word) > len(_pos):
                    word = word[: -len(_pos)]
                    break
            if len(word) >= 2 and word not in _STOPWORDS:
                tokens.add(word)
            # F28: also index parts of compound tokens (garden-hose,
            # re-review, bgoertzel-sing/iter) so natural-language queries
            # ("garden hose review") match hyphenated journal terms.
            if any(sep in word for sep in "-/_"):
                for part in re.split(r"[-/_]+", word):
                    part = part.strip(".,;:!?()[]{}\"'")
                    if len(part) >= 2 and part not in _STOPWORDS:
                        tokens.add(part)
        return tokens


# -- M-09: semantic recall (flag recall_semantic) ----------------------------------------------------------------
_semantic_index = None
_semantic_fallback_logged = False


def _log_semantic_fallback(msg: str) -> None:
    """Log the keyword-only fallback once per process."""
    global _semantic_fallback_logged
    if not _semantic_fallback_logged:
        _semantic_fallback_logged = True
        logger.warning("recall_semantic: %s", msg)


def _default_semantic_ranker():
    """EmbedIndex.rank on the pinned, locally cached model, or None (logged once) when it is not available.

    embed_index (and through it sentence-transformers/torch) is imported here only, i.e. only with the flag on.
    The model is loaded with local_files_only, so a missing cache means keyword-only, never a download.
    """
    global _semantic_index
    from . import embed_index
    if not embed_index.available():
        _log_semantic_fallback("sentence-transformers or the pinned model %s@%s is not available locally; "
                               "keyword-only recall (see scripts/cache_embed_model.py)"
                               % (embed_index.MODEL_NAME, embed_index.MODEL_REVISION))
        return None
    if _semantic_index is None:
        _semantic_index = embed_index.EmbedIndex()
    return _semantic_index.rank
