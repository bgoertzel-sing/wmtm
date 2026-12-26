# Recall plan

## Summary
The best design so far (D14) gets the planted fact used in 13 of 216 callbacks. With perfect recall it is 212 of 216, so recall is the main loss.

The plan is one approach: recall more items, show each as the one sentence that matched, let the new messages take turns in choosing items, in an order that does not depend on their place, and keep each recalled line for two reads. Total characters shown stay at 6000. No rule looks at who asked or how the message is worded. The order of the turns comes from a hash of each message's text. That matters: when the newest message goes first, D5 recalls 20 of 96 facts in 10 places, and 4 of 96 with the oldest first (earlier count, bge-small, speaker label still embedded).

Encoder: an int8 version of multi-qa-mpnet-base, about as fast as the present bge-small (30.0 against 32.5 ms per sentence) but with a higher memory peak (1418 against 576 MB). Two written rules decided it; section A5 gives them, when each was written and what had been seen by then. Its model page states no licence, so its use needs your yes. The fallback is bge-small.

Forecast: with int8 mpnet about 139 of 216 facts are recalled at the callback read under the character limit. Below 0.50 even at that ceiling: D5l. Likely to fail: D3l. Could pass: D2s, D2l, D3s, D5s. On natural old facts (dev6) I expect little.

Not settled by offline counting: these counts show whether the fact is recalled, not whether it is used. Used can only be lower.

## The approach (A2): turns without a place, short excerpts, lines kept for two reads
Losses it removes, measured on the nine runs (216 pairs):
1. Sharing. The callback message's own top 10 holds the fact in 137 pairs; after all new messages share 10 places equally, in random turn order, it is there in 61 (bge-small, speaker label removed, mean over random orders).
2. Showing. D14 showed the fact at the callback read in 36 pairs, and at both that read and the next in 13. In 22 of the 23 lost pairs the item was still held: its line went to something else.

Rules, in order, at each read:
1. Cues: every message heard since the agent's previous read. The agent's own query is not a cue.
2. Match: remove the "[round N] NAME:" label from cue and stored messages; split them into sentences; embed; subtract the mean stored-sentence vector; an item's score for a cue is its best sentence pair.
3. Leave out items already held.
4. Share: each cue ranks the items by its own score. The cues take turns, one item each, skipping items already taken. The order of the turns is the order of the SHA-1 hash of each message's text without its label, so a message's place, speaker and age do not enter it. Items are taken until B items are recalled or their lines, at their real length, fill half of the room left for recalled lines; at least one item is always taken. That room is 6000 characters minus the newest messages' lines (250 each). Half, because each line is kept for two reads.
5. Excerpt: a recalled item's line is the sentence that best matches the cue whose turn recalled it, not the opening of the message and not the best match over all cues. Counted with bge-small on the planted items, 216 pairs, speaker label still embedded: the callback's own best sentence holds the fact in 215, the best over all cues in 188.
   Form of the line: the message's round and speaker label, " … ", then the sentence; if the sentence opens the message, label and sentence with "…" at the end. A sentence that is too long is cut at its end and gets "…". The label counts towards the line length (at most 22 characters in the two runs checked). The label is needed: the scorer only accepts a line that starts as the message starts. Checked with the unchanged scorer functions on D2s_1 and D3s_1: bare sentences from later in a message counted in 0 of 200 cases, labelled lines mapped to their own message, and only to it, in all 325.
6. Keep: a recalled item keeps its line at the agent's next read as well.
7. Total characters shown stay at 6000. Only the number of lines and their length change.

Credit for outside methods:
- Matching and showing small text units instead of whole messages: "Dense X Retrieval: What Retrieval Granularity Should We Use?", arXiv 2312.06648. Its abstract reports that fine-grained units such as propositions (single facts in self-contained wording) retrieve much better than passages, and that prompts built from such units help answers under a fixed computation budget. This plan uses plain sentences, because making propositions needs another model, so the paper supports the direction, not the size of any gain here.
- Subtracting the mean vector: "All-but-the-Top: Simple and Effective Postprocessing for Word Representations", arXiv 1702.01417. That work is on word vectors and also removes a few top directions; here only the mean is removed, from sentence vectors.

