"""G1c driver (t-2026-12-22-omega-collapse-g1c-rerun-fixed-memory): runs G1b's own tools/g1b_replay.py, $0, no LLM calls.

It executes the committed g1b_replay.py source with two substitutions: the hardcoded wmtm folder (eb34fb6 -> the pin
that cos named), and the agent's name in front of each stored item id (ID_FIX). It passes T2's flag through the environment. It adds only checks and a record: the pin is exact and clean,
WMTM_WM_TURNOVER is the only WMTM_* variable, and every runtime_config.resolve() call of the replay is counted by the
wm_turnover value it returned (the flag as the replay read it).
Usage: WMTM_WM_TURNOVER=1 g1c_replay.py RUN_DIR OUT_JSONL SCRATCH_DIR [MAX_ROUND]
       (--flag-off as the last argument: identity canary only)
"""
import collections
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PIN = "65cb77abc3c66c73f87acc1d16f094320f56ce00"
PIN_DIR = "/home/omegarunner2/work/wmtm_65cb77a"
OLD_DIR = "/home/omegarunner2/work/wmtm_eb34fb6"
DRIVER = Path(__file__).resolve().parent / "g1b_replay.py"


# Stored ids only: "<agent>|<id>". Ids are write times in seconds, so two agents can hold different texts under one id.
# The live ids, the live needs and ids_sha are not touched.
ID_FIX = [
    ("            if s.iid not in content_seen:\n                content_seen.add(s.iid)\n",
     "            if (a, s.iid) not in content_seen:\n                content_seen.add((a, s.iid))\n"),
    ('json.dumps({"item": s.iid, "content": s.content})', 'json.dumps({"item": f"{a}|{s.iid}", "content": s.content})'),
    ('rec["snap"] = [[s.iid, ', 'rec["snap"] = [[f"{a}|{s.iid}", '),
    ('rec["gain"] = {k: round(v, 6)', 'rec["gain"] = {f"{a}|{k}": round(v, 6)'),
]


def driver_source():
    """g1b_replay.py's committed source with the wmtm folder and the stored item ids substituted, nothing else."""
    src = DRIVER.read_text()
    for old, new in [(f'"{OLD_DIR}"', f'"{PIN_DIR}"'), *ID_FIX]:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    return src


def git(*a):
    return subprocess.run(["git", "-C", PIN_DIR, *a], capture_output=True, text=True, check=True).stdout.strip()


def main(argv):
    off = argv[-1] == "--flag-off"
    argv = argv[:-1] if off else argv
    want = not off
    env = {k: v for k, v in os.environ.items() if k.startswith("WMTM_")}
    assert env == ({"WMTM_WM_TURNOVER": "1"} if want else {}), f"unexpected WMTM_* environment: {env}"
    assert git("rev-parse", "HEAD") == PIN and git("status", "--porcelain") == "", "pin wrong or dirty"
    ns = {"__name__": "g1b_replay_pinned", "__file__": str(DRIVER)}
    exec(compile(driver_source(), str(DRIVER), "exec"), ns)
    import wmtm
    from wmtm import runtime_config as rc
    assert Path(wmtm.__file__).resolve().parent == Path(PIN_DIR) / "wmtm", wmtm.__file__
    reads, orig, last = collections.Counter(), rc.resolve, {}

    def counted(*a, **k):
        cfg = orig(*a, **k)
        reads[repr(cfg["wm_turnover"])] += 1
        last.update({n: cfg[n] for n in rc.SPEC})
        return cfg
    rc.resolve = counted
    load0, t0 = os.getloadavg(), time.time()
    ns["main"](*argv[:3], *(int(x) for x in argv[3:4]))
    dflt = {n: s[2] for n, s in rc.SPEC.items()}
    paths = {n for n, s in rc.SPEC.items() if s[3]}
    rec = {"g1c": Path(argv[0]).name, "pin": git("rev-parse", "HEAD"), "wm_turnover_reads": dict(reads),
           "non_default_flags": {n: v for n, v in last.items() if n not in paths and v != dflt[n]},
           "wm_turnover_recent": last["wm_turnover_recent"], "wm_turnover_grace": last["wm_turnover_grace"],
           "start_utc": time.strftime("%F %T", time.gmtime(t0)), "wall_s": round(time.time() - t0),
           "load_start": load0, "load_end": os.getloadavg()}
    Path(argv[1] + ".flags.json").write_text(json.dumps(rec, indent=1, default=str))
    print(json.dumps(rec, default=str))
    assert set(reads) == {repr(want)}, f"flag not read as {want} everywhere: {dict(reads)}"


if __name__ == "__main__":
    main(sys.argv[1:])
