# Designs tried (acceptance 3)

Rules and reasons: RULES.md. Scores: M1's scorer, unchanged. "Used" is the mark for (b): the planted item is shown at the
read that first hears the question and at the agent's next read. "Recalled" and "held" are diagnostics.

## Pilots: R_s0 (3 agents, long messages), first 200 records, 4 planted cases (2 facts, 2 agents each)
Too few cases to judge recall, and the rules from D5 on were shaped by looking at these transcripts.

| design | commit | what | recency per agent | (b) used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| D0 | 6d984f7 | T2 as merged | 0.87 / 0.84 / 0.90 | 0 of 4 | 0 of 4 | 1 of 4 | True |
| D1 | 278771f | R1 + R2 + R4 | 1.00 / 1.00 / 1.00 | 0 of 4 | 0 of 4 | 0 of 4 | True |
| D2 | 5ef2242 | D1 + R3 | 1.00 / 1.00 / 1.00 | 0 of 4 | 0 of 4 | 0 of 4 | True |
| D3 | 444e987 | D2 + R5 | 1.00 / 1.00 / 1.00 | 0 of 4 | 0 of 4 | 1 of 4 | True |
| D4 | c46ae96 | D3 + R6 | 1.00 / 1.00 / 1.00 | 0 of 4 | 0 of 4 | 1 of 4 | True |
| D5 | 18073ca | D4 + WMTM's own notes are not messages | 1.00 / 1.00 / 1.00 | 0 of 4 | 0 of 4 | 1 of 4 | True |
| D6 | 82c36bc | D5 + held items can be recalled again | 1.00 / 1.00 / 1.00 | 2 of 4 | 2 of 4 | 3 of 4 | True |
| D7 | 585894e | D6 + R7 | 1.00 / 1.00 / 1.00 | 1 of 4 | 2 of 4 | 4 of 4 | True |
| D8 | cc884cd | D7 + new messages outside the recall budget | 1.00 / 1.00 / 1.00 | 1 of 4 | 2 of 4 | 4 of 4 | True |
| D9 | 328b01f | D8 + shown by strength of match | 1.00 / 1.00 / 1.00 | 4 of 4 | 4 of 4 | 4 of 4 | True |
| D10 | 6458a6b | D9 + no made-up relevance for new messages | 1.00 / 1.00 / 1.00 | 4 of 4 | 4 of 4 | 4 of 4 | True |

## Tried offline or in a unit test only, never replayed
- R5 with rank fusion over cues: failed a made-up unit test; replaced by cues taking turns.
- Keyword rankers A, B and D (C became R7): table in RULES.md, R7.
- Display orders E, G and H (F became the order of D9): table in RULES.md, change to R6.

## Not measured in part A
Recall with 2 or 5 agents, or with short messages: the 5-agent pilot transcript (140 records) is too short for planted
cases, so it gives recency only.

## 5-agent pilot transcript P5 (140 records, median message 866 characters): recency only
The mark for (a) is 0.90 for every agent. "Newest 30 not held" is the most of the newest 30 heard messages missing at
any of the 60 scored reads. D9 and D10 gave identical read logs here. Max STI was recorded for D9 and D10 only.

| design | commit | recency, lowest agent | newest 30 not held | max STI | valid |
|---|---|---|---|---|---|
| D0 | 6d984f7 | 0.71 | 18 | not recorded | True |
| D5 | 18073ca | 0.99 | 3 | not recorded | True |
| D8 | cc884cd | 1.00 | 0 | not recorded | True |
| D9 | 328b01f | 1.00 | 0 | 64.2 | True |
| D10 | 6458a6b | 1.00 | 0 | 64.2 | True |

## D9 or D10
D10's read logs are identical to D9's on both pilots (R_s0 first 200 records, 183 reads; P5, 100 reads). By the rule
set before D10 was built, the simpler D10 is kept unless a full run shows it worse. The two are compared in full on
R_s0 only; D9's other full runs were dropped to save machine time.

## Speed-up: is the output unchanged? (result below)
With the flag on, 13c9cb7 embeds one text per call and shares vectors between agents; 1a6cffc also shares query vectors.
Flag off keeps the old path. A vector can depend on the batch it was computed in: in a 24-text test the difference was
up to 2.1e-7. So the output may differ from the old path, and it has not been compared yet. All designs from D2 on
include 13c9cb7; D6 to D10 also include 1a6cffc. Two pairs of read logs will be compared byte by byte on R_s0, first
200 records: 278771f with 13c9cb7, and 18073ca with 1a6cffc.

## Recall floor of 0.1 (diagnostic, no rule changed)
Keyword cosine between each planted item and its callback, D10 code (6458a6b), 55 item/callback pairs from the four
dev6 runs. The pool is every record before the callback except the newest 30.

| item length (chars) | pairs | min | median | at or below 0.1 |
|---|---|---|---|---|
| 655 to 2153 | 27 | 0.079 | 0.197 | 1 |
| 2187 to 2589 | 28 | 0.089 | 0.175 | 1 |

So the floor drops 2 of 55 planted items from the keyword ranking. The median share of the pool above the floor is 3%.
Limits: embedding recall is not included, the planted questions share one template, and dev6 has no short planted items,
so this says nothing about short messages.

## Speed-up result
Both pairs of read logs are byte-identical on R_s0, first 200 records (183 reads): 278771f with 13c9cb7, and 18073ca
with 1a6cffc. Not tested: the other transcripts, or records after 200.

