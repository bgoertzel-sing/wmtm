"""G1b snapshot replay driver (t-2026-12-22-omega-collapse-g1b-sensor-redesign), copied from g1_replay.py (G1).
Same replay path as G1; in addition each read row stores the raw snapshot (item id, STI, LTI, admit cycle) and each
item's content once, so that the G1b sensors (g1b_sensors.py) are computed offline from these rows.
Original G1 docstring: $0: there are no LLM calls.

It replays one recorded omega-collapse run (transcript.jsonl) through omega-collapse's own WMTMMemory provider,
importing wmtm main eb34fb6 from a fresh worktree as the order says (the runs pinned 007ca48). It reads the five g1_sensors deficits for each agent just
before its own context_for and just after its own turn is written.
Cycle map (omega_harness/shared.py): decide_next = context_for(agent, mv.task, or last text / topic), then record
= observe(every agent). decide_reaction rows (move None, 2nd row of an agent-round) are recorded only.
Usage: g1_replay.py RUN_DIR OUT_JSONL SCRATCH_DIR [MAX_ROUND]
Paths: WMTM_RUN and OC below are hardcoded vm3 folders (/home/omegarunner2/work/...) where this replay was run;
edit them when running elsewhere. Known fidelity gap: a redone move in production calls context_for twice (original then redo
query); the transcript keeps only the redo move, so this driver calls it once.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WMTM_RUN = Path("/home/omegarunner2/work/wmtm_eb34fb6")  # order: wmtm main eb34fb6, fresh worktree (runs pinned 007ca48)
OC = Path("/home/omegarunner2/work/omega-collapse")
sys.path[:0] = [str(WMTM_RUN), str(OC), str(HERE.parent)]
from omega_collapse.memgoal.wmtm_memory import WMTMMemory, PINNED_WMTM  # noqa: E402
import importlib.util as _ilu  # noqa: E402  (omega-collapse also has a 'tools' package: load ours by path)
_spec = _ilu.spec_from_file_location("g1_sensors", HERE / "g1_sensors.py")
g = _ilu.module_from_spec(_spec); sys.modules["g1_sensors"] = g; _spec.loader.exec_module(g)


class Probe(WMTMMemory):
    """Unchanged provider; it only records, per agent, each item's STI gain across the writes of others' turns."""
    def _flush(self, agent):
        st = self.mem[agent].orchestrator.store if self.mem[agent].orchestrator else None
        before = {i.id: i.attention.sti for i in st.get_active_set()} if st else {}
        n = len(self._pending[agent])
        super()._flush(agent)
        if n and st is not None:
            gain = self.gains.setdefault(agent, {})
            for i in self.mem[agent].orchestrator.store.get_active_set():
                if i.id in before:
                    gain[i.id] = max(gain.get(i.id, 0.0), i.attention.sti - before[i.id])


def decide_next_rows(T):
    has_move = {(t["round"], t["speaker"]) for t in T if t["move"] is not None}
    seen, out = set(), set()
    for k, t in enumerate(T):
        key = (t["round"], t["speaker"])
        if key in seen:
            continue
        if t["move"] is not None or key not in has_move:
            out.add(k); seen.add(key)
    return out


def main(run_dir, out_path, scratch, max_round=10**9):
    run_dir = Path(run_dir)
    T = [json.loads(l) for l in open(run_dir / "transcript.jsonl")]
    T = [t for t in T if t["round"] <= max_round]
    meta = json.loads((run_dir / "omega_run.json").read_text())
    topic = meta.get("topic") or json.loads((run_dir / "flags.json").read_text()).get("topic")
    names = list(dict.fromkeys(t["speaker"] for t in T))
    mem = Probe(Path(scratch), names, path=WMTM_RUN, check_pin=False)  # pin is 007ca48; the order fixes eb34fb6
    mem.gains = {}
    dn = decide_next_rows(T)
    cyc, first_seen, last_text = {a: 0 for a in names}, {a: {} for a in names}, None
    fo = open(out_path, "w")
    content_seen = set()

    def read(a, phase, t):
        orch = mem.mem[a].orchestrator
        act = orch.store.get_active_set() if orch else []
        fs = first_seen[a]
        for i in act:
            fs.setdefault(i.id, cyc[a])
        S = [g.Snap.make(i.id, i.content, i.attention.sti, i.attention.lti, fs[i.id]) for i in act]
        gain = mem.gains.pop(a, {})
        before = {s.iid: s.sti - gain.get(s.iid, 0.0) for s in S}
        needs = g.all_needs(S, a, cyc[a], before)
        assert len(S) <= 60 and all(0.0 <= v <= 1.0 for v in needs.values()), (a, phase, t["turn"])
        rnds = [s.rnd for s in S if s.rnd is not None]
        rec = {"run": run_dir.name, "agent": a, "round": t["round"], "turn": t["turn"], "cycle": cyc[a],
               "phase": phase, "kind": (t["move"] or {}).get("kind"), "needs": needs, "n_items": len(S),
               "n_parsed": len(rnds), "n_last20": sum(r > t["round"] - 20 for r in rnds),
               "ids_sha": hashlib.sha256("|".join(sorted(s.iid for s in S)).encode()).hexdigest()[:16]}
        for s in S:
            if s.iid not in content_seen:
                content_seen.add(s.iid)
                fo.write(json.dumps({"item": s.iid, "content": s.content}) + "\n")
        rec["snap"] = [[s.iid, round(s.sti, 6), round(s.lti, 6), s.admit_cycle] for s in S]
        rec["gain"] = {k: round(v, 6) for k, v in gain.items() if v > 1e-9}
        fo.write(json.dumps(rec) + "\n")

    for k, t in enumerate(T):
        a = t["speaker"]
        if k in dn:
            read(a, "before", t)
            mv = t["move"]
            q = mv["task"] if mv else (last_text or topic or "Describe what you do next.")
            hide = t["round"] if mv and mv.get("hide_current_round") else None
            mem.context_for(a, q, hide_round=hide)
            cyc[a] += 1
        for n in names:
            mem.observe(n, t)
        last_text = t["text"]
        if k in dn:
            read(a, "after", t)
    fo.close()
    print(json.dumps({"run": run_dir.name, "rows": len(T), "cycles": cyc, "wmtm": mem.commit[:7],
                      "pinned": PINNED_WMTM[:7], "flags": mem.wmtm_effective[names[0]], "semantic": mem.semantic}))


if __name__ == "__main__":
    main(*sys.argv[1:4], *(int(x) for x in sys.argv[4:5]))
