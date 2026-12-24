# redraw-cases (t-2026-12-23-selfpln-redraw-cases): all 54 people messages as "needed note" cases

## Summary
The order asked for the "needed note" case set to be rebuilt from real people messages only, instead of a random draw. Per the cos note, I took **all 54 messages from people** (in time order, nothing sampled). For each one I built up to 25 candidate notes, using only notes that existed before the message. I then made a blind private store that Ben can label. All 54 cases read cleanly (54/54 turn hashes match), all 54 have 25 candidates, and no case was excluded (X1 and X2 are both empty). The store has no judge answer, no rule-A mark, no rank, no score and no K/E source. Only ids, hashes and counts are in git. The message and note text sits only in the private handoff dir.

Feasibility: labelling all 1350 pairs would take Ben about **10–16 hours**. This is an estimate: human reading speed was not measured. With 54 cases, the 95% interval on a "needed" rate of about 10% is roughly ±0.09 when cases are treated as clusters. That is enough to tell 0.05 from 0.25. It is not enough for fine E1/E2 comparisons. Also, the cases come from only 2 people (40 of the 54 are person 1 in a single direct chat). **No judge was called and $0 was spent.** The judge may be used for E1/E2 labels only if it first passes the stage-2 bar on Ben's 40 validation cases. **Open for Ben:** whether to label all 54 himself, or to label the 40 validation cases first so the judge can be tested.

## What was done (commits on hive/t-2026-12-23-selfpln-redraw-cases, base 6d51796)
- 37ee9b3 Do 1: the case-list rule was committed before any run. It takes all people messages in time order. The only allowed exclusions are technical ones fixed in advance: X1 (body empty or unreadable) and X2 (no note before the message). No seed is used.
- 48002b2 Do 1–2: results/needed/people54/cases54.json holds the 54 cases (ids + hashes only). read_check.json shows 54/54 turn hashes OK and X1 empty.
- c134703 Do 3: candidates54.jsonl. Candidates are notes opened strictly before the message (pred-dedupe clusters plus live-only clusters), K/E interleaved, N=25. All 54 cases have 25 candidates and X2 is empty. Notes before each message range from 7151 to 8047.
- 4e5837b Do 4: needed/people54/build_cases54.py writes the blind store. Candidate order is shuffled per case (seed from sha256(record_id)), and case order is by sha256(record_id), which hides time and chat. Git holds only blind_cases54_ids.json (order, sha12 4ab9641eaedd, structural_bad []).
- cd1ccd4 Do 5: plan54.json holds interval widths, labelling hours and the judge cost estimate.
- 112db1c cos follow-ups: cos/sample32.py (the reading sample with the 42-key check) and cos/wp10*.py (the WP10 row scripts). wp10_index_coverage.txt covers the merged index (13952 turns: person 3, person_repeat 27).
- dbd0c97 LIMITS.md: a bot that never appears in a header; the TEXT: parser wording; 1 unreadable archive file; only 2 people.

## Case set
54 cases, 3 chats, 2 user ids. Person 1 has 40 in direct chat D and 5 in group A. Person 2 has 7 in group B and 2 in group A. There are 1350 case×candidate pairs. Words per case (message + 25 notes): median 1814, mean 2845, min 744, max 23235.

## E1/E2 feasibility (plan54.json)
95% CI width on the pair-level needed rate, with clustered bootstrap (ICC 0.3) and pairs-only Wilson in brackets: 0.02→0.035 (0.015); 0.05→0.06 (0.023); 0.10→0.088 (0.032); 0.20→0.118 (0.043); 0.50→0.147 (0.053). The CI width on the share of cases needing any note is 0.21–0.26.
- E1 (interval cover on needed-note labels) is feasible as a coarse test: rates that differ by about 0.1 or more can be told apart.
- E2 (pairwise laws) depends on how many pairs carry a label in both cases. With 54 cases this can only be known after labelling. The earlier E2 rounds in results/wp1/REPORT.md had 0 and 41 usable pairs.
- Generalisation is limited to these 2 people (see LIMITS.md L3).

## Labelling hours
10.0–15.8 h for Ben for all 54 cases. This assumes reading at 200–300 wpm plus 4–8 s per yes/no. Only the viewer mechanics were measured before, not human reading speed.