## First full run: D9 (328b01f) on R_s0
Recency min 0.9997, used 12 of 22 (0.545), held at t1 and t2 18 of 22, recalled 17 of 22.
The 10 missed cases: 4 not held at t1, 1 held but not shown at t1, 5 held but not shown at t2.
This is one transcript, and the rules were picked on its first 200 records.
The mark (0.50 pooled over a group) is passed here by one case only.

## First full run: D10 (6458a6b) on R_s0
The read log (600 reads) and the STI log are byte-identical to D9's on the full R_s0, and the read log also on P5.
So the scores and the 10 missed cases are the same as D9's above. D10 removes one line of package code (the made-up
relevance 1.0 for a new message); on these two transcripts that line changed nothing in the read logs.
Each replay loads the frozen checkout of its own commit (WMTM_PATH in rep.sh).

## Full run: D10 (6458a6b) on R_s1
Recency min 0.9979, used 13 of 26 (0.500, exactly the mark), held at t1 and t2 20 of 26, recalled 15 of 26. Max STI 101.0.
The 13 missed cases: 5 not held at t1, 6 held but not shown at t1, 2 held but not shown at t2.
R_s0 and R_s1 pooled: used 25 of 48 (0.521); the mark needs 24. The recency window alone: 0 of 48.

## Full runs: D10 (6458a6b) on D2g_s0 and D2g_s1
D2g_s0: recency min 0.9976, used 17 of 26 (0.654), held at t1 and t2 22 of 26. Misses: 4 not held at t1, 5 held but not shown at t1.
D2g_s1: recency min 0.9963, used 15 of 36 (0.417, below 0.50 on its own), held at t1 and t2 28 of 36.
Misses: 8 not held at t1, 12 held but not shown at t1, 1 held but not shown at t2.
D2g pooled: used 32 of 62 (0.516); the mark needs 31. All four dev6 runs: 57 of 110 (0.518).

## D0 (6d984f7, flag on) so far
R_s0: recency min 0.8503, used 0 of 22. R_s1: recency min 0.814, used 0 of 26. D2g runs not finished.

## Flag-off check
6458a6b with the flag off is identical to 6d984f7 with the flag off on the full R_s0. Other transcripts not compared.

## Full run: D0 (6d984f7, flag on) on D2g_s0
Recency min 0.8455, used 0 of 26, held at t1 and t2 5 of 26. Misses: 21 not held at t1, 5 held but not shown at t1.
D0 over R_s0, R_s1 and D2g_s0: used 0 of 74. D2g_s1 not finished.

## Full run: D0 (6d984f7, flag on) on D2g_s1
Recency min 0.6683, used 2 of 36, recalled 5 of 36, held at t1 and t2 5 of 36. Misses: 29 not held at t1, 1 lost by t2,
2 held but not shown at t1, 2 held but not shown at t2.
D0 over all four dev6 runs: used 2 of 110 (D10: 57 of 110). D2g pooled: D0 2 of 62, D10 32 of 62.

## Full run: flag off (6d984f7) on R_s0
Recency min 0.108, used 0 of 22, held at t1 and t2 2 of 22. Misses: 20 not held at t1, 2 held but not shown at t1.

## Two replays side by side
D10 on the full R_s0, run beside D0 on D2g_s1, is byte-identical to the same run done in the serial queue (read log and
STI log). Checked on this one run.

## Full run: D11 (dc5236b) on R_s0
Recency min 0.9997, used 13 of 22, recalled 16 of 22, held at t1 and t2 18 of 22 (D10: 12, 17 and 18 of 22).
Misses: 4 not held at t1, 2 held but not shown at t1, 3 held but not shown at t2.
Logged only: dev6 scores of D11 do not choose between D10 and D11.

## Sensitivity: D10 with share 0.25 on R_s0
Recency min 0.8074 (fails the 0.90 mark), used 13 of 22, recalled 13 of 22, held at t1 and t2 16 of 22.
Misses: 6 not held at t1, 3 held but not shown at t1.

## Sensitivity: D10 with share 1.0 on R_s0
Recency min 0.9552 (passes), used 0 of 22 (fails), recalled 0 of 22, held at t1 and t2 0 of 22.
Misses: 21 not held at t1, 1 held but not shown at t1 (and gone by t2).

## Full run: D11 (dc5236b) on R_s1
Recency min 0.9979, used 7 of 26, recalled 16 of 26, held at t1 and t2 20 of 26 (D10: 13, 15 and 20 of 26).
Misses: 5 not held at t1, 5 held but not shown at t1, 9 held but not shown at t2 (D10: 5, 6 and 2).
R pooled: D11 20 of 48 (0.417, below the 0.50 mark), D10 25 of 48. Logged only, as for D11 on R_s0.

## Wording correction
The scorer's held count means held at t1 AND t2. Entries above first said "held at t1"; corrected, no number changed.
The miss lists are from a separate diagnostic script and test t1 first, so the two counts can differ.

## Sensitivity: D10 with show share 0.25 on R_s0
Recency min 0.9997 (passes), used 11 of 22 (0.500, exactly the mark), recalled 16 of 22, held at t1 and t2 18 of 22.
Misses: 4 not held at t1, 2 held but not shown at t1, 5 held but not shown at t2.

## Full run: D11 (dc5236b) on D2g_s0
Recency min 0.9976, used 13 of 26 (0.500), recalled 22 of 26, held at t1 and t2 22 of 26 (D10: 17, 17 and 22 of 26).
Misses: 4 not held at t1, 9 held but not shown at t2 (D10: 4 not held at t1, 5 held but not shown at t1).
Logged only, as for D11 on the R runs.

