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
Order items as numbered in the order (Do 1-5 = acceptance A1-A5; A6 = no text in git, reports or logs).
- A1 real-user filter committed before reading content: done. 04b2c6b (FILTER_RULE.md, filter_rule.py) precedes bca0368 counts; 1108 of 1440 kept (T1 272, H1 58, I1 2 excluded). Duplicate filter fb2779a from a parallel thread removed in 7b7d8fc; canonical = selfpln/harness/needed/filter_rule.py.
- A2 20-30 candidates per message from keywords + local embeddings, with rule-A recall: done. 37fe061 method, 03327ed results/needed/candidates.jsonl; structural check printed "rows 1108 bad 0" (25 distinct each); rule-A recall 14/41 = 0.341.
- A3 judge design + stage-2 pass bar committed before any judge call: done. 6c7601e needed/JUDGE_DESIGN.md (kappa>=0.6 AND precision>=0.8); updated to 40 cases in e8d38d9. Zero judge calls.
- A4 validation cases + viewer Ben can run, timed on 5 cases: done (40 cases per cos answer 1, not 100). e8d38d9 then 8fb9323 draw (seed 20261219, pop 1108, sha f3c47b7dceef); 52c75fe viewer; 5-case mechanics test: 125 labels, resume OK, exit 0, 0.13 s. Human reading time is an estimate (6-8 h), not measured. Ben's access checked by ACL (effective r-- cases, r-x viewer), not by running as ben (no sudo).
- A5 block needs:decision for andy (provider, prior exposure as ids, call count and cost): done. Block posted 22:58; cos answered item 2 (cut to 40); item 1 is with andy and stays OPEN. No judge call made.
- A6 no text in git, reports or logs: done. 2235 eight-word probes of the 40-case text: 0 hits in `git diff f2bf418..HEAD`; text only in /srv/openclaw/handoff/to-human/needed-judge-20261219 (ACL ben+openclaw); superseded 100-case store deleted.
- U1 useless if the filter was chosen after reading content: not triggered (see A1 commit order).
- U2 useless if any judge call / paid API was made in stage 1: not triggered. Candidates ran on local CPU (BM25 + bge-small), no API.

Standing checks
- Everything committed: yes, git status clean at head. Pushed: NO, `git push` fails (no GitHub credentials on pop-os); branch hive/t-2026-12-19-selfpln-needed-judge is local in needed-judge/wt.
- Checksums: yes for this task: needed/SHA256SUMS covers every file this task added (sha256sum -c all OK). selfpln/SHA256SUMS fails on 9 entries, identical at base f2bf418 (checked on `git archive f2bf418`); this task changed none of those files (diff is only harness/needed and harness/results/needed).
- Credit: BM25 (own code), BAAI/bge-small-en-v1.5 (MIT) via sentence-transformers; filter_copy._extract_direct_request from the harness.
- No note or chat text in a repository: yes (A6).
- Full test suite: yes. tests/test_harness.py vs wmtm 8a6c45a: 10 lines "passed", exit 0 (results/needed/test_harness_last.txt); library/run_tests.py: 112 passed, 0 failed.
- Numbers from the final runs only: yes; candidates from the all-stretch run (exit 0 22:48), draw from 8fb9323, pilot outputs deleted.