## Judge use
None in this task: 0 calls, $0. If it is used later: 54 calls at about 5944 input tokens each would cost about $2.69 (think 1k) to $4.85 (think 3k). Per needed/JUDGE_DESIGN.md, the judge may give E1/E2 labels only if it reaches kappa ≥ 0.6 and precision ≥ 0.8 against Ben on the 40 validation cases.

## Checks
- Text-leak probe: every 30-character fragment of the private message and note text (1,003,650 fragments) was searched for in the lines this branch adds (git diff 6d51796..HEAD). The 49 distinct matches are all ids or paths, with no prose.
- The blind store holds no judge answer, rule-A mark, rank, score or K/E source (build_cases54.py docstring and fields).

## A4: viewer for andy, and resume
- Folder: /srv/openclaw/handoff/to-human/needed-people54-20261223/ (cases.jsonl, viewer.py). Command: `python3 /srv/openclaw/handoff/to-human/needed-people54-20261223/viewer.py` (labels go to labels_ben.jsonl in that folder; for andy's own file add `NJ_LABELS=/srv/openclaw/handoff/to-human/needed-people54-20261223/labels_andy.jsonl` before the command).
- Tested as user openclaw with a scratch label file (answers y, n, q, then restart, n, q): 2 labels saved, the restart opened at "CASE 1/54 note 3/25 labelled 2/1350", 3 labels at the end. The scratch file was deleted (rm /tmp/pa/resume_test_labels.jsonl).
- andy has no account on pop-os (`id andy`: no such user); only ben and openclaw are on the ACL, and I can't switch users (sudo is blocked here). Exact permission needed: a pop-os account for andy in group openclaw-handoff, or `setfacl -m u:andy:rwx <folder>` plus `setfacl -m u:andy:r <folder>/cases.jsonl` and `setfacl -m u:andy:rx <folder>/viewer.py`. ben can run it now.

## Do 4: the first 40 withdrawn
WITHDRAWN.txt was added to /srv/openclaw/handoff/to-human/needed-judge-20261219/. The 40 cases there are left untouched. A copy of the marker is committed at results/needed/people54/withdrawn40_marker.txt (it contains no message text).

## Do 3: rule A coverage
Rule-A labels (reply quotes a note id) exist only in the freeze. Only 2 of the 54 messages fall in the frozen stretches, and they have 0 rule-A labels, so the rate "rule-A notes among the 25" can't be measured on this set (0/0). This is reported as n/a, with no stand-in.

## A5: the bar and its intervals at 54 cases
The bar is unchanged: kappa >= 0.6 AND precision of "needed" >= 0.8. I simulated (needed/people54/bar54.py, results/needed/people54/bar54.json; seed 20261223, ICC 0.3, case-cluster bootstrap, 40 sims x 200 resamples; a judge at recall 0.8 and precision 0.8). Median 95% CI widths: at a needed rate of 0.05, kappa ±0.10 (width 0.198) and precision ±0.15 (0.301); at 0.10, kappa 0.139 and precision 0.202; at 0.20, kappa 0.101 and precision 0.156. So at about 10%, a judge measured at precision 0.8 has an interval of roughly 0.70-0.90. That is enough to show it is not at 0.5, but not enough to show it clears 0.8.

## Note 13314
- What Experiments 1 and 2 can say with these labels: E1 works as a coarse test (rates about 0.1 apart can be told apart). E2 depends on pairs labelled in both cases, which is only known after labelling. Both results describe 2 people (see E1/E2 feasibility above).
- How long labelling takes: 10.0-15.8 h for all 1350 pairs (estimated, reading speed not measured).
- What a judge is still useful for: labelling E1/E2 beyond what Ben labels, but only after it passes the bar against Ben's labels on real messages. At 54 cases the precision interval is about ±0.1 (A5), so a pass would be a weak pass. A rerun needs andy's OK with a cost first (about $2.7-4.9 for 54 calls).
- The blind viewer: it has no judge answer, rule-A mark, rank, score or K/E source. Case order and note order are shuffled by sha256(record_id).
- The four corrections from the audit's review: (1) reading-sample script plus 42-key check, cos/sample32.py; (2) WP10 row scripts plus merged-index coverage, cos/wp10*.py and wp10_index_coverage.txt (112db1c); (3) the limit about a bot that never appears in a header, LIMITS.md L1; (4) the TEXT: parser-prompt wording, LIMITS.md L2 (dbd0c97).

## Limits
See needed/people54/LIMITS.md.
