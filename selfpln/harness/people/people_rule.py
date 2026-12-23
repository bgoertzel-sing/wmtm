"""People-only rule (t-2026-12-23-selfpln-people-audit, step 2).

Default-deny: a turn counts as a message from a person only when its provenance
says so. Text patterns are used only to EXCLUDE; they never admit a turn.
Prints/returns class labels, ids and counts only, never text.

A turn is PERSON iff all hold:
  P1 the message the agent answers (the part after the wrapper's
     "[Current message - respond to this]", or the whole prompt if unwrapped)
     opens with a Telegram cite marker "(cite as telegram:<chat>/<msg>)",
     optionally after "[reply to your message N]" / "Step <ts>: [<agent>]";
  P2 a source record for that (chat, msg) exists (request store or Telegram
     context header) with a user_id, sender_is_bot is not true, and the
     user_id is not a known bot id;
  P3 after removing machine blocks, some body text remains.
Everything else gets a machine class or 'unresolved' (never counted as people).
"""
import re

CUR = "[Current message - respond to this]"
CITE = re.compile(r"^\s*(?:User:\s*)?(?:\[reply to your message \d+\]\s*)?(?:Step [\d\-]+ [\d:]+:\s*)?(?:\[[\w\- ]+\]\s*)?\(cite as telegram:(-?\d+)/(\d+)\)")
MACHINE_OPEN = [
    ("parser", re.compile(r"^\s*(TEXT:|Item id:|CONTEXT \u2014 the earlier sentences)")),
    ("ingress", re.compile(r"^\s*=*\s*YOUR LIVE MIND")),
    ("wmtm", re.compile(r"^\s*(User:\s*)?\[(WMTM|recalled|recent focus|derived)")),
    ("threads", re.compile(r"^\s*(User:\s*)?\[(OTHER THREADS|NEW USER MESSAGE)")),
    ("hive", re.compile(r"^\s*(User:\s*)?(Step [\d\-]+ [\d:]+:\s*)?\[hive\]")),
    ("checkpoint", re.compile(r"^\s*(User:\s*)?(Step [\d\-]+ [\d:]+:\s*)?\[(PROGRESS CHECKPOINT|NO ADDITIONAL USER INPUT)")),
    ("tool", re.compile(r"^\s*(User:\s*)?(Step [\d\-]+ [\d:]+:\s*)?(SUCCESS, RETURN|ERROR|Tool:|tool_call id=)")),
    ("canary", re.compile(r"(?i)^\s*\[?canary|^\s*CANARY")),
]
BOT_IDS_DEFAULT = frozenset()

def current_message(text):
    t = text or ""
    return t.split(CUR, 1)[1] if CUR in t else t

def classify(text, sources=None, bot_ids=BOT_IDS_DEFAULT, seen_hashes=None, sha=None):
    """sources: dict (chat_id:int, msg_id:int) -> {'user_id':int|None,'sender_is_bot':bool|None}."""
    if seen_hashes is not None and sha is not None:
        if sha in seen_hashes: return "copy"
        seen_hashes.add(sha)
    cur = current_message(text).lstrip()
    m = CITE.match(cur)
    if not m:
        for name, rx in MACHINE_OPEN:
            if rx.search(cur[:200]): return name
        return "unresolved"          # no provenance: never a person
    key = (int(m.group(1)), int(m.group(2)))
    src = (sources or {}).get(key)
    if not src or src.get("user_id") is None: return "unresolved"
    if src.get("sender_is_bot") is True or src["user_id"] in bot_ids: return "bot"
    body = cur[m.end():]
    body = re.sub(r"(?s)<external_untrusted[^>]*>.*?</external_untrusted[^>]*>", "", body)
    if len(re.findall(r"\w", body)) < 3: return "empty"
    return "person"


# ---------------------------------------------------------------------------
# v2 (12-23 12:3x). Reason: known-answer canary failed on v1. 27 requests in the
# agent's request store carry a person's user_id, and v1 found 0 of them. In the
# iter loop a person's new message is a "User: Step <ts>: [<agent>] (cite as
# telegram:c/m) ..." line inside the "[Chat messages since ...]" block, while
# "[Current message]" holds WMTM / OTHER THREADS blocks. v2 therefore looks
# for cited lines anywhere in the turn's new-message block (the OTHER THREADS
# visibility list is excluded), resolves each one to a sender, and lets the
# caller deduplicate by (chat, msg): one person message is counted once, however
# many turns repeat it. Still default-deny: only a resolved non-bot sender id
# admits a line.
PLINE = re.compile(r"(?m)^(?:User:\s*)?(?:\[reply to your message \d+\]\s*)?(?:Step [\d\-]+ [\d:]+:\s*)?(?:\[[\w\- ]+\]\s*)?\(cite as telegram:(-?\d+)/(\d+)\)")
OTHER = re.compile(r"(?s)\[OTHER THREADS.*?(?=\n\S*User:|\Z)")

def person_lines(text, sources=None, bot_ids=BOT_IDS_DEFAULT):
    """Return [(chat, msg, user_id)] for cited lines whose sender resolves to a non-bot id."""
    t = OTHER.sub("", text or "")
    out = []
    for m in PLINE.finditer(t):
        key = (int(m.group(1)), int(m.group(2)))
        src = (sources or {}).get(key)
        if not src or src.get("user_id") is None: continue
        if src.get("sender_is_bot") is True or src["user_id"] in bot_ids: continue
        out.append((key[0], key[1], src["user_id"]))
    return out

def classify_v2(text, sources=None, bot_ids=BOT_IDS_DEFAULT, seen=None):
    """'person' if the turn carries a person line not seen before (seen: set of (chat,msg));
    'person_repeat' if it carries only already-seen person lines; else the v1 machine class."""
    pl = person_lines(text, sources, bot_ids)
    if pl:
        new = [p for p in pl if seen is None or (p[0], p[1]) not in seen]
        if seen is not None: seen.update((p[0], p[1]) for p in pl)
        return "person" if new else "person_repeat"
    k = classify(text, sources, bot_ids)
    return "unresolved" if k == "person" else k   # v1 person without a v2 line cannot happen; guard anyway
