# People audit: which frozen turns are messages from people (t-2026-12-23-selfpln-people-audit)

## Summary

andy asked which of the 1,440 frozen turns, and of the 1,108 kept and 40 judge cases, are messages written by a person, and what the real-memory results rest on. His counts are right. In the 1,440 there are 1,143 parser prompts and 17 ingress requests. Of the 280 others, 233 are agent ticks with a WMTM block, 32 are tool results, 4 are canaries, 2 are checkpoints, 2 are copies of one note, and 7 carry a person's message: 2 unique messages, both in s-20261103. The 1,108 kept records match his split exactly: 1,085 parser, 17 ingress, 4 canary and 2 note copies. The 40 judge cases are 39 parser prompts and 1 ingress request. None of the kept or judged turns was written by a person. The parser prompts came from separate one-shot gateway sessions that WMTM never saw as turns.

As a result, Experiment 1 goes from 25 cases to 0, Experiment 2 from 41 pairs to 0, and WP3's real table from 41 pairs to 0: no result in each. WP10's real windows replayed machine turns, so its mechanics stand but no claim about real user turns does. WP4 does not use these turns. Across all of the agent's transcripts I count 54 unique messages from 2 people, Oct 5 to Dec 5. That is too few to support a redraw from the stretches alone, and andy decides the number. Dated corrections are at the top of the affected reports, and a goal-summary text is proposed below. Open: andy's choice of how many validation cases to draw (task 2).

## Code and data refs

- Branch hive/t-2026-12-23-selfpln-people-audit. Base 3d83d7b, rebased onto origin/main 6d984f7 for step 6. Not pushed to GitHub, as the order says.
- Rule: selfpln/harness/people/people_rule.py. Versions: v1 a4c156d, v2 4ab14f2, v3 e57355b, v3.1 1650ba9, v3.2 69ac1bd. Each version was committed before its counts.
- Counts: selfpln/harness/people/count_people.py. Final output (v3.2) is results/people/counts.json and frozen_1440_classes.json at 28970ba. Ids, classes, 16-hex hashes and counts only.
- Corrections: 335c222.
- Tests: results/people/test_people.log (45 made-up-example tests OK), test_harness.log (harness/tests 5 passed), libtests.log (library/run_tests.py 112 passed, 0 failed; PeTTa 76ae601).

## 1. Classes of the 1,440 frozen turns, the 1,108 kept and the 40 judge cases (A1)

Method: provenance first, then text. Provenance means the session kind (iter wrapper vs one-shot gateway session), a Telegram cite marker resolved through the request store to a sender id, and the bot ids taken from the sender_is_bot headers. Text means the opening pattern of the current message. Default deny: a turn counts as a person's only if a line in its new-message block resolves to a non-bot sender.

| class | 1,440 | andy | 1,108 kept | andy | judge 40 | andy |
|---|---|---|---|---|---|---|
| parser prompt | 1,143 | 1,143 | 1,085 | 1,085 | 39 | 39 |
| ingress request | 17 | 17 | 17 | 17 | 1 | 1 (case 22) |
| agent tick with WMTM block (hive steps / thread notices) | 233 | 280 others | 0 | - | 0 | - |
| tool result | 32 | (others) | 0 | - | 0 | - |
| canary probe | 4 | (others) | 4 | 4 | 0 | - |
| progress checkpoint | 2 | (others) | 0 | - | 0 | - |
| copy of one note (unresolved) | 2 | (others) | 2 | 2 | 0 | - |
| person, new message | 2 | (others) | 0 | - | 0 | - |
| person, message shown again | 5 | (others) | 0 | - | 0 | - |

Differences from andy: none in the parts he counted. His 280 others break down as above. The 7 person turns (s-20261103 i=80, 85, 93-96, 102) are agent ticks whose context block carries 2 cited messages from person 1. WP1's filter dropped them, so they are not among the 1,108.

Reading sample (seed 20261223, up to 8 per class; current-message start, read locally, not committed):

| class | read | errors |
|---|---|---|
| canary | 4 of 4 | 0 |
| checkpoint | 2 of 2 | 0 |
| ingress | 8 of 17 | 0 |
| parser | 8 of 1,143 | 0 |
| person | 2 of 2 | 0 |
| person_repeat | 5 of 5 | 0 |
| tool | 8 of 32 | 0 |
| unresolved (note copy) | 2 of 2 | 0 |
| wmtm tick | 8 of 233 | 0 |

For the person lines across all transcripts, there is a separate false-positive check of every uncited line that rule v3 matched to a request: 42 request keys read. 40 were right. 2 were wrong: 1 wrapper-tag body and 1 known-answer probe. Rules v3.1 and v3.2 fix them, and both fixes were committed before their counts.

