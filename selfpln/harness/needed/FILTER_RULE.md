# Real-user filter rule (t-2026-12-19-selfpln-needed-judge, Do 1)

> **Correction 2026-12-23 (t-2026-12-23-selfpln-people-audit, branch hive/t-2026-12-23-selfpln-people-audit, rule selfpln/harness/people/people_rule.py classify_v2, counts results/people/counts.json).** This rule does not keep only real-user messages. Of the 1,108 messages it keeps, 1,085 are parser prompts, 17 are ingress requests, 4 are canary probes and 2 are copies of one note. None was written by a person. Superseded by the people-only rule. The figures below are left as written and are marked **[machine turns, see correction 2026-12-23]**.

Fixed 2026-12-18 22:31 PT, before reading any message content. Written only from metadata (record keys, roles)
and the known injection formats of iter.py / the hive channel / OpenClaw (from code, not from the frozen data).

Input: each record of s-*/messages.jsonl in /srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze (1440 records,
already passed WMTM's own filter, filter_copy.py). A record is EXCLUDED if its text (after stripping a leading
"[reply to your message N]" marker) matches any of:

T1 tool-call loop: contains "tool_call id=" or a line starting "Tool:" followed by an id, or "SUCCESS, RETURN:",
   or starts with "Step 20" (iter step stamp), or contains "[PROGRESS CHECKPOINT".
H1 hive channel: starts with "[hive]" (also after a "Step <ts>: " stamp), or contains "hive_task" ,
   or "New task t-20", or "[hive] OK:", "[hive] FAILED:", "QUEUED:", "is closed after a passed review".
I1 iter injections not in WMTM's list: "[OTHER THREADS", "[WMTM Active Working Memory", "[NEW USER MESSAGE(S)".
E1 empty: fewer than 3 word characters after stripping.

Everything else is kept as a real-user message. Counts per stretch are written to results/needed/filter_counts.json
(ids and counts only). The rule is code in filter_rule.py; this file and that code are committed before the first run.
