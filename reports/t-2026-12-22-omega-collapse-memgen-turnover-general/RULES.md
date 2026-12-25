# Turnover rules (flag wm_turnover), written before any design built from them was scored

Known when writing: the T2 code and its published scores, the M1 measures and marks (including that (a) looks at the
newest 20 heard messages and that the shown block has 15 lines), and one unscored timing profile. So the rules are
not blind to the test. Each must therefore stand on its own argument, and each constant gets a halve/double check.

Names: C = store capacity; B = recall_budget (most new recalled items per turn). Both already exist in WMTM.
A turn = one context_for call of one agent. n = messages journalled since that agent's previous turn.

## R1. Admit what is new since the agent's last turn (replaces wm_turnover_recent = 3)
Admit all n new messages, newest first, within B; recall gets the B - n places left. If n > B the oldest of the new
ones are left to recall. n is counted from the journal position saved at the last turn, never from an agent count.
Why general: with any number of speakers, n is exactly what is needed to keep up. Length plays no part.

## R2. Half the store follows the conversation, half holds older items (replaces wm_turnover_grace = 30)
The newest C/2 messages cannot be the capacity victim and pay no rent. Position is counted in messages, not turns, so
the time protected scales with the pace by itself. Everything older competes on STI as before.
Why general: the count is in messages, the unit of capacity. The share 1/2 is a CHOICE: two jobs, no reason to favour
one. It is the only new constant. It must be tested at 1/4 and at 1 (1 leaves no room for old items).

## R3. A recalled older item stays long enough to be used
It cannot be the capacity victim, and pays no rent, for T = floor((C - C/2) / B) turns after its recall.
Why general: T is the longest stay that can be promised to every recalled item, since at most B arrive per turn and
B * T fits in the other half. It is derived, not chosen. After T turns it stays only if later messages match it.
If every item is protected (extra derived items, say), the lowest STI goes, as today.

## R4. Admission STI does not depend on the residents (replaces resident max / lower quartile / floor 10)
New and recalled items both enter at stimulus_max, the boost WMTM already gives the best match of a turn.
Why general: T2 needed a high entry STI only to escape eviction in the first turns. R2 and R3 now give that directly,
so entry need not follow the resident scale, and cannot ratchet it upwards.

## R5. The recall cue is everything new, not only the last message
Rank older items against each of the n new messages and fuse the rankings (existing rrf).
Why general: with more speakers, the message that needs an old item is less often the last one before the turn.

## R6. An item recalled for its meaning must be able to reach the shown block
Display relevance is a keyword score; a semantic-only recall has a cosine (at most 1) on that same scale, so it can
be admitted and never shown. While an item is in its R3 stay, order it for display by its fused recall rank, and share
the shown lines equally between such items and the existing ranking; unused lines go to the other side.
Why general: ranks have no scale, so message length (which inflates keyword sums) cannot crowd recalls out.

## Order of trial
D0 = T2 as merged. D1 = R1+R2+R4. D2 = D1+R3. D3 = D2+R5. D4 = D3+R6. Every one is reported, failures included.
A rule that does not help is dropped, and said so. Dev6 has only 3 agents and long messages: it cannot choose the
candidate; that waits for the practice set.

## More that was known when writing
From MEMGEN_SPEC section 3: in six early dev6 replays planted items were sometimes held at the callback without their
code word being shown (15 of 158 cases, with the older plant placement). R6 is partly a response to that. I also ran
the earlier memgen pilot. And (a) scores the newest 20: R2 at C/4 = 15 protects fewer than that, at C/2 = 30 more.
The argument for 1/2 is the two-jobs one above, but I knew this when choosing it.