## What it may not use (A3)
| Banned | Why the rules do not use it |
|---|---|
| Code words, topic, data set | matching is by sentence vectors only; no word list |
| MODERATOR | the round and speaker label is removed before embedding, from new and stored messages. Without that the word would reach the match: in the three runs checked all 84 callbacks were embedded as "[round N] MODERATOR: ..." |
| Callback's form | no rule looks for questions |
| Callback's place | the turn order comes from a hash of the text, not from the position |
| Planted positions | the line is the matched sentence; the opening gets no preference |
| Agent count | not an input; more agents means more cues, so fewer places each |

Stated openly: rule 6 (keep a line for two reads) matches the score, which asks for the fact at the callback read and the next one. The general reason for it is that a conversation often returns to a question in the following turn. It gives no help in finding the fact, only in not dropping it, and its share of any gain must be reported separately by a replay with rule 6 off.

## Check (A4), to be fixed before the build
- Move the callback: in a copy of the transcript, swap the callback with the message 1 place, 2 places, or as many places before it as reach the oldest new message of that read. Turn numbers stay in order, the text of both messages is unchanged, and the plant list gets the new callback position. A read with too few new messages uses its oldest place.
- Reword the callback: in a copy of the transcript, remove the opening words "Moderator question:" from every callback. They are part of the message text, so removing the speaker label does not remove them, and a general rule cannot know them.
- Move the fact: replay with the planted sentence moved from the opening to the end of its own message. In all nine runs every planted fact (12 items per run) is in the opening sentence, so a rule that favours openings would look good for the wrong reason.
- dev6: 110 old facts nobody planted; the asking message is the newest in 26.
- Known answers, bge-small, speaker label removed, fact recalled in the first 10 places (not used). dev6:

| Rule | Asking message newest (26) | Not newest (82) | All (110, 2 without a cue) |
|---|---|---|---|
| Equal turns, random order | 0.0 | 5.3 | 5.3 |
| Equal turns, newest first | 0.0 | 6.0 | 6.0 |
| One score | 0.0 | 8.0 | 8.0 |
| Newest message only (banned) | 4.0 | 2.0 | 6.0 |

  dev6 exposes a newest-only rule, but not the milder case of turns that start with the newest message. That case is real: on the practice runs (bge-small, speaker label still embedded) it gives 84 of 216 with the callback first and 54 with it last. So dev6 is not enough, and the moved-callback replay is required. Counts on dev6 are small; a difference of a few pairs means little.
- Turn order: earlier counts of mine gave the newest message the first turn, which is the fault this check exists for. The counts used now are means over random orders. A hash gives one fixed order, so a single run can come out above or below the mean.
- The label and dev6: with the speaker label embedded, one score recalled 14 of the 110 old facts; without it, 8. So part of the dev6 recall came from the label, and dev6 has little power to check this plan. D14 embeds the label, so this plan may lose to D14 on dev6 and fail the rule below. The rule is kept.
- The callback's wording (diagnosis, bge-small, speaker label removed, five short runs, 120 pairs, first 10 places): with the opening words "Moderator question:" kept, one score recalls 51 and turns 48.7; with them removed, 61 and 82. So these words do not help the callback. But without them turns do much better than one score, almost all of it on the 5-agent run D5s_1: 28.0 against 8 of 48. This also speaks for turns, but it was not used to choose them.
- Pass rule (thresholds chosen before any build):
  1. Moved callback: with the callback placed 2nd, 3rd and last, the pooled used count of each group falls by no more than 10% of its pairs against the unmoved replay.
  2. Reworded callback and moved fact, each on its own: the same limit, 10% of each group's pairs.
  3. dev6: the build recalls the old fact at least as often as D14 on the same 110 pairs (no D14 replay of dev6 was found in the kept logs, so the build must first make one), both over all pairs and over those where the asking message is not the newest.
  4. Failing any one fails the design, whatever the practice scores say.