## 2. Rule (A2)

People only, default deny, gated by provenance (people_rule.classify_v3 with v3.1 and v3.2). Out: bots (by sender id), hive lines, tool loops, parser and ingress prompts, WMTM and thread blocks, checkpoints, canaries and probes, and copied notes. A person's message is one of these:
- (a) a cited line in the new-message block whose (chat, message) resolves to a non-bot user_id in the request store;
- (b) for direct chats, a line whose chat_id is the known sender;
- (c) an uncited channel line from before Oct 29 whose body matches the end of a request-store prompt from a person. Wrapper-tag and probe bodies are excluded.

Each message is deduplicated by (chat, message) and dated by its first appearance.

History, all versions kept visible:
- v1 failed its known-answer canary: it found 0 of 27 person-sourced requests.
- v2 counted 14 messages and is superseded.
- v3 counted 56, v3.1 counted 55, and v3.2 gives 54.

Tests: 45 made-up examples covering every class, including tag and probe bodies and bot senders (test_people_rule*.py, 45 OK). The rule was written without opening any judge output.

## 3. Messages from people (A3)

- In the stretches: 2 unique messages, both s-20261103, person 1, group A.
- Across all transcripts: 54 unique messages from 2 people.
  - Archive (*.zst sessions): 45 unique, plus 1,952 turns that show an already-counted message again.
  - Agent sqlite transcript events: 9 unique, plus 205 turns that show one again.
- Request store: 342 requests with a source, 64 of them from a person. 54 were found in the transcripts and 10 were not (person 1, chat D direct: 5; person 1, chat A group: 1; person 2, chat E direct: 4). These 10 do not appear in the archive or the sqlite; why is not established (unknown).

| day | source | chat | person | unique messages |
|---|---|---|---|---|
| 2026-10-05 | archive | chat D (direct) | person 1 | 1 |
| 2026-10-12 | archive | chat D (direct) | person 1 | 4 |
| 2026-10-14 | archive | chat D (direct) | person 1 | 5 |
| 2026-10-15 | archive | chat D (direct) | person 1 | 4 |
| 2026-10-16 | archive | chat D (direct) | person 1 | 8 |
| 2026-10-17 | archive | chat D (direct) | person 1 | 2 |
| 2026-10-18 | archive | chat D (direct) | person 1 | 2 |
| 2026-10-19 | archive | chat D (direct) | person 1 | 4 |
| 2026-10-20 | archive | chat D (direct) | person 1 | 6 |
| 2026-10-21 | archive | chat D (direct) | person 1 | 4 |
| 2026-10-29 | archive | chat A (group) | person 1 | 3 |
| 2026-11-03 | archive | chat A (group) | person 1 | 2 |
| 2026-12-04 | sqlite | chat A (group) | person 2 | 1 |
| 2026-12-04 | sqlite | chat B (group) | person 2 | 5 |
| 2026-12-05 | sqlite | chat A (group) | person 2 | 1 |
| 2026-12-05 | sqlite | chat B (group) | person 2 | 2 |

People are numbered by first appearance. The v2 progress posts used the opposite numbering, so v3 labels are used here.

Could not be read: 1 archive file was unreadable. The live sqlite grew during the audit; the final run read 262,865 events, an earlier run 262,668, so later runs can differ slightly. Sessions answered outside these stores (the 10 requests above) are not covered.

## 4. Did parser prompts pass through the live WMTM? (A4)

No. The 1,143 parser turns are one-shot gateway sessions: session key agent:protocosmo2:openai:<uuid>, 1 user turn, 1 reply, no tool calls, a bare prompt with no WMTM block.
- semparse_provider.gateway_llm calls the gateway directly. iter.py's transform() and mem.observe run only on iter turns, which is why iter turns carry WMTM blocks.
- Correction (t-2026-12-23-selfpln-redraw-cases, review 1 F2): each of the 12 frozen journals, s-20261124 included, has exactly one line containing `TEXT:`. It is the same old line in all 12 (line 10052, sha256 prefix 36547a5b4ccd), written before the first frozen stretch, so it is not a trace of parser turns going through WMTM. The earlier wording "0 hits in the frozen s-20261124 journal" was wrong. See needed/people54/LIMITS.md L2.
- WP1's STRETCH_RULE asks for turns on which the live agent called mem.observe. WP1 applied its filter to every archived session, the parser sessions included.

## 5. What the results rest on (A5)