## Fixed numbers in the flag's code path at 6d984f7 (T2 as merged)
Set by the flag's own code:
| number | where | stands for | plan |
|---|---|---|---|
| wm_turnover_recent 3 | runtime_config, api | newest messages admitted per turn | removed, R1 |
| wm_turnover_grace 30 | runtime_config, context | turns without rent | removed, R2/R3 |
| resident max | api, newest admit | entry STI of a new message | removed, R4 |
| floor 10.0 | api, newest admit | entry STI when residents are low | removed, R4 |
| lower quartile (len // 4) | api, recall admit | entry STI of a recalled item | removed, R4 |
| score * 10, at least 1.0 | api, recall admit | keyword score to STI (older than the flag) | flag on: removed, R4 |
| 1.0 | api, newest admit | recall score recorded for a new message | review when building |

Already in WMTM, used by the path, not changed by these rules:
| number | stands for |
|---|---|
| capacity (harness sets 60) | store size C |
| recall_budget 10 | new recalled items per turn, B |
| stimulus_max 10 | boost of the best match |
| rent 0.5 | STI fraction lost by an unmatched item |
| STI decay 0.90 per turn | attention decay |
| attention_rescale_limit 1000 | one-off repair of runaway attention |
| max_age 50 turns, min_utility 0.5 | age review in ForgettingPolicy |
| cleanup_grace_turns 10, cleanup_grace_s 1800 | stale cleanup spares fresh recalls |
| recall_relevance_floor 0.1, semantic_min_sim 0.6, rrf k 60 | recall ranking |
| recall_spread_add_pct 10 | residents that seed the spread |
| context_max_items 15, total_chars 6000, item_chars 600 | size of the shown block |
| min_request_items 5, min_score 0.2, recent_focus 2, weights 0.7/0.3 | display ranking |
Several of these count turns, so with more agents they span more messages. If one of them, and not a rule above, turns
out to decide a result, that is reported. This list is redone on the final code.

## Addition to R5 (written after D1 and D2 were built, before D3 was built or scored)
Found by reading recall(): it runs before the new messages are admitted, and they match the cue best (the last one is
the cue), so in D1 and D2 they can fill recall's places and old items lose them. In D3 the new messages R1 will admit
are left out of recall's candidates. The cues are those same messages, so at most B of them: after a restart or a long
silence n can be the whole journal. No new constant.

## Change to R5 (before D3 was scored): cues take turns instead of rank fusion
The rule above said to fuse the rankings with the existing rrf. A made-up unit test (one of two new messages names an
old item, 39 filler lines) failed: rrf adds up ranks over cues, so lines that match every cue a little beat the one
line that a single message names. More speakers means more cues and makes this worse. So the cues' results now take
turns: each cue's best, then each cue's second, starting with the current message, then newest first. No constant.
The rrf version of R5 was never scored on a transcript. Known limit: when the current message is passed without its
"[round R] SPEAKER:" prefix it counts as a separate cue from its journal line, so it gets two turns.

## R6 as built (before D4 was scored)
R5 no longer fuses rankings, so "fused recall rank" is now the item's place in the turn-taking order when it was
recalled. Items in their stay are ordered by that place, ties by the latest recall. They get half of the shown lines,
rounded down (7 of 15); lines one side can't fill go to the other. The 1/2 is a choice, like R2's: two jobs, no reason
to favour one. It gets the same halve/double check.

## Change to R1, R2 and recall: WMTM's own notes are not messages (D5; written before D5 was built or scored)
Known when writing: pilot scores of D0, D1 and D2 on the first 200 records of R_s0 (4 planted cases). Recency 0.84-0.90
for D0 and 1.00 for D1 and D2; recalled 0 of 4 for all three.
Found by looking at the unmapped items of the D1 pilot: 20-22 of about 220 journal clusters per agent were not messages
but notes WMTM wrote back itself. D1-D4 count them as new messages, so they take recall slots and protected places.
Rule: a journal note that WMTM's writeback wrote is no message. R1 does not admit it as new and R2 does not count it.
An enrichment note is also no recall candidate: it is a copy of an item whose own cluster is in the journal. A derived
note holds something new and stays a candidate. The test is the header writeback.py gives its notes ("(MemoryCluster
wmtm-enrich-" or "(MemoryCluster wmtm-derived-"), which says who wrote the note and nothing about topic, agents or data.
No new constant. D5 = D4 + this. D1-D4 stay in the list with the scores they get.
Also: R6's 1/2 becomes a setting (wm_turnover_show_share, default 0.5) so that it can be halved and doubled.

## Change to R3 and R5: an old item that is already held can be recalled too (D6; written before D6 was built or scored)
Known when writing: the D3 pilot (R_s0, first 200 records, 4 planted cases): recency 1.00, recalled 0 of 4. D4 and D5
had no scores yet. In 2 of the 4 cases the item was held at the agent's read before the callback was heard and gone at
the read that heard it. In 1 it was not held before and was not recalled. In 1 it was held but not shown.
Reason, from the code: recall leaves out items that are already held, so a held item that a new message names gets no
stay, and the same turn's admits can evict it. That is the likely cause of the 2 cases; the D6 pilot tests it.
Rule: older held items compete in the recall ranking with the items that are not held. A held item that is chosen
starts a new stay (R3) and gets its recall rank (R6). Held and newly recalled items together are cut to the places
recall has this turn, so at most B stays start per turn and T still holds. The newest C/2 messages (R2) are left out of
this ranking: they are protected already.
Why general: whether an old item is needed doesn't depend on whether it happens to be held. No new constant.
D6 = D5 + this.
Correction while building D6 (not scored yet): only the newest C/2 messages that are HELD are left out of the ranking.
One that is not held (more new messages than B, R1) must stay a candidate, as R1 says.

## R7. A message is matched sentence by sentence (D7; written before D7 was built or scored)
Known when writing: D4 pilot (R_s0, first 200 records, 4 planted cases): recency 1.00, recalled 0 of 4. D5 and D6 had
no scores. With the whole callback as cue, the planted item was 14th or 18th in the fused ranking (2 items, 2 agents),
while about 2 places per cue are free. An offline bench then ranked the planted item among all older records, by
keywords only. Pairs where it came first, on R_s0 (11 pairs), R_s1 (13), D2g_s0 (13):
| ranker | R_s0 | R_s1 | D2g_s0 |
|---|---|---|---|
| A current keyword sum | 0 | 1 | 1 |
| B tf-idf cosine, whole message to whole item | 1 | 1 | 0 |
| C tf-idf cosine, best cue sentence to whole item | 7 | 9 | 10 |
| D tf-idf cosine, best cue sentence to best item sentence | 0 | 0 | 1 |
Rule: an item's keyword relevance to a new message is its best tf-idf cosine with any one sentence of that message.
Order of places: the keyword best of each cue, then the embedding best of each cue, then the seconds, and so on. The two
rankings are no longer fused per cue. If the current message is already among the new messages, it is one cue, not two.
Why general: a message can touch several subjects, and one sentence is enough to refer to an old one. A sum over the
whole message drowns that sentence, more so the longer the message; the cosine also stops long items from winning by
length. For a one-sentence message this is plain cosine matching. No new constant.
Weak point: C was chosen from four rankers because it scored best here, and the planted callbacks are themselves
separate sentences made from one template. So the bench favours C and says nothing about other wordings, or about
references spread over several sentences. The practice set is the first independent check.
D7 = D6 + R7.

## R7 as built (before D7 was scored)
The bench finished after the table above was committed: on D2g_s1 (18 pairs) the planted item came first 1, 1, 13 and
0 times for A, B, C and D.
With the flag on, recall now uses only these two rankings. So these parts of the old ranking no longer act there:
bigrams, evidence count, recency boost, spreading activation and the long-term-importance term. Not tested separately.
Two existing numbers are reused: recall_relevance_floor (0.1) now cuts a cosine instead of a keyword sum, and an
embedding match always needs semantic_min_sim (0.6); before, a keyword match was let in below it.

## Change to R1: hearing is not recall (D8; written before D8 was built or scored)
Known when writing: pilot scores of D0-D4 (R_s0, first 200 records). D5-D7 had no scores yet. Also a count of new
messages per read, taken from finished read logs:
| run | reads | new messages per read | reads with fewer recall places than new messages | reads with none |
|---|---|---|---|---|
| R_s0, 3 agents, 200 records | 180 | 3 or 5 | 0 | 0 |
| P2, 2 agents | 38 | 2 or 3 | 0 | 0 |
| P5, 5 agents | 95 | 5, 9, 13 or 21 | 30 | 10 |
So with R1 inside the recall budget B = 10, a busy conversation leaves recall few places or none, and after a long gap
some of the newest messages are not admitted at all. Dev6 alone would not have shown this.
Rule: new messages do not use the recall budget. All of them are admitted, newest first, up to the C/2 places R2 keeps
for the newest messages. Recall has its own B places every turn. New messages beyond C/2 stay recall candidates.
Why general: B limits how much old material one turn brings back; how much was said meanwhile is a different quantity,
already limited by R2. Recall then has the same room whatever the pace. T (R3) assumed B recalls per turn: unchanged.
Cost: up to C/2 + B admits in one turn, and one recall cue per new message, up to C/2 of them, so slow turns after a
long gap. This departs from the order's example ("within the recall budget"). No new constant.
D8 = D7 + this.

## Change to R6: recalled items are shown by strength of match (D9; written before D9 was built or scored)
Known when writing: D5 pilot 0 of 4 used; D7 and D8 pilots 1 of 4 used (shown at both reads, the mark for (b)), with all
4 items held at both reads. So on this pilot the remaining misses are in the display. D6 had no score yet.
Reason: up to B * T = 30 items are in their stay and 7 lines are free. R6 orders them by place in the turn-taking order,
so an item that is the best match of the third cue stands behind the first places of three turns.
Offline bench on the four dev6 runs (110 planted cases): items among the first 7 (or 4) at both reads.
| order | R_s0 (22) | R_s1 (26) | D2g_s0 (26) | D2g_s1 (36) | all, 7 lines | all, 4 lines |
|---|---|---|---|---|---|---|
| E place in turn-taking, then latest (R6 now) | 12 | 16 | 16 | 18 | 62 | 42 |
| F strength of match | 16 | 17 | 19 | 26 | 78 | 56 |
| G latest turn, then place | 2 | 2 | 3 | 1 | 8 | 2 |
| H place within its cue, then latest | 14 | 18 | 21 | 18 | 71 | 33 |
Rule: items in their stay are ordered by the strength of the match that recalled them, ties by the latest recall.
Keyword and embedding cosines are different scales, so each kind has its own order and the two take turns, keyword first.
Why general: the place in turn-taking depends on how many messages came in, so on the number of speakers; the strength
of a match doesn't. No new constant.
Weak points: F was picked as the best of four on these transcripts, and H beats it on two of the four runs. The bench
uses keywords only and simplifies the replay. The planted questions share one template, which gives strong matches.
D9 = D8 + this.

## Numbers in the flag's code path at D9 (328b01f)
Set by the flag's own code (all seven numbers of T2 listed above are gone from the flag-on path, except 1.0):
| number | stands for | why it doesn't depend on topic, agent count or message length |
|---|---|---|
| wm_turnover_share 0.5 | part of capacity kept for the newest messages (R2); also bounds R1 and sets T (R3) | a choice: two jobs, equal parts; counted in messages. Halve/double check owed |
| wm_turnover_show_share 0.5 | part of the shown lines for recalled items (R6) | the same choice for the lines. Halve/double check owed |
| 1.0 | relevance recorded for a newly admitted message | not justified yet: it sits on the keyword-sum scale of the display ranking. To be reviewed |

Derived, not chosen: T = (C - kept) // B = 3 turns with C = 60 and B = 10.
Already in WMTM and used by the path:
| number | stands for | note |
|---|---|---|
| capacity 60 (harness), recall_budget 10, context_max_items 15 | store, recall per turn, shown lines | capacities |
| stimulus_max 10 | entry STI (R4), boost of the best match | attention scale |
| recall_relevance_floor 0.1 | lowest match that counts | now cuts a cosine (R7). A long item has a lower cosine with one sentence, so this can depend on message length |
| recall_semantic_min_sim 0.6 | lowest embedding match | tied to the embedding model |
| embedding text cut 2000 characters, 50 best | input and output of the embedding ranking | DEPENDS ON MESSAGE LENGTH: 1394 of 2940 dev6 messages are longer, their ends are not embedded. The keyword ranking reads the whole text |
| rent 0.5, STI decay 0.90, rescale limit 1000 | attention dynamics | per turn |
| max_age 50 turns, min_utility 0.5 | age review | ignores R2 and R3; counts turns |
| 6 h, 48 h, 7 days, 14 days; cleanup_grace 10 turns / 1800 s | wall-clock cleanup | ignores R2 and R3; the replays run on a counter clock, so these are NOT tested here |
| total_chars 6000, item_chars 600, min_request_items 5, min_score 0.2, recent_focus 2, weights 0.7/0.3 | size and ranking of the shown block | an item line is cut to its share |
One existing content test is also in the path: is_operational_noise, a fixed list of phrases. A message holding one is
not admitted. The flag did not add it, but it does look at words.

## Change to R1: a new message gets no made-up relevance (D10; written before D10 was built or scored)
Known when writing: the D9 pilot (R_s0, first 200 records): 4 of 4 used, recency 1.00. No full run and no 5-agent run
had been read.
Reason, from the code: on admission a new message is recorded with a recall score of 1.0. The display ranking takes the
larger of that and the message's keyword sum with the current message, then divides by the top score. So the 1.0 acts
only when the keyword sum is below 1, mostly when no word matches, and it weighs more when the sums are small, as with
short messages.
Rule: a new message's display relevance is its keyword match with the current message and nothing else.
Why general: it removes a constant whose weight depends on message length. No new constant.
Not expected to raise (b): items in their recall stay are ordered separately (R6). D10 = D9 + this. If its scores are
equal to or better than D9's, the simpler rule (D10) is kept; if they are worse, D9 stays and the 1.0 is reported.

## Update to the list of numbers, at D10 (6458a6b)
The 1.0 for new messages is gone. The flag's own numbers are now wm_turnover_share 0.5 and wm_turnover_show_share 0.5.
recall_relevance_floor 0.1, checked offline on the 55 planted pairs of the four dev6 runs (keyword cosine of the planted
item with the best sentence of the question message):
| planted items | characters | lowest cosine | median | at or below 0.1 |
|---|---|---|---|---|
| shorter half (27) | 655-2153 | 0.079 | 0.197 | 1 |
| longer half (28) | 2187-2589 | 0.089 | 0.175 | 1 |
So the floor cuts 2 of 55 from the keyword ranking; the embedding ranking can still find them. These items show no
clear effect of length, but dev6 has few short messages, so the floor stays an open point for the practice set.

## Second design for the practice set: recalled items shown by place within their cue (D11; written before D11 was built or scored)
Why a second design: part A has 3 agents and long messages only, and D10 passes (b) by one case per group. D9 is no
alternative, its read logs equal D10's. The practice set should choose between two display orders.
Known when writing: the offline bench in the D9 section (this order is H there: 71 of 110 against 78 for D10's order with
7 lines, 33 against 56 with 4 lines), and D10's full dev6 runs: used 57 of 110, D2g_s1 alone 15 of 36, with 12 of its
misses held but not shown at t1. So D11 is expected to be worse than D10 on dev6, most of all when few lines are free.
Rule: items in their recall stay are ordered by their place in the ranking of the single cue that recalled them (first
of its cue before second of its cue, keyword and embedding rankings alike). Ties: latest recall, then place in the
turn-taking order. Everything else is D10.
Why it could be more general than D10: it compares places, never cosines, so it needs no common scale between long and
short messages or between keyword and embedding matches.
Weak point: every cue has a first place, also a cue that matches nothing well. With more speakers there are more cues per
turn, so more first places compete for the same lines. The practice set can show which effect is larger.
No new number: the flag's own numbers stay wm_turnover_share 0.5 and wm_turnover_show_share 0.5.
Choice in part B: D10 and D11 are scored on the same practice runs with the same marks. dev6 scores of D11 are logged
but don't choose between them.

## Halve/double check of the two added numbers (D10, R_s0 only; written after scoring, no rule changed)
Both were halved and doubled on one dev6 run; scores in DESIGNS.md. Still owed on the practice set, per group.
- wm_turnover_share: 0.25 fails recency (0.807), 1.0 fails recall (0 of 22 used). The result depends on this number.
- wm_turnover_show_share: 0.25 is exactly at the recall mark (11 of 22); 1.0 scores 18 of 22 but shows almost none of the
  newest messages, which neither mark measures. Kept at 0.5.

## Note on the replay version (no rule changed)
The full dev6 runs, the sensitivity runs and P5 were replayed with the batch 1 replay.py: read logs byte-identical, no score
changed. The pilot figures quoted above (first 200 records of R_s0) come from the older replay.py and were not replayed.
The halve/double check was also run on D2g_s1; see the end of DESIGNS.md.

## R8. Meaning is matched sentence by sentence too (D12; written before D12 was built, ranked offline or scored)
Known when writing: nine practice runs (216 pairs), diagnosed with D10 and D11. At the first read after the callback
recall ranked 147 (D10) and 145 (D11) facts too low and did not rank 55. The callback alone puts 69 of 216 facts in the
embedding top 15, median rank 39. All 216 pairs share no rare word, so keywords cannot find them. With the fact put
first in recall, used is 44/48, 72/72 and 96/96 (2, 3, 5 agents). Used in the real designs: D10 4, D11 7 of 216.
No sentence-level embedding ranking has been tried on any run.
Rule: an item's embedding relevance to a new message is the best cosine between any one sentence of that message and
any one sentence of the item. Sentences are split as in R7. Turn-taking, the 0.6 threshold, the number of ranks kept
per cue and the recall budget stay as they are. The keyword ranking stays as in R7.
Base: D11, so recalled items are shown by place within their cue. A best-of-many cosine grows with the number of
sentences, so cosines of short and long messages are not on one scale, and D11 does not compare them for display.
Why general: one vector for a long message averages its subjects, so one remark in it is hard to find by meaning. It
uses nothing about speakers, topics, data sets or the wording of facts and callbacks. No new constant.
Weak points: long items get more chances at a high cosine by accident; more pairs will pass 0.6; for keywords the
sentence-to-sentence ranking (D in the R7 table) was the worst of four; more texts to encode, so replays are slower.
The dilution by turn-taking is not touched here; it is a separate design if one is needed.
These nine runs are now development data for D12 and later designs. Only D3l_1, D5s_2 and D5l_2 remain as a check.

## R9. Recall places go to the matches that stand out most (D13; written before D13 was built, ranked offline or scored)
Known when writing: D12 on the nine practice runs used 12 of 216 (6/48, 6/72, 0/96). Recall returned 31 facts at the
first read after the callback. The fact was in the callback's own embedding top 10 in 28/48, 44/72 and 48/96 pairs, and
in its top 5 in 16/48, 38/72 and 24/96; 92 of the 185 facts not returned were in that top 10. Ten places are shared by
two lists per cue (median 4, 5, 7 cues), so mostly only the first one or two of each list get in. Of 33 facts shown at
the first read, 18 were held but not shown at the next one; the display puts the latest recall first among equal places.
No ranking by how much a match stands out has been tried on any run.
Rule, recall: for every sentence of a new message, each candidate's cosine is restated as its distance from the mean of
all candidates' cosines with that sentence, in standard deviations of those cosines (zero spread: no match). An item's
strength is its highest value over all sentences of all new messages. This is done separately for keywords and for
embeddings, giving two lists in place of two per cue. The two lists take turns for the recall budget. The 0.1 and 0.6
thresholds still act on the plain cosines.
Rule, display: held recalled items are shown by the same strengths, keyword and embedding matches taking turns, instead
of by place within the cue. The time of recall no longer matters; an item recalled again takes its new strength.
Base: D12. Stays (R3), budget, shares and the admission of new messages do not change.
Why general: a message that refers to nothing old matches many items about equally, so none stands out and it takes few
places. Plain cosines are not on one scale between sentences; distances from each sentence's own mean are closer to it.
Keyword and embedding distances are not compared, because most keyword cosines are zero. The rule does not use the
position of a message, its speaker, topic or wording. No new constant.
Weak points: embeddings get about 5 of the 10 places, for all cues together. If the callback's own ranking does not
improve, its top 5 allows about 0.33, 0.53 and 0.25, so 2 and 5 agents would miss 0.50. Long items and long messages
get more chances at a high value. An old strong match can hold a shown line for its whole stay. Recall and display change
together, so the score alone does not separate them; the probe counts of returned and shown facts will.

Amendment to R9 (made after the unit tests, before D13 was ranked offline or scored on any run): "zero spread: no match"
is replaced by "zero spread: strength 0". Two existing tests failed because a store whose candidates all match equally,
such as one with a single old item, recalled nothing. Such items pass the plain thresholds and are now recalled, after
those that stand out above their sentence's mean.

## R10. Centred meaning match, and no lost turns (D14; picked with offline ranking, before D14 was built or scored)
Rule 1: the mean of all sentence vectors of the candidate pool is subtracted from item and cue sentence vectors, which
are then renormalised. An item's embedding relevance is its best sentence pair, as in R8. Ranks kept per cue: 50.
Rule 2: an item already taken does not use up a list's turn; the list gives its next item instead.
Floor: 0.6 was set for plain cosines and does not carry over. The offline lists had none, so D14 has none either.
Base: D12 (display, keyword ranking, budget, stay unchanged). No new constant.
How picked: best of many on the same practice and dev6 rows, so its offline gain is optimistic. List every variant:
sharetest (20 sharing rules x R8/centred), turnorder2 (5 more x 2), rerank_var (max, meanq, max_c, meanq_c, z_max,
z_mean, whole_q), hubtest (dropped), position controls (cenpos, cenpos2, turnorder2).
Weak points: 5 agents stay very low offline (8/96; 0/96 with the callback moved to the middle). Newest-first rules
score higher there only because our generator makes the callback the newest message; not used for that reason.
Without a floor, a message that refers to nothing old still fills all its places. Some cues kept their R8 list.
Offline: 60 ranks per cue and an inferred pool; the build keeps 50 and uses the real pool.
Offline numbers (wanted fact among the 10 recall places; 2/3/5 agents of 48/72/96 rows; not recall scores):
callback newest | middle | oldest | dev6 as recorded, of 110 (all 4 runs)
D12 today:                7/20/4  | 7/17/2  | 7/16/0  | 87
centring only:            12/20/4 | 11/17/4 | 11/16/0 | 85
no lost turn only:        8/29/4  | 9/23/0  | 9/23/0  | 89
both (this rule):         17/29/8 | 18/23/0 | 17/23/0 | 87
Cutting the centred lists to 50 per cue, as the build does, gives the same table as 60.
Cutting every list to 10 per cue, as recall_cues does today (top_k), also gives the same table for the no-lost-turn rules.
Choice: both rules together, for the practice rows; on dev6 they equal D12 (87 of 110), so dev6 gives no support for a gain.
No lost turn alone is 2 rows better on dev6 (89) but lower on the practice rows with 2 and 5 agents.
List gates passed before the choice: 9 of 9 practice runs, 4 of 4 dev6 runs, every recall event rebuilt.
Variant tables: r10_offline/ (sharing rules on practice and dev6, turn orders on both).

## Update to the list of numbers, at D14 (1771182)
Written after D14 was scored; read from the code, no rule changed. The D9 list above holds except for these rows:
| number | at D14 | note |
|---|---|---|
| wm_turnover_share 0.5, wm_turnover_show_share 0.5 | unchanged, still the flag's only own settings | choices; dev6 scores are sensitive to both |
| recall_semantic_min_sim 0.6 | read and passed on, but not used by the flag's recall | R10 dropped it: it was set for plain cosines |
| recall_relevance_floor 0.1 | cuts the keyword ranking only | can depend on message length, still open |
| embedding text cut 2000 characters | now applies to one sentence, not to a whole message | only a single sentence longer than that loses its end |
| 50 best | ranks kept per cue, then cut to the recall budget of 10 | no effect while the budget is below 50 |
| 1e-9 | guards a division by zero | not a tuning number |

Also fixed in the path: a sentence ends at . ! or ? followed by white space, or at a line break (R7). Text without
these marks counts as one sentence, so the matching depends on punctuation.