## Where the build changes D14
| Rule | Place in D14 | Now | Change |
|---|---|---|---|
| Cues | `wmtm/api.py`, turnover branch of the recall step | every new message, but the current message is moved to the front | keep the messages, drop the move to the front: it favours the newest message |
| Match and share | `recall_bridge.recall_cues` | each cue has a keyword ranking and an embedding ranking, taking turns | embedding only; cues take turns in the hash order of rule 4. Why no keywords: with equal turns in random order and the label still embedded, keyword-only recalled 6 of 216 in the first 10 places, embedding-only 72 |
| Label | text given to `embed_index` for cues and stored messages | the "[round N] NAME:" label is embedded with the first sentence | strip it before embedding; the shown line keeps it (rule 5) |
| Encoder | `embed_index.MODEL_NAME`, `MODEL_REVISION` | bge-small | set WMTM_EMBED_MODEL and WMTM_EMBED_MODEL_REVISION, and cache the model first (nothing is downloaded at run time). QUERY_PREFIX is a constant written for the bge models: for mpnet it must be empty, and one vector per sentence then serves both uses. The int8 conversion (section A5) is new code in `embed_index._get_model`; the settings alone would load the normal, slow mpnet. The vector cache is keyed by a hash of the text alone, with no model name (`embed_index._h`, `EmbedIndex`), so an old cache would mix 384- and 768-number vectors: the build must store the model name and revision with the cache and rebuild it when they differ. Test: open a bge-small cache with the new model |
| Leave out held items | `recall_cues(include_held=...)` | True | False |
| Number recalled | `recall_budget` | 10 | B; still counts all recall paths of the cycle |
| Excerpt | `context.render_ranked`, `_clip` | up to 600 characters, opening always kept | recalled items: label, " … " and the sentence that won the match (rule 5); `recall_cues` has to return that sentence |
| Keep for two reads | `context_rel["stay"]` | held items are ordered by recall place | items recalled at this read and the previous one come first in `stay`; nothing else enters it |
| Number of lines | `context.render_ranked` | at most `context_max_items` (15) lines, half of them for recalled items; each line gets an equal share of the characters, at least 250 | with the flag on, no line cap for recalled items: they are limited by characters only (rule 4), and each takes its real length up to the limit. The 6000-character total stays |

The flag stays off by default. With it off, output must be byte-identical to main.

## Limits and cost (A5)
Cannot find: a fact whose sentence shares no meaning with any new message; a fact that needs two stored messages together; a fact crowded out when many new messages arrive at once.

Room for lines: 6000 characters in all, newest messages at 250 characters each, each recalled line kept for two reads. A line has its real length, at most 300. The mean over all sentences is 168 characters with the label on dev6 and 163 on two practice runs, so about 170 is used for the estimates here.

| New messages in the read | New recalled items that fit at 170 characters | At 300 (every line at the limit) |
|---|---|---|
| 3 | 15 | 8 |
| 6 | 13 | 7 |
| 9 | 11 | 6 |
| 17 | 5 | 2 |

So 5-agent runs have both the most new messages and the least room.

Sentences to embed per read (new messages only; stored vectors are kept):

| | D2s | D3s | D5s | D2l | D3l | D5l |
|---|---|---|---|---|---|---|
| mean | 6 | 14 | 14 | 54 | 39 | 148 |
| 95th percentile | 9 | 32 | 24 | 126 | 73 | 288 |

Measured on this machine, 1 CPU thread, one sentence per call, 144 sentences from three runs:

| Encoder | Mean ms per encoding | Peak memory | D5l read, mean / 95th percentile |
|---|---|---|---|
| bge-small (now) | 31.8 | 575 MB | 9.4 s / 18.3 s |
| multi-qa-mpnet-base | 102.3 | 851 MB | 30.3 s / 58.9 s; 15.2 s / 29.5 s if one vector serves both uses |
| bge-base | 105.3 | 852 MB | 31.2 s / 60.7 s |
| int8 mpnet, per channel (this plan) | 30.0 | 1418 MB | 8.9 s / 17.3 s; 4.4 s / 8.6 s if one vector serves both uses |

The read times are encodings times the mean, not timed reads. Each new sentence is encoded twice: as stored text, and as a cue with a prefix (`embed_index.py`). mpnet has no prefix, so there one vector could serve both. All four take longer than 5 s at the 95th percentile, the present encoder included; section A8 says what follows from that. Batches of 32 hardly help (rough test on a busy machine, CPU ms per sentence: mpnet 93.7 to 93.5, bge-small 29.0 to 24.5).

What can help is embedding each message when it is written to the journal (`PettaJournal.append`), not at the read. A D5l message has 18 sentences on average and 26 at the 95th percentile: about 1.7 s for bge-small, 5.5 s for bge-base, 5.3 s for mpnet as coded or 2.7 s with one vector for both uses. This only helps a bot that writes each message as it arrives. The test harness does not: it queues the other agents' messages and writes them just before the read (`wmtm_memory.py`, `_flush`). In the reference Iter adapter (`adapters/iter_transformation.py`) `observe` and `context_for` also run in the same step, just before the LLM call, so it shows no gap to use either. The deployed bots were not checked. wmtm already has a pattern for a detached worker that a read never waits on (`wmtm/pc_shadow.py`); embedding could run that way, with a fallback for messages not embedded yet. This was not built or timed.

A second way is an int8 version of mpnet (PyTorch dynamic quantisation). In a rough test on a busy machine it took 29.1 CPU ms per sentence against 97.1 for the normal model, about the cost of bge-small (29.0 in a similar rough test). It is not the same encoder in effect: of each sentence's 10 nearest neighbours only 4.25 on average stayed the same (128 sentences). So the mpnet recall counts in this plan do not apply to it, and its recall has to be counted on its own. On D5s_1 it recalled 6.7 of 48 facts in the first 10 places, against 10.0 for bge-small and 22.7 for normal mpnet (equal turns, random order), so it is rejected. With per-channel weights int8 stays closer to normal mpnet (6.13 of 10 neighbours shared, 27.8 CPU ms per sentence in the same rough test). On D5s_1 it recalls 12.1 of 48 in the first 10 places and 20.7 in the first 15, against 10.0 and 14.0 for bge-small. All recall counts in this paragraph and in rules 1 and 2 as first applied had the speaker label still embedded; the outcome below does not. How the encoder is chosen, with the time each rule was written (26 December, UTC):
- Rule 1, 08:06, before any D5s_1 or dev6 count of a new encoder: a model about three times as slow is taken only if it recalls at least 5 more of the 48 facts of D5s_1 than bge-small in the first 10 places, and is no worse on dev6. bge-base fails (+4.6). Normal mpnet passes the first part (+12.7).
- Normal mpnet still cannot run inside the read: about 59 s for a 95th-percentile D5l read as the code stands, 29.5 s with one vector per sentence, while the bots' transform is cut off after 30 s. It would need a separate process that embeds between reads.
- Rule 2, 08:18, for per-channel int8 mpnet, which rule 1 does not cover. It was written after its D5s_1 count (+2.1) and before any other: it replaces bge-small only if it recalls at least 5 more facts pooled over D2s_1, D2s_2, D3s_1 and D3s_2 (72 pairs), and is no worse on the dev6 runs counted. Otherwise bge-small stays. The dev6 part turned out to have no power: on the two dev6 runs it is counted on, bge-small recalls 0 of 48 without the label, so no encoder can be worse. The choice therefore rests on the practice runs.