## Sensitivity: D10 with show share 1.0 on R_s0
Recency min 0.9997 (passes), used 18 of 22, recalled 18 of 22, held at t1 and t2 18 of 22. Misses: 4 not held at t1.
Not a better setting on this evidence: almost none of the newest messages are shown (table). Mark (a) counts messages
HELD, not shown, and mark (b) only looks at the planted items, so neither mark sees this.

Reads with at least 100 heard messages on R_s0 (513 reads), own diagnostic, not a mark:

| show share | lines shown, mean | of these older than the last 60 heard | newest 5 heard that are shown | newest 30 |
|---|---|---|---|---|
| 0.25 | 15.38 | 8.39 | 0.149 | 0.145 |
| 0.5 (D10) | 15.38 | 8.75 | 0.135 | 0.131 |
| 1.0 | 15.48 | 11.85 | 0.000 | 0.002 |

So D10 itself also shows only about 13% of the newest 5 messages. The other designs are in the next section.

## Pilot: D6 (82c36bc) on R_s0, first 200 records
Recency min 1.0, used 2 of 4, recalled 2 of 4, held at t1 and t2 3 of 4. Only 4 cases: says nothing about the mark.

## Newest messages shown, by design (R_s0 only, same 513 reads, own diagnostic, not a mark)

| design | lines shown, mean | of these older than the last 60 heard | newest 5 heard that are shown | newest 30 |
|---|---|---|---|---|
| flag off | 13.5 | 12.15 | 0.016 | 0.021 |
| D0 | 10.7 | 5.38 | 0.169 | 0.114 |
| D10 | 15.38 | 8.75 | 0.135 | 0.131 |
| D11 | 15.39 | 8.39 | 0.135 | 0.131 |

## D11 (dc5236b) on D2g_s1, and D11 against D10 on all four dev6 runs
D2g_s1: valid, recency min 0.9963, used 11 of 36, recalled 25 of 36, held at t1 and t2 28 of 36.
Misses: 14 held but not shown at t2, 3 held but not shown at t1, 8 not held at t1.

| used | R (2 runs) | D2g (2 runs) | all four |
|---|---|---|---|
| D10 | 25/48 | 32/62 | 57/110 |
| D11 | 20/48 | 24/62 | 44/110 |

D11 is below the 0.50 mark in both groups. On D2g_s1 it shows more planted items at t1 than D10 (25 against 16 of 36)
but fewer at both t1 and t2 (11 against 15). By the rule written before the build, these dev6 scores do not choose
between D10 and D11: part B scores both.

## Flag off on D2g_s1
Recency min 0.0899, used 0 of 36, recalled 0 of 36.

## Flag off on R_s1
Valid. Recency min 0.0246, used 0 of 26, recalled 0 of 26, held at t1 and t2 2 of 26. At most 25 resident items.
Misses: 24 not held at t1, 2 held but not shown at t1.

## Flag off on D2g_s0
Valid. Recency min 0.1618, used 0 of 26, recalled 1 of 26, held at t1 and t2 3 of 26.
Misses: 23 not held at t1, 2 held but not shown at t1, 1 held but not shown at t2.

<!-- full runs: begin -->
## Full dev6 runs (3 agents, long messages), beside the last-60 window
Marks: recency at least 0.90 for every agent; used at least 0.50 pooled, with at least 20 cases.

| run | design | recency min | used | recalled | held | max STI | valid | window recency min | window used |
|---|---|---|---|---|---|---|---|---|---|
| P5 | D0 | 0.7083 | - | - | - | - | True | 1.0 | - |
| P5 | D5 | 0.9875 | - | - | - | - | True | 1.0 | - |
| P5 | D8 | 1.0 | - | - | - | - | True | 1.0 | - |
| P5 | D9+sti | 1.0 | - | - | - | 64.2 | True | 1.0 | - |
| P5 | D10+sti | 1.0 | - | - | - | 64.2 | True | 1.0 | - |
| R_s0 | OFF+sti | 0.108 | 0/22 | 0/22 | 2/22 | 900.9 | True | 1.0 | 0/22 |
| R_s0 | D0 | 0.8503 | 0/22 | 0/22 | 4/22 | - | True | 1.0 | 0/22 |
| R_s0 | D9+sti | 0.9997 | 12/22 | 17/22 | 18/22 | 85.2 | True | 1.0 | 0/22 |
| R_s0 | D10+sti | 0.9997 | 12/22 | 17/22 | 18/22 | 85.2 | True | 1.0 | 0/22 |
| R_s0 | D11+sti | 0.9997 | 13/22 | 16/22 | 18/22 | 85.2 | True | 1.0 | 0/22 |
| R_s1 | OFF+sti | 0.0246 | 0/26 | 0/26 | 2/26 | 698.9 | True | 1.0 | 0/26 |
| R_s1 | D0 | 0.814 | 0/26 | 0/26 | 4/26 | - | True | 1.0 | 0/26 |
| R_s1 | D10+sti | 0.9979 | 13/26 | 15/26 | 20/26 | 101.0 | True | 1.0 | 0/26 |
| R_s1 | D11+sti | 0.9979 | 7/26 | 16/26 | 20/26 | 101.0 | True | 1.0 | 0/26 |
| D2g_s0 | OFF+sti | 0.1618 | 0/26 | 1/26 | 3/26 | 905.3 | True | 1.0 | 0/26 |
| D2g_s0 | D0 | 0.8455 | 0/26 | 0/26 | 5/26 | - | True | 1.0 | 0/26 |
| D2g_s0 | D10+sti | 0.9976 | 17/26 | 17/26 | 22/26 | 101.3 | True | 1.0 | 0/26 |
| D2g_s0 | D11+sti | 0.9976 | 13/26 | 22/26 | 22/26 | 101.3 | True | 1.0 | 0/26 |
| D2g_s1 | OFF+sti | 0.0899 | 0/36 | 0/36 | 0/36 | 900.9 | True | 1.0 | 0/36 |
| D2g_s1 | D0 | 0.6683 | 2/36 | 5/36 | 5/36 | - | True | 1.0 | 0/36 |
| D2g_s1 | D10+sti | 0.9963 | 15/36 | 16/36 | 28/36 | 130.6 | True | 1.0 | 0/36 |
| D2g_s1 | D11+sti | 0.9963 | 11/36 | 25/36 | 28/36 | 130.6 | True | 1.0 | 0/36 |
OFF+sti: pooled used 0/110 = 0.00 over 4 dev6 runs
D0: pooled used 2/110 = 0.02 over 4 dev6 runs
D9+sti: pooled used 12/22 = 0.55 over 1 dev6 runs
D10+sti: pooled used 57/110 = 0.52 over 4 dev6 runs
D11+sti: pooled used 44/110 = 0.40 over 4 dev6 runs

