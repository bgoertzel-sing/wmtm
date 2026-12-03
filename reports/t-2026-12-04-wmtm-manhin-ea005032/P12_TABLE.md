# P-12 re-run on B (ea005032, default mode): the four issues

Cases C1 to C6 from t-2026-11-17-wmtm-variable-implication-test (invented notes, ep-note-20991117T00000NZ). They were parsed again at ea005032: 16 sentences, 0 errors, 0 x 429 (runs/p12/B). The pipeline is unchanged (p12tools/run_cases.py, nimpl_port.py, summarize.py). It runs on this branch with PeTTa 3681b9b and PeTTaChainer bdae8d7e at 30 steps, the same engine as the original. A control re-runs the original 24e37182 replies through this branch (p12/A): it matches the original report row for row (C2 proved at 1.0/0.892, the C3 side ask at 0.9/0.031, the rest not proved).

| # | issue (t-2026-11-17) | cases | on B (ea005032) | evidence |
|---|---|---|---|---|
| 1 | "anything ..." gives a premise (Member $x thing) that nothing states | C4, C5 | **remains**. Both rules keep (Member $x thing) in the And premise. With the diag thing-link, C5 is proved (0.0/0.881). C4 is not proved at 30 steps (the original needed 300). | p12/B/off, p12/B/diag |
| 2 | "anything ADJ is Y" is an Inheritance from a narrowed class that nothing puts members into | C1 (C6 is the near miss) | **remains**. The atom is still (Inheritance thing__member_acoustic quiet), now at STV 1.0/0.9 (was 0.9/0.7). It is proved only with the diag narrow-class rule (1.0/0.895). C6 is correctly not proved in every arm. | p12/B/off, p12/B/diag |
| 3 | the pronoun in the conclusion becomes a skolem constant, not the rule's variable | C3 | **fixed**. The conclusion is now (Member $x loud), and $x is bound in the premise. "the drum" is the class symbol drum in both sentences, so there is no drum skolem and no Coref. New blocker: the premise now has (Member $x person) ("someone"), and Marta is never stated to be a person. So C3 is still not proved, and the diag arm, which only adds thing-links, does not cover it. | p12/B/off build.json |
| 4 | a later mention gets a new skolem joined only by Coref | C4 (C3 before) | **remains for C4**: sk_toy_2 + (Coref sk_toy_2 sk_toy_1). It is gone from C3 (see 3). t-2026-11-17's amendment still applies: coref_member bridges Member, so this does not block C4 on its own. | p12/B/off spec |

Further results:
- C2 (the shape that worked before) is still proved on B (1.0/0.876), but only after commit 91890df. With ea005032's seeded rules loaded and the specializing heads not declared, C2 was not proved at 30, 100, 300 or 1000 steps (p12/B_nospec, p12/diagC2). The bisect points to the bare-variable-conclusion rules look/sound/feel/smell/taste/seem_holds plus part_located_future.
- Note rules are now lowered with a conditional truth value (CTV (STV s c) (STV 0.0 0.001)), as upstream documents for its master engine.
- Note-implication goal counts are the same as before: 6 implications, 1 goal, premise_missing 5.
