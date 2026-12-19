# t-2026-12-19-selfpln-needed-judge: stage 1 result

## Summary
Stage 1 is built and committed, and no judge call has been made. Out of 1440 records, the real-user filter keeps 1108 messages; it was fixed before any message content was read. Each kept message gets 25 candidate notes from local BM25 plus local bge-small embeddings, with no API. Rule-A recall among the candidates is low: 14 of 41 (0.34), because the messages rarely name the notes the agent quoted. The judge design and the stage-2 pass bar (kappa >= 0.6 and precision >= 0.8 against Ben) are committed. Following cos answer 1, Ben's validation set was cut to 40 cases (1000 yes/no pairs, about 6-8 h) and redrawn with seed 20261219. His viewer is ready on pop-os.

Still open: andy has to approve the judge provider and model (proposed: anthropic claude-opus-5-5 at temperature 0, on a separate key, about $3 for validation and about $30 for the full run). Ben also has to do the labelling. Stage 2 will be its own task.

## For Ben (40 cases)
- 40 cases x 25 notes = 1000 pairs. A case averages about 2700 words (median 2882). My estimate is about 9-12 min per case, so 6-8 h in total. I measured only the viewer mechanics, not human reading time.
- Command, as ben on pop-os: `python3 /srv/openclaw/handoff/to-human/needed-judge-20261219/viewer.py`
- Keys: y/n per note, b back, s skip the case, q save and quit. It resumes where he left off.
- Labels go to `/srv/openclaw/handoff/to-human/needed-judge-20261219/labels_ben.jsonl` (ACL ben + openclaw only).
- Access is checked by ACL only: user:ben has effective r-- on cases.jsonl and r-x on viewer.py, and rwx on the dir. I can't sudo to ben.

## Open approval for andy (unchanged from the block)
- Provider and model: anthropic claude-opus-5-5, temperature 0, max_tokens 1500, no tools, a separate key, never the agent's quota.
- Prior exposure (ids only): the frozen sessions have 1443 assistant records from anthropic/claude-opus-5-5, 3 from opus-4-6 and 1 from qwen3.8-27b. The live primary is anthropic/claude-opus-5-5.
- Cost at the session rates ($4/Mtok input, $20/Mtok output), about 5.3k input and 0.3k output tokens per call: 40 validation calls cost about $1.1, and the 1108 full calls about $30. Retries could double this in the worst case.

## Commits (base f2bf418, branch hive/t-2026-12-19-selfpln-needed-judge)
- 04b2c6b: filter rule (needed/FILTER_RULE.md, filter_rule.py), fixed before reading any content.
- bca0368: filter counts. 1108 kept; excluded T1 272, H1 58, I1 2.
- 37fe061: candidate method (CANDIDATES.md, candidates.py), committed before the run.
- 03327ed: candidates for 1108 messages (ids only). Rule-A recall is 14/41. Per stretch: 1028 1/2, 1112 0/3, 1117 10/28, 1118 1/4, 1119 0/1, 1122 2/3.
- 7b7d8fc: removes a duplicate filter that a parallel thread wrote and that was never used.
- 6c7601e: JUDGE_DESIGN.md with the exact prompt, the schema, one retry and the pass bar.
- 460180c: the first draw script.
- 52c75fe: case builder and viewer.
- e8d38d9: cut to 40 cases (cos answer 1), committed before the redraw.
- 8fb9323: 40-case draw, seed 20261219, population 1108, population sha256 f3c47b7dceef...

## Self-check
- Filter fixed before content: yes (04b2c6b comes before any content-reading step).
- Candidates are local only, with no WMTM import or recall block: yes. Every message has 25 distinct candidates, and the structural check found 0 bad rows.
- Rule-A recall reported as found: 14/41.
- Judge design and pass bar committed before any judge call: yes. No judge call was made.
- Validation draw is seeded and reproducible: seed 20261219, random.Random(seed).sample, ids only.
- Viewer works: a 5-case mechanics test gave 125 labels, resume worked, exit 0. The 40-case store has 40 cases, each with 25 distinct keys.
- No text in git: 2235 eight-word probes of the 40-case text had 0 hits in `git diff f2bf418..HEAD`. The superseded 100-case store was deleted.
