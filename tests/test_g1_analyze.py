"""Known-answer tests for tools/g1_analyze.py on synthetic replay rows."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import g1_analyze as A  # noqa: E402

N0 = {n: 0.5 for n in A.NEEDS}


def _rows(p, kinds_drop):
    with open(p, "w") as f:
        t = 0
        for rep in range(4):
            for k, drop in kinds_drop.items():
                f.write(json.dumps({"run": "R_x", "agent": "A", "turn": t, "round": 196 + rep, "phase": "before", "kind": k,
                                    "needs": N0, "n_items": 60, "n_last20": 25}) + "\n")
                after = dict(N0); after[A.PRIMARY[k]] = 0.5 - drop - 0.01 * rep
                f.write(json.dumps({"run": "R_x", "agent": "A", "turn": t, "round": 196 + rep, "phase": "after", "kind": k,
                                    "needs": after, "n_items": 60, "n_last20": 25}) + "\n")
                t += 1


def test_pass_and_fail(tmp_path):
    p = tmp_path / "r.jsonl"; o = tmp_path / "o.json"
    _rows(p, {k: 0.2 for k in A.PRIMARY})
    A.main(str(o), [str(p)], [str(p)])
    r = json.load(open(o))
    assert r["row2"]["pass"] and r["row3"]["pass"] and r["row3"]["mean_last20_at200"] == 25
    assert r["row1"]["eta2"]["coverage"] == 0.0 and r["row1"]["eta2"]["uptake"] > 0.9
    _rows(p, {k: -0.2 for k in A.PRIMARY})          # needs rise: row 2 must fail
    A.main(str(o), [str(p)], [str(p)])
    assert json.load(open(o))["row2"]["pass"] is False
