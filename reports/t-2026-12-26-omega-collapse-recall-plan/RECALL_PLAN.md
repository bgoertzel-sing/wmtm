# Recall plan

## Summary
Forecast: this design is expected to fail the target of 0.50 used in every group. At most 85 of 216 planted facts are found at the callback read (15 recalled items, under the character limit). D2l (7/24), D5s (12/48) and D5l (5/48) are below 0.50 even if every found fact were used. D3l (12/24) and D2s (15/24) leave little or no room for loss and will probably miss too. Only D3s (34/48) could pass. It is also expected to fail its own dev6 check (pass rule 3), and so to fail as a design whatever the practice scores say: on 110 natural old facts it finds 8 in the first 10 places, where the current rules (D12 to D14) find 85 to 89 in the M3 offline count. The cause is that this plan drops the keyword ranking.

These counts are facts found, not facts used. Used can only be lower, because a found fact must also survive the excerpt and still be shown at the next read.

Decision needed: whether to build at all, given this forecast. I recommend not building it as written. For comparison, the best design so far (D14) gets the fact used in 13 of 216 callbacks, and perfect recall would give 212, so recall is the main loss.

The plan is one approach: recall more items, show each as the one sentence that matched, let all new messages compete on one score that ignores their place, and keep each recalled line for two reads. Total characters shown stay at 6000.

Encoder: bge-small, as now. The licensed alternatives, all-mpnet-base-v2 (Apache-2.0) and bge-base-en-v1.5 (MIT), both as int8 versions made on this machine with PyTorch dynamic quantization, missed the rule set before those versions were counted: at least 5 more facts than bge-small on the four short runs. They gave -2.0 and +2.6 of 72. The encoder in the earlier version of this plan, multi-qa-mpnet-base-dot-v1, states no licence and is out of the design.

## The approach (A2): one score for all new messages, short excerpts, lines kept for two reads
Losses it removes, measured on the nine runs (216 pairs):
1. Sharing. The callback message's own top 10 holds the fact in 137 pairs; once all new messages share 10 places, it is there in 67 with one score and in 61 with equal turns in random order (bge-small, speaker label removed). One score is the better of the two but recovers little of this loss.
2. Showing. D14 showed the fact at the callback read in 36 pairs, and at both that read and the next in 13. In 22 of the 23 lost pairs the item was still held: its line went to something else.

Evidence against generality: dev6 is the only data here whose old facts our generator did not plant. There the current design, with keywords, does far better than this plan:

| dev6, 110 pairs | Fact found or used |
|---|---|
| D12 to D14 rules, offline, first 10 places (M3 RULES.md, R10) | 85 to 89 found (D14's rule: 87) |
| D10, full replay (M3 DESIGNS.md) | 65 recalled, 57 used |
| This plan, offline, first 10 places | 8 found |

The dev6 asking messages share rare words with the old record, so the keyword ranking finds them; this plan has none. That favours keywords on dev6, but people do repeat rare words when they refer back, so it is a real loss and not only an artefact. The practice callbacks do not share such words, so the practice runs cannot show it. The argument for this plan therefore covers only references made in other words; it does not hold for conversations in general.

Rules, in order, at each read:
1. Cues: every message heard since the agent's previous read. The agent's own query is not a cue.
2. Match: remove the "[round N] NAME:" label from cue and stored messages; split them into sentences; embed; subtract the mean stored-sentence vector; an item's score for a cue is its best sentence pair.
3. Leave out items already held.
4. Share: all (cue, item) pairs compete on one scale: the pair's score minus the mean score of that cue's 50 best items. An item counts once, with its best pair. A message's place, speaker and age do not enter the score. Items are taken until B items are recalled or their lines, at their real length, fill half of the room left for recalled lines; at least one item is always taken. That room is 6000 characters minus the newest messages' lines (250 each). Half, because each line is kept for two reads.
5. Excerpt: a recalled item's line is the sentence that best matches the cue of the pair that recalled it, not the opening of the message and not the best match over all cues. Counted with bge-small on the planted items, 216 pairs, speaker label still embedded: the callback's own best sentence holds the fact in 215, the best over all cues in 188.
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
| The words "Moderator question:" | no rule looks for them, but they are part of the message text and stay in what is embedded, so they can still affect the match. The reworded-callback replay in A4 tests this; a design that depends on them fails |
| Callback's place | all new messages compete on one score; position is not an input |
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
- Turn order: earlier counts of mine gave the newest message the first turn, which is the fault this check exists for. The counts for turns used now are means over random orders. The chosen rule, one score, has no turn order.
- The label and dev6: with the speaker label embedded, one score recalled 14 of the 110 old facts; without it, 8. The label therefore explains only 6 pairs of the gap to D14's 87. The main cause is the dropped keyword ranking. The build is expected to fail pass rule 3 below by a wide margin. The rule is kept: a design that loses natural old facts the current one finds should not pass.
- The callback's wording (diagnosis, bge-small, speaker label removed, five short runs, 120 pairs, first 10 places): with the opening words "Moderator question:" kept, one score recalls 51 and turns 48.7; with them removed, 61 and 82. So these words do not help the callback. But without them turns do much better than one score, almost all of it on the 5-agent run D5s_1: 28.0 against 8 of 48. This is the main known weakness of one score with 5 agents. It was seen before the sharing rule was applied to the label-free counts, and the rule was not changed because of it.
- Pass rule (thresholds chosen before any build):
  1. Moved callback: with the callback placed 2nd, 3rd and last, the pooled used count of each group falls by no more than 10% of its pairs against the unmoved replay.
  2. Reworded callback ("Moderator question:" removed) and moved fact, each on its own: the same limit, 10% of each group's pairs. A larger fall in the reworded replay means the design depends on those words, and it fails.
  3. dev6: the build recalls the old fact at least as often as D14 on the same 110 pairs (expected to fail: 8 against 87 found offline; no full D14 replay of dev6 was found in the kept logs, so the build must first make one), both over all pairs and over those where the asking message is not the newest.
  4. Failing any one fails the design, whatever the practice scores say.

## Kept-back runs: what was read (D3l_1, D5l_2, D5s_2)
- The plan files. Copies of the three files are in two of my omega-collapse checkouts, made on 24 December 17:14 and 25 December 09:24 UTC. I did not open them. The recorded read time of all six copies equals their write time, and this disk setting records the first read after a write, so I take them as unread since checkout. File times do not show reads through git. A search of my command log found no such read, but the log may not hold every command in full.
- Scripts. A text search of the Python and shell scripts in my R1 and M3 scratch folders found none that names the plans folder, the run list or its generator. Those that search the practice folder with a pattern look for run folders (D*) or transcripts; neither checkout has a run folder for these three. The scripts committed with this plan name neither the plans folder nor these runs.
- The generator. `tools/memgen/practice_plans.py` writes those plans, so it may contain their facts. It was read by a checksum listing (25 December 09:24:50), by a search that printed file names only (25 December 19:16:20), and by my search for the word "plans" (26 December 09:08:50), which printed path, usage and code lines and no fact.
- To be judged by the reviewer: on 25 December, about 09:24, I read `README_batch2.md` at omega-collapse 87f0c20. Its entry on D3l_1, "planted fact refused", quotes the run console. That quote may hold D3l_1's planted fact or its position. While checking today I looked at the entry only with quotes and digits masked, so I cannot say whether it does. Designs D12 to D14 and this plan were written after that read. If the quote does give the fact away, D3l_1 is no longer a clean check run.

## Where the build changes D14
| Rule | Place in D14 | Now | Change |
|---|---|---|---|
| Cues | `wmtm/api.py`, turnover branch of the recall step | every new message, but the current message is moved to the front | keep the messages, drop the move to the front: it favours the newest message |
| Match and share | `recall_bridge.recall_cues` | each cue has a keyword ranking and an embedding ranking, taking turns | embedding only; all (cue, item) pairs compete on one score, the pair's score minus the mean of that cue's 50 best items (rule 4). Why no keywords: with equal turns in random order and the label still embedded, keyword-only recalled 6 of 216 in the first 10 places, embedding-only 72. That is practice data only; on dev6 dropping keywords is what loses the old facts (8 found against 87 of 110) |
| Label | text given to `embed_index` for cues and stored messages | the "[round N] NAME:" label is embedded with the first sentence | strip it before embedding; the shown line keeps it (rule 5) |
| Encoder | `embed_index.MODEL_NAME`, `MODEL_REVISION` | bge-small | no change |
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

Measured on this machine, 1 CPU thread, one sentence per call, 144 sentences from three runs. The int8 models were made here with PyTorch dynamic quantization, per-channel weights on the Linear layers:

| Encoder | Licence | Mean ms per encoding | Peak memory | D5l read, mean / 95th percentile |
|---|---|---|---|---|
| bge-small-en-v1.5, revision 5c38ec7c (now, and this plan) | MIT | 32.2 | 579 MB | 9.5 s / 18.5 s |
| all-mpnet-base-v2, int8, revision e8c3b32e | Apache-2.0 | 30.1 | 1420 MB | 8.9 s / 17.3 s; 4.5 s / 8.7 s if one vector serves both uses |
| bge-base-en-v1.5, int8, revision a5beb1e3 | MIT | 29.6 | 1343 MB | 8.8 s / 17.0 s |

The read times are encodings times the mean, not timed reads. Each new sentence is encoded twice, as stored text and as a cue with a prefix (`embed_index.py`); all-mpnet needs no prefix. Peak memory of the int8 models includes loading the normal model first.

What can help is embedding each message when it is written to the journal (`PettaJournal.append`), not at the read. A D5l message has 18 sentences on average and 26 at the 95th percentile: about 1.7 s with bge-small. This only helps a bot that writes each message as it arrives. The test harness does not: it queues the other agents' messages and writes them just before the read (`wmtm_memory.py`, `_flush`). In the reference Iter adapter (`adapters/iter_transformation.py`) `observe` and `context_for` also run in the same step, just before the LLM call, so it shows no gap to use either. The deployed bots were not checked. wmtm already has a pattern for a detached worker that a read never waits on (`wmtm/pc_shadow.py`); embedding could run that way, with a fallback for messages not embedded yet. This was not built or timed.

How the encoder was chosen (26 December, UTC):
- Rule 2, 08:18: another encoder replaces bge-small only if it recalls at least 5 more facts over D2s_1, D2s_2, D3s_1 and D3s_2 (72 pairs) and is no worse on the two dev6 runs R_s0 and R_s1 (48 pairs). It was first written for int8 multi-qa-mpnet.
- 09:09: the same rule was set for the two licensed encoders, before any count of all-mpnet and before any int8 or label-free count of bge-base. Normal bge-base counts with the label, on D2s_1, D2s_2 and D3s_1, had been seen.

Outcome, speaker label removed, equal turns, first 10 places:

| Encoder | Four short runs (72) | dev6, two runs (48) | D5s_1 (48), not used to choose |
|---|---|---|---|
| bge-small | 34.1 | 0.0 | 14.6 |
| all-mpnet, int8 | 32.1 | 0.7 | 14.4 |
| bge-base, int8 | 36.7 | 2.6 | 9.2 |

Neither gains 5, so bge-small stays, with no download and no change of model. The licensed encoders were not counted on the long runs, because the rule had already dropped them. The earlier version of this plan used int8 multi-qa-mpnet-base-dot-v1 (49.9 of 72). Its model page states no licence, so it is out.

## Numbers that may be tuned on the nine runs (A7)
| Number | Range | Start |
|---|---|---|
| B, most new recalled items per read | 8, 10, 12, 15 | 12 |
| Longest recalled line, characters | 250, 300, 350 | 300 |

Known bias: every planted fact sits in a sentence of at most 62 characters, so the practice runs cannot show the harm a short line does to longer facts (about one sentence in ten is over 240 characters in the two runs measured). dev6 recall cannot show it either, because it counts the recalled item and not the text of its line. So the plan reports, for each line length, the share of recalled lines whose sentence was cut, on the practice runs and on dev6, and a length that cuts more than 10% of them is not taken. The 10% is this plan's choice, made before any build. Over all sentences, not only recalled ones, a limit of 250 cuts 19% on dev6 and 11% on the practice runs, and 300 cuts 9% and 4%.

Everything else is fixed by this plan. Final commit: the setting with the highest pooled share used in its worst group; ties go to the smaller B, then the shorter line. Every setting run is reported.

## Time limit and early failure (A8)
At most 72 h from assignment. It counts as failed early, and the build stops, if any of these holds:
- dev6 comes first: pass rule 3 fails at the starting numbers. This is expected (8 against 87 of 110 found offline), so a build of this plan as written would probably stop here;
- after the first two runs (D2s_1, D3s_1) at the starting numbers, used is not above D14's on the same runs;
- the moved-callback check fails on those two runs;
- embedding takes longer than in D14 on the same reads of D5l_1, timed in real seconds on one CPU thread (the replays count clock calls, so they cannot show it).

There is no fallback design or encoder: bge-small is the plan's only encoder, and a failed test ends the build.

An earlier draft set 5 s for the 95th-percentile read of D5l_1. The present encoder misses that too (about 18 s estimated), so the limit would stop any build, sound or not, and it was replaced after the timings were seen. The problem it pointed at remains: WMTM skips its full cycle after 15 s and its heavy phases after 20 s (`cycle_budget`, `time_budget` in `wmtm/api.py`), so in long 5-agent talks recall may be skipped on slow machines, in D14 as well as in this plan.

## Forecast against 0.50 (A6)
Facts recalled at the callback read with bge-small and one score, speaker label removed, items already held left out, lines of about 170 characters filling the free room. These are ceilings for used, not forecasts of it: the build fills by real line lengths, the excerpt can miss the fact, and the line must survive to the next read.

| Group | D14 used | B 10 | B 12 | B 15 |
|---|---|---|---|---|
| D2s | 4/24 | 11/24 (0.46) | 12/24 (0.50) | 15/24 (0.62) |
| D2l | 1/24 | 6/24 (0.25) | 6/24 (0.25) | 7/24 (0.29) |
| D3s | 7/48 | 30/48 (0.62) | 31/48 (0.65) | 34/48 (0.71) |
| D3l | 1/24 | 12/24 (0.50) | 12/24 (0.50) | 12/24 (0.50) |
| D5s | 0/48 | 12/48 (0.25) | 12/48 (0.25) | 12/48 (0.25) |
| D5l | 0/48 | 4/48 (0.08) | 5/48 (0.10) | 5/48 (0.10) |
| All | 13/216 | 75/216 | 78/216 | 85/216 |

Expected against 0.50, from B 15. Fail, because the ceiling itself is below 0.50: D2l, D5s, D5l. Likely to fail, because the ceiling is under 0.65 and some recalled facts will be lost before they are used: D2s, D3l. Could pass: D3s. So the target of 0.50 in every group is expected to be missed. The 0.65 line is my judgement; how many recalled facts get lost cannot be counted offline.

Equal turns instead of one score gives 79.2 of 216 at B 15. It is better on D5s (16.1 against 12) and worse on D3s (29.1 against 34), and it would fail the same three groups.

For comparison only, B 15 with int8 multi-qa-mpnet-base-dot-v1 (**not allowed: no stated licence**) beside bge-small. Same counting; the figures for turns are means over 100 random orders:

| Group | bge-small, one score (this plan) | multi-qa-mpnet, one score (not allowed: no stated licence) | multi-qa-mpnet, equal turns (not allowed: no stated licence) |
|---|---|---|---|
| D2s | 15/24 (0.62) | 19/24 (0.79) | 19.0/24 (0.79) |
| D2l | 7/24 (0.29) | 16/24 (0.67) | 18.0/24 (0.75) |
| D3s | 34/48 (0.71) | 39/48 (0.81) | 35.0/48 (0.73) |
| D3l | 12/24 (0.50) | 14/24 (0.58) | 14.0/24 (0.58) |
| D5s | 12/48 (0.25) | 28/48 (0.58) | 33.4/48 (0.70) |
| D5l | 5/48 (0.10) | 12/48 (0.25) | 19.3/48 (0.40) |
| All | 85/216 | 128/216 | 138.8/216 |

The sharing rule picked equal turns for multi-qa-mpnet. D5l misses 0.50 with either encoder, even if every fact found were used. With multi-qa-mpnet it is the only group whose ceiling is below 0.50; with bge-small, D2l and D5s are below it too. So that encoder would raise the ceilings, but the target of 0.50 in every group would still be missed.

Why 5 agents are harder: each read brings 6 to 8 new messages on average (up to 17), so more messages compete for the places, and the new messages themselves take more of the characters. In the long runs each read also brings about 148 new sentences, so there is far more stored text to outrank the fact.

dev6: without the speaker label, bge-small with one score recalls 8 of 110 old facts in the first 10 places. These pairs were found by shared key words, and nobody planted them. The current rules, with the keyword ranking, find 85 to 89 of the same 110 offline (D14's rule: 87), and D10's full replay recalled 65 and used 57. So I expect this plan to fail pass rule 3, both over all pairs and over those where the asking message is not the newest (8 of 82 found), and therefore to fail as a design even if a practice group reaches 0.50.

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
The plan uses the first column. The int8 mpnet columns (multi-qa-mpnet, no stated licence) are kept only as a record.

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

Sharing rule, written at 08:09 UTC on 26 December: with the chosen encoder take the way that recalls more in the first 10 places over all practice runs counted; if they differ by less than 5 pairs, take one score. The rule did not say whether held items are left out, and the two readings disagreed on the five short runs. I fixed it to "left out", as the plan does, after seeing those and before the long runs. With bge-small over nine runs, one score recalls 75.0 and turns 70.4 with held items left out, and 67.0 against 61.4 over all items. Both readings pick one score. The earlier version of this plan picked turns, because its encoder was int8 mpnet (128.4 against 120.0).

Rerankers, run D2s_1 only (12 pairs), best rule that ignores cue order: MiniLM on messages 2, MiniLM on sentences 2, bge-reranker-base 2, plain cosine on the same pool 4. One run is too few to rule rerankers out in general.

Counted as a diagnosis, never a candidate: cues holding a question first gives 33/48, 60/72, 56/96. All 216 callbacks hold a question; of the other messages, 724 of 7018 have a question mark (27 to 30 percent in D5l_1 and D2l_2; counted by the reviewer). So this largely reads the form of the callback, which the order bans.

## Check for dependence on the callback's place (A4), data
The callback is the newest message cue in 216 of 216 practice pairs, so the practice runs alone cannot expose a newest-message rule. In dev6, whose old facts nobody planted, it is the newest in only 26 of 110 pairs.
