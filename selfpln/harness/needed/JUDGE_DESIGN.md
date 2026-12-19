# Judge design (t-2026-12-19-selfpln-needed-judge, Do 3). Fixed 2026-12-18 22:55 PT, before any judge call.

No judge call is made in stage 1. Stage 2 may start only after andy approves provider/model (approval block).

## Provider and model (proposed; andy decides)
- Provider: anthropic (Messages API). Model: claude-opus-5-5 (exact id `claude-opus-5-5`, version pinned by id;
  the response `model` field is recorded per call). No tools, no system cache sharing with the agent, separate API
  key/quota from the live agent (never the agent's quota).
- Amendment 1 (2026-12-18 23:35 PT, review 1, still before any judge call): claude-opus-5-5 accepts no sampling
  parameters (temperature, top_p, top_k return HTTP 400) and always uses adaptive thinking, so it has NO deterministic
  setting. The earlier "temperature 0, max_tokens 1500" is withdrawn. Instead: no sampling parameters are sent;
  `output_config.effort = "low"` is the substitute for temperature 0; max_tokens 8000 so thinking cannot cut off the
  JSON; each call's `usage` (input, output incl. thinking) and `stop_reason` are recorded; a call that stops on
  max_tokens counts as a parse failure (one retry, then cannot-say). Non-determinism is accepted and measured: in
  stage 2, 5 of the 40 validation cases are judged twice and the pair-level agreement is reported.
  If andy wants a judge that takes temperature 0, a model that accepts it must be named instead.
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
