# Candidate method (t-2026-12-19-selfpln-needed-judge, Do 2)

Fixed 2026-12-18 22:36 PT, before the first run. Independent of WMTM's recall block (no wmtm import, no state attention).

Notes of a stretch = every MemoryCluster in its frozen journal prefix (text = its EventNote strings joined, cut to 2000 chars)
plus every item of the frozen start store (text = content). This is the same note set label.py uses.
Query = the kept message (needed/filter_rule.py), with WMTM's own _extract_direct_request applied (filter_copy.py, verbatim).

Two searches over the stretch's notes, per kept message:
- K (keywords): Okapi BM25 (k1=1.5, b=0.75) on lowercase [a-z0-9]+ tokens, English stop words removed (sklearn list).
- E (embeddings): BAAI/bge-small-en-v1.5, local HF cache, CPU, normalised, cosine; query prefixed with the model's
  retrieval instruction "Represent this sentence for searching relevant passages: ". Note text cut at 512 tokens.
Merge: interleave K and E by rank (K1, E1, K2, E2, ...), skip duplicates, stop at 25 distinct notes.
If a message has fewer than 25 notes with BM25 > 0, the rest come from E. Ties broken by note id.
Order inside the case shown to judge/Ben is shuffled with a per-case seed (sha256 of record_id), so rank is hidden.

Sanity check: recall of rule-A (note, turn) labels (freeze labels/population.jsonl, kind A) among the 25 candidates.
Output results/needed/candidates.jsonl: stretch, i, record_id, candidate ids with source K/E/KE and ranks. Ids only.
Embedding vectors are cached outside git (~/tmp/needed/emb), keyed by sha256 of the note text.