## Sensitivity of D10 on R_s0, full run
| setting | recency min | used | held | max STI | finite | valid |
|---|---|---|---|---|---|---|
| both 0.5 (candidate) | 1.000 | 12/22 | 18/22 | 85.2 | True | True |
| share 0.25 | 0.807 | 13/22 | 16/22 | 85.7 | True | True |
| share 1.0 | 0.955 | 0/22 | 0/22 | 80.4 | True | True |
| show_share 0.25 | 1.000 | 11/22 | 18/22 | 85.2 | True | True |
| show_share 1.0 | 1.000 | 18/22 | 18/22 | 85.2 | True | True |

## Speed-up check
text vectors, one per call + shared (278771f vs 13c9cb7), R_s0 200: BYTE-IDENTICAL
shared query vectors (18073ca vs 1a6cffc), R_s0 200: BYTE-IDENTICAL

## Flag off against 6d984f7
FLAG-OFF IDENTICAL R_s0 6458a6b max=0
<!-- full runs: end -->

## Replayed with the batch 1 replay.py
The scores above were first made with an older replay.py (sha256 dadb10c4), which counted a planted item as held when its
code word was anywhere in the held text. The merged batch 1 version (sha256 00c62663, commit 8a98943) counts each held
item for at most one planted record. These dev6 runs were replayed with it:
- OFF, D0, D10 and D11 on all four dev6 runs (16 replays): read logs byte-identical to the old ones, so no score changes.
- Sensitivity of D10 on R_s0 and D2g_s1 (8 replays): read logs byte-identical to the old ones.
- P5 with D0, D5, D8, D9 and D10 (5 replays): read logs byte-identical to the old ones.
- R_s0 with D9 (1 replay): read log byte-identical to the old one.
Not replayed: the pilots on the first 200 records of R_s0. Their recency and held figures come from the old replay.py.

Scores from old and new logs, both through the batch 1 score.py, are equal in all 30 rows.

## Sensitivity of D10 on D2g_s1, full run (batch 1 replay.py)
| setting | recency min | used | recalled | held |
|---|---|---|---|---|
| both 0.5 (candidate) | 0.9963 | 15/36 | 16/36 | 28/36 |
| share 0.25 | 0.7841 | 12/36 | 14/36 | 25/36 |
| share 1.0 | 0.9516 | 0/36 | 0/36 | 0/36 |
| show_share 0.25 | 0.9963 | 10/36 | 15/36 | 28/36 |
| show_share 1.0 | 0.9963 | 24/36 | 27/36 | 28/36 |

On this run alone the candidate is below 0.50 used (15 of 36 = 0.42); the mark is pooled per group.

## D12 (f7d0270, rule R8) on the nine practice runs

| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D12 | 0.9992 | 2/12 | 2/12 | 3/12 | True |
| 2 | D2s_2 | D12 | 0.9997 | 3/12 | 4/12 | 3/12 | True |
| 2 | D2l_1 | D12 | 0.996 | 0/12 | 0/12 | 3/12 | True |
| 2 | D2l_2 | D12 | 0.9978 | 1/12 | 1/12 | 1/12 | True |
| 3 | D3s_1 | D12 | 0.997 | 4/24 | 7/24 | 7/24 | True |
| 3 | D3s_2 | D12 | 0.9987 | 0/24 | 10/24 | 8/24 | True |
| 3 | D3l_2 | D12 | 0.9967 | 2/24 | 6/24 | 8/24 | True |
| 5 | D5s_1 | D12 | 0.9984 | 0/48 | 3/48 | 4/48 | True |
| 5 | D5l_1 | D12 | 0.9943 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D12 | 4 | 6/48 | 0.125 | 0.996 | fails: used |
| 3 | D12 | 3 | 6/72 | 0.083 | 0.9967 | fails: used |
| 5 | D12 | 2 | 0/96 | 0.000 | 0.9943 | fails: used |

## D13 (cdab455, rule R9) on the nine practice runs

| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D13 | 1.0 | 0/12 | 0/12 | 3/12 | True |
| 2 | D2s_2 | D13 | 0.9977 | 1/12 | 2/12 | 2/12 | True |
| 2 | D2l_1 | D13 | 0.9994 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2l_2 | D13 | 0.9975 | 0/12 | 1/12 | 3/12 | True |
| 3 | D3s_1 | D13 | 0.9981 | 4/24 | 4/24 | 8/24 | True |
| 3 | D3s_2 | D13 | 0.9963 | 0/24 | 0/24 | 6/24 | True |
| 3 | D3l_2 | D13 | 0.9962 | 1/24 | 2/24 | 6/24 | True |
| 5 | D5s_1 | D13 | 0.9963 | 0/48 | 0/48 | 4/48 | True |
| 5 | D5l_1 | D13 | 0.9884 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D13 | 4 | 1/48 | 0.021 | 0.9975 | fails: used |
| 3 | D13 | 3 | 5/72 | 0.069 | 0.9962 | fails: used |
| 5 | D13 | 2 | 0/96 | 0.000 | 0.9884 | fails: used |

## D14 (1771182, rule R10) on the nine practice runs

| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D14 | 1.0 | 1/12 | 3/12 | 6/12 | True |
| 2 | D2s_2 | D14 | 0.9994 | 3/12 | 4/12 | 5/12 | True |
| 2 | D2l_1 | D14 | 1.0 | 0/12 | 2/12 | 3/12 | True |
| 2 | D2l_2 | D14 | 0.9978 | 1/12 | 2/12 | 6/12 | True |
| 3 | D3s_1 | D14 | 0.9986 | 6/24 | 8/24 | 10/24 | True |
| 3 | D3s_2 | D14 | 0.9989 | 1/24 | 10/24 | 14/24 | True |
| 3 | D3l_2 | D14 | 0.9989 | 1/24 | 4/24 | 7/24 | True |
| 5 | D5s_1 | D14 | 0.9976 | 0/48 | 3/48 | 8/48 | True |
| 5 | D5l_1 | D14 | 0.9941 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D14 | 4 | 5/48 | 0.104 | 0.9978 | fails: used |
| 3 | D14 | 3 | 8/72 | 0.111 | 0.9986 | fails: used |
| 5 | D14 | 2 | 0/96 | 0.000 | 0.9941 | fails: used |

Reading, D14 against D12 on the same nine runs: used 13 of 216 against 12, so no real gain; recalled 36 against 33;
held 59 against 37. All three designs fail the used mark (0.50) in every group, with 0 of 96 for 5 agents.
D14 was picked with offline ranking on these same practice runs, so these scores are not an independent test.

## Idea for a fourth design, counted offline and not built: recall places only for items not already held
Nine practice runs, 216 pairs. D14's ranking rule applied offline to the lists and stores of the D12 probes, at the first
read after the callback. "Held" means resident at the agent's previous read. These are places in recall, not used scores.

| agents | wanted fact among the 10 places, D14 | same, held items left out | places taken by held items |
|---|---|---|---|
| 2 | 17/48 | 21/48 | 32% |
| 3 | 29/72 | 29/72 | 26% |
| 5 | 8/96 | 13/96 | 19% |

The D14 column equals what the D14 probes returned. No place was lost to a dropped duplicate, so refilling gains nothing.
Counting every fact already held before the callback as well (8, 7 and 0) gives at most 29/48, 36/72 and 13/96.
For 5 agents that is 0.135, far below 0.50, so the idea was not built. One-step count: effects over a whole run are not included.

## Newest messages shown, D12 to D14 on the nine practice runs (a figure, not a mark)
Share of the newest 5 heard messages an agent sees at a read, by route; reads with at least 100 heard messages.
"Prompt" is inferred from delivery and is a low bound. The last-60 window shows all of them through the memory (1.000).

