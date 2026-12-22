"""G1c driver: two agents hold different texts under one item id; each must get its own text back (stub memory, no replay)."""
import importlib.util as u
import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace as NS

TOOLS = Path(__file__).resolve().parents[1] / "tools"
IID = "ep-note-20260101T000000Z"
TEXT = {"A": "[round 1] A: birds magnetic compass", "B": "[round 1] B: pastry butter flour"}


def load(name):
    s = u.spec_from_file_location(name, TOOLS / f"{name}.py")
    m = u.module_from_spec(s); s.loader.exec_module(m)
    return m


class StubMemory:
    commit, wmtm_effective, semantic = "stub000", {"A": {}, "B": {}}, False

    def __init__(self, scratch, names, path=None, check_pin=True):
        def store(a):
            item = NS(id=IID, content=TEXT[a], attention=NS(sti=1.0, lti=1.0))
            return NS(orchestrator=NS(store=NS(get_active_set=lambda: [item])))
        self.mem = {a: store(a) for a in names}

    def context_for(self, *a, **k):
        pass

    def observe(self, *a):
        pass


def replay(src, tmp_path, monkeypatch):
    """Run the driver source on a two-turn transcript; return the text each agent's reads get offline."""
    monkeypatch.setattr(sys, "path", list(sys.path))
    for n in ("omega_collapse", "omega_collapse.memgoal", "omega_collapse.memgoal.wmtm_memory", "g1_sensors"):
        monkeypatch.setitem(sys.modules, n, types.ModuleType(n))
    stub = sys.modules["omega_collapse.memgoal.wmtm_memory"]
    stub.WMTMMemory, stub.PINNED_WMTM = StubMemory, "stub000"
    run = tmp_path / "run"; run.mkdir()
    T = [{"round": 1, "turn": i, "speaker": a, "text": TEXT[a], "move": {"kind": "x", "task": "t"}} for i, a in enumerate("AB")]
    (run / "transcript.jsonl").write_text("".join(json.dumps(t) + "\n" for t in T))
    (run / "omega_run.json").write_text(json.dumps({"topic": "t"}))
    ns = {"__name__": "driver", "__file__": str(TOOLS / "g1b_replay.py")}
    exec(compile(src, "driver", "exec"), ns)
    out = tmp_path / "snap.jsonl"
    ns["main"](run, out, tmp_path / "scratch")
    needs = load("g1b_needs")
    needs.main(out, tmp_path / "needs.jsonl")  # the unchanged offline step reads the prefixed ids
    content, got = {}, {"A": set(), "B": set()}
    for r in map(json.loads, open(out)):
        if "item" in r:
            content[r["item"]] = r["content"]
        else:
            got[r["agent"]] |= {s.content for s in needs.cal.snaps(r, content, {})}
    return got


def test_each_agent_gets_its_own_text(tmp_path, monkeypatch):
    assert replay(load("g1c_replay").driver_source(), tmp_path, monkeypatch) == {a: {TEXT[a]} for a in "AB"}


def test_old_driver_mixes_the_texts(tmp_path, monkeypatch):
    got = replay((TOOLS / "g1b_replay.py").read_text(), tmp_path, monkeypatch)
    assert got == {"A": {TEXT["A"]}, "B": {TEXT["A"]}}  # the bug in G1b's driver


def test_only_folder_and_stored_ids_change():
    m = load("g1c_replay")
    old, new = m.DRIVER.read_text().split("\n"), m.driver_source().split("\n")
    assert len(old) == len(new) and sum(a != b for a, b in zip(old, new)) == 6
