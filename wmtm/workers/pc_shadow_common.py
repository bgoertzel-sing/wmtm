"""Constants shared by the shadow worker (wmtm.workers.pc_shadow) and the warmed-KB cache server (pc_kbcache).
pc_shadow parses argv at import time, so the cache server cannot import it; both read these from here instead."""
# F3 v2: no wmtm-side rules (see pc_shadow).
RULES = []
CANARY = ["(: cf (Member grace pilot) (STV 1.0 0.99))", "(: cg (Inheritance pilot person) (STV 1.0 0.99))"]
CANARY_GOAL, NEG_GOAL = "(Member grace person)", "(Member grace robot)"