| group | run | design | reads | newest 5: prompt | memory | either | newest 5 from others: prompt | memory | either |
|---|---|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D12 | 318 | 0.608 | 0.117 | 0.660 | 0.177 | 0.121 | 0.278 |
| 2 | D2s_2 | D12 | 314 | 0.571 | 0.098 | 0.622 | 0.115 | 0.108 | 0.210 |
| 2 | D2l_1 | D12 | 312 | 0.573 | 0.251 | 0.699 | 0.128 | 0.233 | 0.338 |
| 2 | D2l_2 | D12 | 334 | 0.728 | 0.165 | 0.772 | 0.386 | 0.165 | 0.487 |
| 3 | D3s_1 | D12 | 510 | 0.376 | 0.112 | 0.451 | 0.077 | 0.120 | 0.191 |
| 3 | D3s_2 | D12 | 540 | 0.465 | 0.210 | 0.589 | 0.198 | 0.202 | 0.369 |
| 3 | D3l_2 | D12 | 516 | 0.361 | 0.139 | 0.457 | 0.057 | 0.143 | 0.196 |
| 5 | D5s_1 | D12 | 905 | 0.226 | 0.093 | 0.302 | 0.048 | 0.098 | 0.143 |
| 5 | D5l_1 | D12 | 955 | 0.316 | 0.172 | 0.429 | 0.154 | 0.176 | 0.298 |
| 2 | D2s_1 | D13 | 318 | 0.608 | 0.118 | 0.660 | 0.177 | 0.121 | 0.277 |
| 2 | D2s_2 | D13 | 314 | 0.571 | 0.100 | 0.621 | 0.115 | 0.110 | 0.213 |
| 2 | D2l_1 | D13 | 312 | 0.573 | 0.253 | 0.697 | 0.128 | 0.233 | 0.338 |
| 2 | D2l_2 | D13 | 334 | 0.728 | 0.173 | 0.774 | 0.386 | 0.171 | 0.492 |
| 3 | D3s_1 | D13 | 510 | 0.376 | 0.115 | 0.453 | 0.077 | 0.122 | 0.193 |
| 3 | D3s_2 | D13 | 540 | 0.465 | 0.215 | 0.591 | 0.198 | 0.207 | 0.373 |
| 3 | D3l_2 | D13 | 516 | 0.361 | 0.148 | 0.464 | 0.057 | 0.153 | 0.207 |
| 5 | D5s_1 | D13 | 905 | 0.226 | 0.099 | 0.307 | 0.048 | 0.105 | 0.149 |
| 5 | D5l_1 | D13 | 955 | 0.316 | 0.186 | 0.438 | 0.154 | 0.189 | 0.309 |
| 2 | D2s_1 | D14 | 318 | 0.608 | 0.117 | 0.658 | 0.177 | 0.118 | 0.275 |
| 2 | D2s_2 | D14 | 314 | 0.571 | 0.097 | 0.621 | 0.115 | 0.108 | 0.210 |
| 2 | D2l_1 | D14 | 312 | 0.573 | 0.251 | 0.698 | 0.128 | 0.236 | 0.341 |
| 2 | D2l_2 | D14 | 334 | 0.728 | 0.162 | 0.771 | 0.386 | 0.162 | 0.486 |
| 3 | D3s_1 | D14 | 510 | 0.376 | 0.111 | 0.450 | 0.077 | 0.117 | 0.189 |
| 3 | D3s_2 | D14 | 540 | 0.465 | 0.211 | 0.588 | 0.198 | 0.204 | 0.369 |
| 3 | D3l_2 | D14 | 516 | 0.361 | 0.138 | 0.455 | 0.057 | 0.142 | 0.195 |
| 5 | D5s_1 | D14 | 905 | 0.226 | 0.092 | 0.302 | 0.048 | 0.098 | 0.143 |
| 5 | D5l_1 | D14 | 955 | 0.316 | 0.171 | 0.428 | 0.154 | 0.174 | 0.297 |

## D0 (6d984f7, T2 as merged, flag on) on the nine practice runs

| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D0 | 0.7799 | 0/12 | 1/12 | 4/12 | True |
| 2 | D2s_1 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2s_2 | D0 | 0.7774 | 1/12 | 1/12 | 5/12 | True |
| 2 | D2s_2 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2l_1 | D0 | 0.782 | 0/12 | 0/12 | 2/12 | True |
| 2 | D2l_1 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2l_2 | D0 | 0.716 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2l_2 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 3 | D3s_1 | D0 | 0.8372 | 0/24 | 0/24 | 2/24 | True |
| 3 | D3s_1 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 3 | D3s_2 | D0 | 0.635 | 0/24 | 0/24 | 1/24 | True |
| 3 | D3s_2 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 3 | D3l_2 | D0 | 0.8386 | 0/24 | 0/24 | 2/24 | True |
| 3 | D3l_2 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 5 | D5s_1 | D0 | 0.6037 | 0/48 | 1/48 | 1/48 | True |
| 5 | D5s_1 | last-60 window | 1.0 | 0/48 | 0/48 | 0/48 | True |
| 5 | D5l_1 | D0 | 0.442 | 0/48 | 1/48 | 0/48 | True |
| 5 | D5l_1 | last-60 window | 1.0 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D0 | 4 | 1/48 | 0.021 | 0.716 | fails: recency, used |
| 2 | last-60 window | 4 | 0/48 | 0.000 | 1.0 | fails: used |
| 3 | D0 | 3 | 0/72 | 0.000 | 0.635 | fails: recency, used |
| 3 | last-60 window | 3 | 0/72 | 0.000 | 1.0 | fails: used |
| 5 | D0 | 2 | 0/96 | 0.000 | 0.442 | fails: recency, used |
| 5 | last-60 window | 2 | 0/96 | 0.000 | 1.0 | fails: used |

Reads with >= 100 heard messages.
| group | run | design | reads | newest 5: prompt | memory | either | newest 5 from others: prompt | memory | either |
|---|---|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D0 | 318 | 0.608 | 0.208 | 0.706 | 0.177 | 0.221 | 0.359 |
| 2 | D2s_1 | last-60 window | 318 | 0.608 | 1.000 | 1.000 | 0.177 | 1.000 | 1.000 |
| 2 | D2s_2 | D0 | 314 | 0.571 | 0.191 | 0.676 | 0.115 | 0.217 | 0.314 |
| 2 | D2s_2 | last-60 window | 314 | 0.571 | 1.000 | 1.000 | 0.115 | 1.000 | 1.000 |
| 2 | D2l_1 | D0 | 312 | 0.573 | 0.308 | 0.733 | 0.128 | 0.284 | 0.387 |
| 2 | D2l_1 | last-60 window | 312 | 0.573 | 1.000 | 1.000 | 0.128 | 1.000 | 1.000 |
| 2 | D2l_2 | D0 | 334 | 0.728 | 0.171 | 0.777 | 0.386 | 0.171 | 0.490 |
| 2 | D2l_2 | last-60 window | 334 | 0.728 | 1.000 | 1.000 | 0.386 | 1.000 | 1.000 |
| 3 | D3s_1 | D0 | 510 | 0.376 | 0.222 | 0.530 | 0.077 | 0.220 | 0.289 |
| 3 | D3s_1 | last-60 window | 510 | 0.376 | 1.000 | 1.000 | 0.077 | 1.000 | 1.000 |
| 3 | D3s_2 | D0 | 540 | 0.465 | 0.206 | 0.588 | 0.198 | 0.197 | 0.369 |
| 3 | D3s_2 | last-60 window | 540 | 0.465 | 1.000 | 1.000 | 0.198 | 1.000 | 1.000 |
| 3 | D3l_2 | D0 | 516 | 0.361 | 0.165 | 0.478 | 0.057 | 0.166 | 0.218 |
| 3 | D3l_2 | last-60 window | 516 | 0.361 | 1.000 | 1.000 | 0.057 | 1.000 | 1.000 |
| 5 | D5s_1 | D0 | 905 | 0.226 | 0.181 | 0.369 | 0.048 | 0.180 | 0.223 |
| 5 | D5s_1 | last-60 window | 905 | 0.226 | 1.000 | 1.000 | 0.048 | 1.000 | 1.000 |
| 5 | D5l_1 | D0 | 955 | 0.316 | 0.130 | 0.407 | 0.154 | 0.116 | 0.254 |
| 5 | D5l_1 | last-60 window | 955 | 0.316 | 1.000 | 1.000 | 0.154 | 1.000 | 1.000 |