Outcome, speaker label removed, equal turns, first 10 places: int8 mpnet recalls 49.9 and bge-small 34.1 of the 72 facts in the four short runs, so rule 2 takes per-channel int8 mpnet. Timed again with little else running, it takes 30.0 ms per encoding against 32.5 for bge-small in the same session. Its peak memory is 1418 MB against 576 MB, partly because the normal model is loaded first and then converted; how much stays in use afterwards was not measured.

Model: sentence-transformers/multi-qa-mpnet-base-dot-v1, revision 17997f24dca0df1a4fed68894fb0e1e133e60482, made int8 at load time with PyTorch dynamic quantisation, per-channel weights (`per_channel_dynamic_qconfig`) on the Linear layers, no query prefix, so one stored vector per sentence serves both as stored text and as cue. New download of 438 MB, no new data, CPU only. Its model page states no licence. If that rules it out, the fallback is bge-small as used now; nothing else in the plan changes. It stores 768 numbers per sentence (bge-small now: 384). With one vector per sentence, as planned, the estimate for a D5l read is 4.4 s on average and 8.6 s at the 95th percentile (table above).

## Numbers that may be tuned on the nine runs (A7)
| Number | Range | Start |
|---|---|---|
| B, most new recalled items per read | 8, 10, 12, 15 | 12 |
| Longest recalled line, characters | 250, 300, 350 | 300 |

Known bias: every planted fact sits in a sentence of at most 62 characters, so the practice runs cannot show the harm a short line does to longer facts (about one sentence in ten is over 240 characters in the two runs measured). dev6 recall cannot show it either, because it counts the recalled item and not the text of its line. So the plan reports, for each line length, the share of recalled lines whose sentence was cut, on the practice runs and on dev6, and a length that cuts more than 10% of them is not taken. The 10% is this plan's choice, made before any build. Over all sentences, not only recalled ones, a limit of 250 cuts 19% on dev6 and 11% on the practice runs, and 300 cuts 9% and 4%.

Everything else is fixed by this plan. Final commit: the setting with the highest pooled share used in its worst group; ties go to the smaller B, then the shorter line. Every setting run is reported.

## Time limit and early failure (A8)
At most 72 h from assignment. It counts as failed early, and the build stops, if any of these holds:
- after the first two runs (D2s_1, D3s_1) at the starting numbers, used is not above D14's on the same runs;
- the moved-callback check fails on those two runs;
- embedding takes longer than in D14 on the same reads of D5l_1, timed in real seconds on one CPU thread (the replays count clock calls, so they cannot show it).

An earlier draft set 5 s for the 95th-percentile read of D5l_1. The present encoder misses that too (about 18 s estimated), so the limit would stop any build, sound or not, and it was replaced after the timings were seen. The problem it pointed at remains: WMTM skips its full cycle after 15 s and its heavy phases after 20 s (`cycle_budget`, `time_budget` in `wmtm/api.py`), so in long 5-agent talks recall may be skipped on slow machines, in D14 as well as in this plan.

## Forecast against 0.50 (A6)
Facts recalled at the callback read, taking turns, speaker label removed, items already held left out, lines of about 170 characters filling the free room. Each figure is the mean over 100 random turn orders. These are ceilings for used, not forecasts of it: the build fills by real line lengths, the excerpt can miss the fact, and the line must survive to the next read.

With int8 mpnet, the plan's encoder:

| Group | D14 used | B 10 | B 12 | B 15 |
|---|---|---|---|---|
| D2s | 4/24 | 19.0/24 (0.79) | 19.0/24 (0.79) | 19.0/24 (0.79) |
| D2l | 1/24 | 15.8/24 (0.66) | 17.0/24 (0.71) | 18.0/24 (0.75) |
| D3s | 7/48 | 33.9/48 (0.71) | 35.0/48 (0.73) | 35.0/48 (0.73) |
| D3l | 1/24 | 12.7/24 (0.53) | 14.0/24 (0.58) | 14.0/24 (0.58) |
| D5s | 0/48 | 27.4/48 (0.57) | 33.0/48 (0.69) | 33.4/48 (0.70) |
| D5l | 0/48 | 19.3/48 (0.40) | 19.3/48 (0.40) | 19.3/48 (0.40) |

