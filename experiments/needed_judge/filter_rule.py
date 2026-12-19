"""Real-user filter for t-2026-12-19-selfpln-needed-judge (stage 1, Do 1).

Fixed and committed BEFORE any message content was read. Written only from
the known message formats of the Iter/OpenClaw runtime and the hive channel
(system prompt and hive tool formats), not from the frozen messages.

A frozen turn (messages.jsonl record) is a REAL USER message unless any rule
below fires. Output holds ids, rule names and counts only, never text.
"""
import re, json, sys, glob, os, collections

RULES = [
    # tool-call loops: runtime echo of tool calls / tool results
    ("toolcall_echo", re.compile(r"tool_call id=\w+ name=|^Tool:\w+:|\bTool:[0-9a-f]{6,}:", re.M)),
    ("step_result",   re.compile(r"^Step \d{4}-\d\d-\d\d \d\d:\d\d:\d\d: (SUCCESS|ERROR|FAILED|QUEUED)", re.M)),
    ("checkpoint",    re.compile(r"\[PROGRESS CHECKPOINT|\[OTHER THREADS|runaway ceiling")),
    # hive-channel text
    ("hive_channel",  re.compile(r"^(Step [\d\- :]+: )?\[hive\]", re.M)),
    ("hive_task",     re.compile(r"\bNew task t-\d{4}-\d\d-\d\d-|hive_task\(action=|\bat position \d{3,}\b|\bQUEUED: (accept|progress|result|block)\b")),
    # other automated runtime injections
    ("auto_inject",   re.compile(r"\[WMTM Active Working Memory|^\s*HEARTBEAT|Read HEARTBEAT\.md|\[cron\]|\[scheduler\]", re.M)),
]

def classify(text):
    """Return list of rule names that fire; empty list = real user."""
    return [n for n, r in RULES if r.search(text or "")]

def main(freeze):
    out = {}
    for f in sorted(glob.glob(os.path.join(freeze, "s-*/messages.jsonl"))):
        s = f.split("/")[-2]
        c = collections.Counter(); kept = []
        for l in open(f):
            o = json.loads(l); fired = classify(o["text"])
            c["total"] += 1
            for n in fired: c["rule:" + n] += 1
            if fired: c["excluded"] += 1
            else: c["kept"] += 1; kept.append(o["record_id"])
        out[s] = {"counts": dict(c), "kept_record_ids": kept}
    return out

if __name__ == "__main__":
    r = main(sys.argv[1]); json.dump(r, open(sys.argv[2], "w"), indent=1)
    for s, v in r.items(): print(s, v["counts"])