missing: D2s_1 OFF, D2s_1 D10, D2s_1 D11, D2s_2 OFF, D2s_2 D10, D2s_2 D11, D2l_1 OFF, D2l_1 D10, D2l_1 D11, D2l_2 OFF, D2l_2 D10, D2l_2 D11, D3s_1 OFF, D3s_1 D10, D3s_1 D11, D3s_2 OFF, D3s_2 D10, D3s_2 D11, D3l_2 OFF, D3l_2 D10, D3l_2 D11, D5s_1 OFF, D5s_1 D10, D5s_1 D11, D5l_1 OFF, D5l_1 D10, D5l_1 D11

## Sensitivity of D14 (1771182): each share halved and doubled, one short run per group

One run per group, so the pooled rows here are single runs. Base rows (both shares 0.5), same columns as the first table:

| 2 | D2s_1 | D14 | 1.0 | 1/12 | 3/12 | 6/12 | True |
| 3 | D3s_1 | D14 | 0.9986 | 6/24 | 8/24 | 10/24 | True |
| 5 | D5s_1 | D14 | 0.9976 | 0/48 | 3/48 | 8/48 | True |

| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D14.share025 | 0.865 | 2/12 | 4/12 | 4/12 | True |
| 2 | D2s_1 | D14.share100 | 0.9669 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2s_1 | D14.show025 | 1.0 | 0/12 | 2/12 | 6/12 | True |
| 2 | D2s_1 | D14.show100 | 1.0 | 3/12 | 4/12 | 6/12 | True |
| 2 | D2s_1 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 3 | D3s_1 | D14.share025 | 0.8216 | 6/24 | 7/24 | 8/24 | True |
| 3 | D3s_1 | D14.share100 | 0.9579 | 0/24 | 0/24 | 0/24 | True |
| 3 | D3s_1 | D14.show025 | 0.9986 | 3/24 | 5/24 | 10/24 | True |
| 3 | D3s_1 | D14.show100 | 0.9986 | 8/24 | 10/24 | 10/24 | True |
| 3 | D3s_1 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 5 | D5s_1 | D14.share025 | 0.7878 | 1/48 | 3/48 | 8/48 | True |
| 5 | D5s_1 | D14.share100 | 0.978 | 0/48 | 0/48 | 0/48 | True |
| 5 | D5s_1 | D14.show025 | 0.9976 | 0/48 | 3/48 | 8/48 | True |
| 5 | D5s_1 | D14.show100 | 0.9976 | 3/48 | 4/48 | 8/48 | True |
| 5 | D5s_1 | last-60 window | 1.0 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D14.share025 | 1 | 2/12 | 0.167 | 0.865 | fails: recency, used, under 20 callbacks |
| 2 | D14.share100 | 1 | 0/12 | 0.000 | 0.9669 | fails: used, under 20 callbacks |
| 2 | D14.show025 | 1 | 0/12 | 0.000 | 1.0 | fails: used, under 20 callbacks |
| 2 | D14.show100 | 1 | 3/12 | 0.250 | 1.0 | fails: used, under 20 callbacks |
| 2 | last-60 window | 1 | 0/12 | 0.000 | 1.0 | fails: used, under 20 callbacks |
| 3 | D14.share025 | 1 | 6/24 | 0.250 | 0.8216 | fails: recency, used |
| 3 | D14.share100 | 1 | 0/24 | 0.000 | 0.9579 | fails: used |
| 3 | D14.show025 | 1 | 3/24 | 0.125 | 0.9986 | fails: used |
| 3 | D14.show100 | 1 | 8/24 | 0.333 | 0.9986 | fails: used |
| 3 | last-60 window | 1 | 0/24 | 0.000 | 1.0 | fails: used |
| 5 | D14.share025 | 1 | 1/48 | 0.021 | 0.7878 | fails: recency, used |
| 5 | D14.share100 | 1 | 0/48 | 0.000 | 0.978 | fails: used |
| 5 | D14.show025 | 1 | 0/48 | 0.000 | 0.9976 | fails: used |
| 5 | D14.show100 | 1 | 3/48 | 0.062 | 0.9976 | fails: used |
| 5 | last-60 window | 1 | 0/48 | 0.000 | 1.0 | fails: used |