Expected against 0.50, from B 15. Fail, because the ceiling itself is below 0.50: D5l. Likely to fail, because the ceiling is under 0.65 and some recalled facts will be lost before they are used: D3l. Could pass: D2s, D2l, D3s, D5s. The 0.65 line is my judgement; how many recalled facts get lost cannot be counted offline.

With bge-small, the fallback:

| Group | D14 used | B 10 | B 12 | B 15 |
|---|---|---|---|---|
| D2s | 4/24 | 13.0/24 (0.54) | 13.0/24 (0.54) | 13.0/24 (0.54) |
| D2l | 1/24 | 3.8/24 (0.16) | 5.0/24 (0.21) | 7.5/24 (0.31) |
| D3s | 7/48 | 26.6/48 (0.55) | 28.0/48 (0.58) | 29.1/48 (0.61) |
| D3l | 1/24 | 10.1/24 (0.42) | 12.0/24 (0.50) | 12.0/24 (0.50) |
| D5s | 0/48 | 16.0/48 (0.33) | 16.0/48 (0.33) | 16.1/48 (0.34) |
| D5l | 0/48 | 1.0/48 (0.02) | 1.5/48 (0.03) | 1.5/48 (0.03) |

Fail: D2l, D5s, D5l. Likely to fail: D2s, D3s, D3l. Could pass: none.

Why 5 agents are harder: each read brings 6 to 8 new messages on average (up to 17), so more messages compete for the places, and the new messages themselves take more of the characters. In the long runs each read also brings about 148 new sentences, so there is far more stored text to outrank the fact.

dev6: without the speaker label, bge-small taking turns recalls 5.3 of 110 old facts in the first 10 places. On the two dev6 runs counted with both encoders, both recall 0 of 48. These pairs were found by shared key words, and nobody planted them. So the practice figures say little about natural old facts, and I expect the plan to recall few of them.

## Upper bound: how to rerun it (A1)
What it is: a measuring aid, not a design. D10 is replayed unchanged, except that at the first read that has heard the callback the planted item is put first in the recall result. Same 60 held items, same recall budget (10). It assumes the right item is known, so it only bounds what better recall could give.

    export OC_TREE=<omega-collapse checkout with tools/memgen> WMTM_TREE=<wmtm at 6458a6b> PY=<python> HF_HOME=<bge-small cache>
    scripts/rerun.sh ref <run dir> <out> && scripts/rerun.sh oracle <run dir> <out>

Expected `SCORE oracle` line, facts used:

| D2s_1 | D2s_2 | D2l_1 | D2l_2 | D3s_1 | D3s_2 | D3l_2 | D5s_1 | D5l_1 | all |
|---|---|---|---|---|---|---|---|---|---|
| 11/12 | 11/12 | 12/12 | 10/12 | 24/24 | 24/24 | 24/24 | 48/48 | 48/48 | 212/216 |

