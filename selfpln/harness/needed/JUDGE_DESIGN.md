# Judge design (t-2026-12-19-selfpln-needed-judge, Do 3). Fixed 2026-12-18 22:55 PT, before any judge call.

No judge call is made in stage 1. Stage 2 may start only after andy approves provider/model (approval block).

## Provider and model (proposed; andy decides)
- Provider: anthropic (Messages API). Model: claude-opus-5-5 (exact id `claude-opus-5-5`, version pinned by id;
  the response `model` field is recorded per call). temperature 0, top_p unset, max_tokens 1500, no tools, no system
  cache sharing with the agent, separate API key/quota from the live agent (never the agent's quota).
- Why: the frozen conversations already went to anthropic/claude-opus-5-5 (1443 of 1447 assistant records in the
  frozen sessions; live primary is the same), so judging sends no message text to a provider that has not seen it.
- Fallback if andy prefers a local judge: ollama on pop-os (127.0.0.1:11434) - would need its own validation.

## Input (the judge sees ONLY this)
- The user message: filter_copy._extract_direct_request(text) of a kept record (needed/filter_rule.py).
- 25 candidate notes (results/needed/candidates.jsonl), each as `[n01]`..`[n25]` with its note text (<=2000 chars),
  in the per-case shuffled order (seed = int(sha256(record_id)[:16], 16)). Note ids are replaced by n01..n25,
  so the judge cannot use id form or rank. Never the agent's reply, never WMTM's recall block, never rule-A/B labels.

## Prompt (exact)
SYSTEM:
You label which stored notes a user's message needs. A note is NEEDED if a good answer to this message, judged on
meaning, would have to use information in that note (a fact, decision, state, earlier request or result it refers
to or depends on). A note is NOT needed if it is only on the same topic, or only shares words. You do not see any
reply. Answer only with the JSON object asked for.
USER:
MESSAGE:
<<<
{message}
>>>
CANDIDATE NOTES:
{for each: "[nXX]\n<<<\n{note text}\n>>>"}
For each candidate, decide needed (true) or not needed (false).
Return JSON: {"labels": {"n01": true|false, ..., "n25": true|false}}

## Output schema
{"labels": {"n01": bool, ..., "n25": bool}} - exactly the 25 keys. A call whose output does not parse or has
wrong keys is retried once with the same input; a second failure is recorded as cannot-say for that case.

## Stage-2 pass bar (fixed now)
On Ben's 40 validation cases (cut from 100 by cos answer 1, 2026-12-19; same seed rule, seed 20261219) (all case x candidate pairs he labels yes/no):
- Cohen's kappa(judge, Ben) >= 0.6, AND
- precision of judge "needed" against Ben >= 0.8.
Both are reported with a 95% bootstrap interval over cases (1000 resamples, seed 20261219); the pass uses the
point estimates. If either fails, the judge is not used for E1/E2 labels.