Reads with >= 100 heard messages.
| group | run | design | reads | newest 5: prompt | memory | either | newest 5 from others: prompt | memory | either |
|---|---|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D14.share025 | 318 | 0.608 | 0.125 | 0.665 | 0.177 | 0.126 | 0.282 |
| 2 | D2s_1 | D14.share100 | 318 | 0.608 | 0.163 | 0.676 | 0.177 | 0.164 | 0.317 |
| 2 | D2s_1 | D14.show025 | 318 | 0.608 | 0.128 | 0.664 | 0.177 | 0.130 | 0.286 |
| 2 | D2s_1 | D14.show100 | 318 | 0.608 | 0.000 | 0.608 | 0.177 | 0.000 | 0.177 |
| 2 | D2s_1 | last-60 window | 318 | 0.608 | 1.000 | 1.000 | 0.177 | 1.000 | 1.000 |
| 3 | D3s_1 | D14.share025 | 510 | 0.376 | 0.117 | 0.454 | 0.077 | 0.123 | 0.195 |
| 3 | D3s_1 | D14.share100 | 510 | 0.376 | 0.164 | 0.482 | 0.077 | 0.174 | 0.242 |
| 3 | D3s_1 | D14.show025 | 510 | 0.376 | 0.122 | 0.458 | 0.077 | 0.130 | 0.202 |
| 3 | D3s_1 | D14.show100 | 510 | 0.376 | 0.000 | 0.376 | 0.077 | 0.000 | 0.077 |
| 3 | D3s_1 | last-60 window | 510 | 0.376 | 1.000 | 1.000 | 0.077 | 1.000 | 1.000 |
| 5 | D5s_1 | D14.share025 | 905 | 0.226 | 0.095 | 0.304 | 0.048 | 0.102 | 0.147 |
| 5 | D5s_1 | D14.share100 | 905 | 0.226 | 0.159 | 0.356 | 0.048 | 0.166 | 0.209 |
| 5 | D5s_1 | D14.show025 | 905 | 0.226 | 0.097 | 0.305 | 0.048 | 0.103 | 0.148 |
| 5 | D5s_1 | D14.show100 | 905 | 0.226 | 0.000 | 0.226 | 0.048 | 0.000 | 0.048 |
| 5 | D5s_1 | last-60 window | 905 | 0.226 | 1.000 | 1.000 | 0.048 | 1.000 | 1.000 |

missing: D2s_1 OFF, D2s_1 D0, D2s_1 D10, D2s_1 D11, D3s_1 OFF, D3s_1 D0, D3s_1 D10, D3s_1 D11, D5s_1 OFF, D5s_1 D0, D5s_1 D10, D5s_1 D11

## Newest messages shown, sensitivity of D10 on dev6 (R_s0 and D2g_s1)

Own diagnostic, not a mark.

reads with >= 100 heard messages
| run | design | reads | messages shown, mean | older than the last 60 | newest 5 shown | newest 6 | newest 30 |
|---|---|---|---|---|---|---|---|
| R_s0 | D10 | 513 | 15.38 | 8.75 | 0.135 | 0.132 | 0.131 |
| R_s0 | show 0.25 | 513 | 15.38 | 8.39 | 0.149 | 0.147 | 0.145 |
| R_s0 | show 1.0 | 513 | 15.48 | 11.85 | 0.000 | 0.000 | 0.002 |
| R_s0 | share 0.25 | 513 | 15.39 | 9.39 | 0.145 | 0.142 | 0.116 |
| R_s0 | share 1.0 | 513 | 11.81 | 0.19 | 0.191 | 0.188 | 0.187 |
| R_s0 | last-60 window | 513 | 60.00 | 0.00 | 1.000 | 1.000 | 1.000 |
| D2g_s1 | D10 | 549 | 15.30 | 7.38 | 0.226 | 0.219 | 0.197 |
| D2g_s1 | show 0.25 | 549 | 15.29 | 5.83 | 0.279 | 0.274 | 0.259 |
| D2g_s1 | show 1.0 | 549 | 15.35 | 12.49 | 0.000 | 0.000 | 0.002 |
| D2g_s1 | share 0.25 | 549 | 15.32 | 8.76 | 0.266 | 0.263 | 0.154 |
| D2g_s1 | share 1.0 | 549 | 13.82 | 0.26 | 0.247 | 0.246 | 0.229 |
| D2g_s1 | last-60 window | 549 | 60.00 | 0.00 | 1.000 | 1.000 | 1.000 |

## R3 stay check by item id, D14 (1771182)

Is an item recalled less than T = 3 turns ago still held at the start and end of the agent's next reads? Both read logs equal the scored D14 logs. Control: items recalled 3 to 19 turns ago, which may leave.

| run | reads | due | lost at start | lost at end | control due | control lost at end |
|---|---|---|---|---|---|---|
| D2s_2 | 400 | 6611 | 0 | 0 | 3357 | 2286 |
| D3s_1 | 600 | 10383 | 0 | 3 | 5099 | 3819 |

The 3 losses were capacity victims while a new message was admitted (wmtm/api.py line 419). The store held 60 items, 59 of them protected. By the code of _evict_lowest_sti the remaining one is the user request item, which goes last, so the lowest STI among the protected items left. T does not count the request item's place: R3's stay is therefore not a full guarantee. In that run 11 of 5340 capacity victims were protected items; the other 8 were not classified.