Items that leave early: `scripts/rerun.sh stay <run dir> <out>` with WMTM_TREE at D14 (6458a6b plus the M3 report's evidence/D14.patch).

## Ideas counted
Fact among the first 10 recall places at the callback, bge-small, nine practice runs, 216 pairs. Recalled, not used. Where messages take turns, the figure is the mean over 100 random turn orders. An earlier count let the newest message go first; in these runs that is always the callback, and it raised the base from 72 to 84. Those figures are not used.

These counts were made with the "[round N] NAME:" label still embedded, for the callback "[round N] MODERATOR:". They show which ideas were tried and why most were dropped. They are not evidence for the plan and were not all recounted: the "neediest" and keyword ideas have no label-free count. The decision between turns and one score uses the label-free table further down.

| Idea | Facts of 216 | Verdict |
|---|---|---|
| Equal turns, all items | 72.1 | base |
| Keyword and embedding lists fused per cue, equal turns | 29.4 | rejected |
| One score over all (cue, item) pairs, minus the mean of the cue's top 50 | 79 | small gain |
| Equal turns, held items left out | 80.9 | small gain |
| Held left out, neediest cue first | 83 | about the same |
| Held left out, neediest half of the cues | 86 | small gain, but D3 falls from 39.4 to 37 |
| Held left out, neediest two cues | 82 | about the same |
| Held left out, one score | 92 | best of these with bge-small |

Encoders, equal turns in random order, all items, first 10 places, label also still embedded:

| Run (pairs) | bge-small | mpnet | bge-base | MiniLM-L6 |
|---|---|---|---|---|
| D2s_1 (12) | 3.0 | 8.0 | 4.3 | 4.6 |
| D2s_2 (12) | 8.0 | 9.7 | 6.0 | 6.4 |
| D3s_1 (24) | 12.7 | 16.4 | 16.0 | 9.1 |
| D3s_2 (24) | 13.4 | not counted | not counted | 14.6 |
| D5s_1 (48) | 10.0 | 22.7 | 14.6 | 12.1 |

bge-base misses the rule set beforehand (at least 5 more facts on D5s_1): it gains 4.6. MiniLM-L6 gains nothing over the five short runs together (46.8 against 47.1 of 120). On two dev6 runs it recalls 4.6 of 48 old facts against 6.6 for bge-small. Both are rejected.

### The counts the plan rests on
Speaker label removed, first 10 places, all items, recalled at the callback read, not used. Turns are the mean over random orders.

| Run (pairs) | bge-small, one score | bge-small, turns | int8 mpnet, one score | int8 mpnet, turns |
|---|---|---|---|---|
| D2s_1 (12) | 4 | 4 | 7 | 7.5 |
| D2s_2 (12) | 6 | 6.3 | 9 | 9.5 |
| D2l_1 (12) | 1 | 1 | 7 | 8.5 |
| D2l_2 (12) | 3 | 2.6 | 6 | 7 |
| D3s_1 (24) | 13 | 12.3 | 15 | 15.4 |
| D3s_2 (24) | 16 | 11.5 | 18 | 17.5 |
| D3l_2 (24) | 8 | 7.6 | 14 | 12.2 |
| D5s_1 (48) | 12 | 14.6 | 20 | 25.6 |
| D5l_1 (48) | 4 | 1.5 | 12 | 19.6 |

"One score" means that all (message, item) pairs compete on one scale, the cosine minus the mean of that message's 50 best items. It is related to CSLS in "Word Translation Without Parallel Data", arXiv 1710.04087.

Sharing rule, written at 08:09 UTC on 26 December: with the chosen encoder take the way that recalls more in the first 10 places over all practice runs counted; if they differ by less than 5 pairs, take one score. The rule did not say whether held items are left out, and the two readings disagreed on the five short runs. I fixed it to "left out", as the plan does, after seeing those and before the long runs. Over nine runs, turns recall 128.4 and one score 120.0 with held items left out, and 122.8 against 108.0 over all items. Both readings pick turns.

Rerankers, run D2s_1 only (12 pairs), best rule that ignores cue order: MiniLM on messages 2, MiniLM on sentences 2, bge-reranker-base 2, plain cosine on the same pool 4. One run is too few to rule rerankers out in general.

Counted as a diagnosis, never a candidate: cues holding a question first gives 33/48, 60/72, 56/96. All 216 callbacks hold a question and few other messages do, so this reads the form of the callback, which the order bans.

## Check for dependence on the callback's place (A4), data
The callback is the newest message cue in 216 of 216 practice pairs, so the practice runs alone cannot expose a newest-message rule. In dev6, whose old facts nobody planted, it is the newest in only 26 of 110 pairs.
