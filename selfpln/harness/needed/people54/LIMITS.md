# redraw-cases: limits of the people rule (v3.2) behind the 54 cases

## L1. A bot that never appears in a header is counted as a person
- Bot ids are collected only from Telegram context headers `[message_id=.. user_id=.. sender_is_bot=true]` (people/count_people.py:11 regex H, :58 loop; needed/people54/list_cases.py reuses it). Over all archive and sqlite turns this gives 6 bot ids (cases54.json `bot_ids_n`).
- people_rule.py:51-52 and :80-81 drop a cited line only if `sender_is_bot` is true or the user_id is one of those ids. `BOT_IDS_DEFAULT` is empty (people_rule.py:32), so there is no fixed list.
- Effect: a bot whose messages are cited, but that is never shown with `sender_is_bot=true` in any header, would be counted as a person. In the same way, the direct-chat rule (people_rule.py:112-113, user_id = chat_id when that id is a known non-bot sender) trusts the header flag.
- What we checked: the 54 cases come from 3 chats (two groups and one direct chat) and 2 user ids, and both are people we know. No case comes from a third sender. This check rests on the ids only. It does not prove that no unlisted bot exists elsewhere in the archive.

## L2. "TEXT:" wording: parser prompts vs. people
- The parser class means the current message starts with `TEXT:`, `Item id:` or `CONTEXT — the earlier sentences` within its first 200 chars (people_rule.py:23, :44-47).
- These openings are the prompts wmtm semparse builds from journal notes: semparse_context.py:111-112 (`TEXT: {text}` / `CONTEXT:` ... `TEXT:`) and semparse_catalog.py:128 (`Item id: ...` / `TEXT: ...`). Whatever follows `TEXT:` is a journal note. It is not a message from a person.
- MACHINE_OPEN is checked only when the turn has no `(cite as telegram:...)` marker (people_rule.py:44-47). So a person's cited message that happens to start with "TEXT:" is still attributed through the cite and its header. The marker matters only for turns with no cite, and those are never counted as people anyway (they come out as a machine class or as 'unresolved').
- Wording used in reports: "parser prompt (a journal note wrapped as `TEXT:` by wmtm semparse, sent in a one-shot gateway session)". It is not called a "user message".

- Frozen journals (review 1 F2): each of the 12 frozen journals (/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze/s-*/journal/journal.metta) has exactly one line containing `TEXT:`. It is the same old line in all 12: line 10052, 357 bytes, sha256 prefix 36547a5b4ccd. It is identical and at the same position from s-20261028 to s-20261124, so it was written before the first frozen stretch. Checked with `grep -n 'TEXT:'` on each journal. This corrects results/people/REPORT.md section 4, which said 0 hits.

## L3. Other limits carried over
- 1 archive file could not be read (cases54.json `read_problems.archive_unreadable_files`). Any people messages that exist only in that file are missing from the 54.
- The 54 messages come from 2 people, and 40 of them are from person 1 in a single direct chat. Results on these cases describe these two people, not users in general.

## Repeatability (review 1 note)
cos/wp10.py needs scan_v2.jsonl, scan_sqlite.jsonl and wp10_cls.json; candidates54.py needs the journal copy under ~/tmp/redraw. These contain message text, so they stay out of git; the scripts can be rerun only on pop-os.
