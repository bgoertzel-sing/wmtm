# Does an agent see the newest messages by another route than the memory?

Answer from reading code (cos answer 2, item 3). No design change follows from it.

- **Live agent: yes.** Its own message history carries them.
- **Harness, arm R: only partly.** An agent gets the recent messages that were delivered to it. Messages not delivered to it can reach its main turn only through the memory, or as one or two items quoted in a move.

So the finding on show share 1.0 (highest "used" score, none of the newest 5 shown) matters in the harness and much less in the live agent.

## Harness, arm R (omega-collapse c5b1953)

`sim/` = `vendor/semantic-collapse-replication/simulation/`.

| Route | What it carries | Where |
|---|---|---|
| Recent rounds, main turn | The agent's own store, rounds r-3 to r-1. Never the current round r | `sim/agents.py:123-157`, `162`, `246`; `sim/config.py:21`; `sim/memory.py:180-194` |
| Vendored retrieval | Rounds up to r-4 only, so never a newest message | `sim/agents.py:197-213`, `247`; `sim/memory.py:96-104` |
| Memory text (WMTM) | Observes every utterance for every agent, delivered or not. The current round is held back until the agent has spoken | `omega_harness/shared.py:99-101`, `105-110`, `138`; `omega_collapse/memgoal/wmtm_memory.py:187-194` |
| Move | Quotes one or two agenda items, or one memory item (far recall). Not a list of recent messages | `omega_harness/drive_hook.py:368-372`; `omega_harness/shared.py:106-113` |
| Reaction turn | Recent rounds as above, plus the message being answered. No memory text | `sim/agents.py:280`, `326-328`; `omega_harness/shared.py:148-151` |

What is in the agent's own store: its own messages and those delivered to it (`sim/agents.py:351-358`).
Delivery happens in `sim/environment.py:68`, `82`, `108`, `135` and, for group invitations among 3 agents, `148`, `192`, `203`, `214`.
A main turn the referee does not class as an interaction is delivered to nobody (`environment.py:59-60`).

The rule "last 6 transcript messages" exists only in `omega_collapse/memgoal/smoke.py:92` and `drive_controller.py:501` (mock runs), not in the real runner.

## Live agent

| Route | What it carries | Where |
|---|---|---|
| Message history | Up to 100 messages, cut back to the newest 30; the message being worked on is kept | `iter.py:27-33`, `2275-2283`, `2382` |
| Transcript tail | The last 6 transcript lines | `transformations/append_last_transcript_lines.py:11`, `25`, `33` |
| Memory text (WMTM) | Added on top as one more user message | wmtm `adapters/iter_transformation.py:206-208` |

Limit: `iter.py` and the tail transformation were read in the Iter copy on vm3. I did not check that other live agents run the same version or have the same transformations on.

## How much the harness gap is (dev6, design D10)

Share of the newest 5 messages of earlier rounds, reads with at least 100 of them:

| Run | By the prompt | By the memory | By either |
|---|---|---|---|
| R_s0 | 0.345 | 0.135 | 0.440 |
| R_s1 | 0.380 | 0.150 | 0.475 |
| D2g_s0 | 0.386 | 0.166 | 0.478 |
| D2g_s1 | 0.509 | 0.226 | 0.608 |

So about 40 to 55% of the newest 5 reach the agent by neither route. The prompt share includes the agent's own messages.
Delivery is not recorded in the transcript; it is inferred, and these are the low bounds. The upper bounds for the prompt share are 0.350, 0.405, 0.417 and 0.613.
Items quoted in a move are not counted.

For andy: before the sealed test, this is a weakness of the memory in the harness, since no mark looks at the newest messages.
