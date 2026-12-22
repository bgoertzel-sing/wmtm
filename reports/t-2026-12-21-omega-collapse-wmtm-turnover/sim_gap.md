# Why the 12-14 sim did not show F4 (order step 2)

Source: omega 43b0b76 scripts/smoke_bounded_stimulus.py (54 lines), outputs in runs/smoke_bounded_stimulus/*.out (read at work/oc-43b). Nothing was rerun.

What the sim does: 3 agents, `WMTMMemory(out, agents, embedder=HashEmbedder())` (:26), capacity 60. Each turn calls context_for and then observe_all (:33-37), which is the same order the harness uses. Turns are one line of 12 random words, drawn either from a fixed set of 14 words ("fixed") or from a window of 40 synthetic words that moves 4 words each round ("drift", :23-24).

Its outputs (counts only):

| out | vocab | rounds | bounded_stimulus | recent (last 20 rounds) of 59 | max STI |
|---|---|---|---|---|---|
| on_200 | fixed | 200 | on | 0 | 180.1 |
| r400_on | fixed | 400 | on | 0 | 159.4 |
| d400_on | drift | 400 | on | 22 | 310.4 |
| off_200 / r400_off / d400_off | both | 200/400 | off | 0 / 0 / 1 | 2.9e45 to 7.0e88 |

Gap explained:
1. The sim did show the freeze. With bounded_stimulus on and fixed vocabulary, 0 of 59 items are recent at both r200 and r400, which is the F4 shape. Only the drift case reached 22, and it did so because its vocabulary changes completely every 10 rounds. Old residents then stop matching the queries, so they lose stimulus and are evicted. An omega dialogue stays on one topic (closer to "fixed"), so that escape route is not available there.
2. Its turns are single-line, so cause 3 (multi-line notes losing their text, see README) cannot happen in the sim. It also uses HashEmbedder instead of bge, so the semantic min_sim 0.6 gate that leads to admission starvation (cause 4) behaves differently.
3. The drift case that "passed" was measured at r400, not r200.
4. The off cases blow up STI (up to 7e88). That is the relevance_stimulus blowup, which only happens with bounded_stimulus off. omega runs have it on.

Not found: where the "about 40" recency figure comes from. None of these outputs gives about 40, and a grep of omega 43b0b76 (*.md, *.py, *.json, *.txt) for "about/~ 40 ... recent", "40/60" or "40 of 60" found nothing (09:08). The closest is d400_on at 22.