| result | affected | before | after | what may still be claimed |
|---|---|---|---|---|
| Experiment 1 (WP1-real) | yes | 25 cases (turn >= 70; 18 exact, 7 rebuilt) | 0 | no result. Replay-engine determinism (12 of 12 stretches) still stands. |
| Experiment 2 (WP1-real) | yes | 41 rule-A pairs | 0 | no result |
| WP3 real table (thin baseline) | yes | 41 rule-A pairs, 6 stretches | 0 | no result. The synthetic results are unaffected. |
| WP10 | yes | s1 before: 30 parser, 4 tick, 6 parser/tick; stepB1 before: 37 tick, 3 parser; e07v3 before: 40 parser | 0 turns from people in any window (the merged index of 13,952 turns, Nov 17 to Dec 15, holds 3 such messages, all outside the windows) | watcher mechanics, canary, constructed control, and equal blocks on these machine inputs. Nothing about real user turns. |
| WP4 | no | - | - | unchanged. A grep for wp1-freeze, population.jsonl, messages.jsonl, frozen_1440 and the stretch names over harness/results/wp4 and harness/experiments/wp4 finds nothing. WP4 replays the hive-task histories. |
| judge 40 | yes | 40 cases | 0 from people | the 9.8% needed rate and the 0.83 self-agreement describe machine prompts |

All 41 rule-A labels are parser turns. Of the rule-B labels, none is a new message from a person: 2 are turns that show a message again.

The rule changes from v2 to v3.2 added only Oct 5 to 21 lines from direct chat D. Those dates fall outside every stretch and WP10 window, so the figures above did not change between versions.

## 6. Corrections (A6)

335c222 adds dated corrections at the top of needed/FILTER_RULE.md, needed/REPORT.md, needed/JUDGE40_REPORT.md, results/wp1/REPORT.md, results/wp3/REPORT.md, results/wp3/TABLE.md and watch/REPORT.md. The old figures are left in place and marked **[machine turns, see correction 2026-12-23]**, and the SHA256SUMS files were regenerated. The corrections cite rule v2. Every figure they give (frozen, kept, judge 40, labels, E1, E2, WP3, WP10) is the same under v3.2.

Proposed text for the goal summary:

> Self-epistemic PLN on real memory: no result yet. The frozen stretches (WP1) hold 1,440 turns, but only 2 unique messages from people. The rest are WMTM parser prompts from separate gateway sessions, ingress requests, agent ticks and probes. Experiment 1 (25 cases), Experiment 2 (41 pairs), WP3's real baseline (41 pairs) and the judge's 40 validation cases were all machine prompts, so none of them says anything about messages from people. The replay engine's determinism and the synthetic results still stand. Across all transcripts the agent received 54 unique messages from 2 people (Oct 5 to Dec 5). A real-memory test must be rebuilt from these, and andy decides how.

## Self-check

- A1 done: counts per class for 1,440, 1,108 and 40 beside andy's (section 1, from counts.json at 28970ba), plus the reading sample (47 reads, 0 errors) and the uncited-match check (42 read, 2 errors, fixed by v3.1/v3.2).
- A2 done: every rule version was committed before its counts. v3.2 69ac1bd at 14:30 precedes its counts at 28970ba (14:35); v1 a4c156d precedes the first counts at 636c93b. test_people.log: Ran 45 tests, OK.
- A3 done: section 3 per day, source, chat and person; what could not be read is stated.
- A4 done: answered with evidence (section 4).
- A5 done: section 5 covers E1, E2, WP3, WP10 and WP4.
- A6 done: corrections are in 335c222 and the goal-summary text is proposed in section 6.
- A7 done: counts, ids and hashes only. A scan of the committed results for string values of 80 or more characters found 0. The reading samples stayed in /tmp. No judge, LLM or paid call was made.
- U1 (rule only blocks andy's patterns) not triggered: default deny with a provenance gate. The other machine text was found and excluded (ticks, tools, checkpoints, threads, hive lines, wrapper-tag and probe bodies), and all 280 others were classified.
- U2 (corrected result worded too strongly) not triggered: every affected result is marked "no result", and only the engine and synthetic findings are kept.
- Committed, git status clean: yes, checked before posting. Not pushed to GitHub, because the order says staged only.
- Checksums: yes. results/people/SHA256SUMS passes with sha256sum -c.
- Credit: yes. andy's counts were the claim tested. WP1's freeze and filter, and WP10's merged index, were used as inputs.
- No note or chat text in a repository: yes (A7).
- Full test suite run: yes. Library 112 passed, 0 failed; harness tests 5 passed; people rule 45 OK.
- Numbers from the final runs only: yes, the v3.2 run (28970ba). Superseded v1, v2, v3 and v3.1 figures are named as such.
