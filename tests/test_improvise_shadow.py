"""t-2026-12-09-wmtm-improvise-shadow: the improvise shadow worker never touches the live path."""
import hashlib, json, os, re

import pytest

from wmtm.workers import improvise_shadow as IS
from wmtm import parse_budget as PB

HITL = os.environ.get("WMTM_TEST_HITL_EA", os.path.join(os.path.dirname(__file__), "..", "..", "..", "protocosmo2",
                                                        "iter-port", "repos", "vendor", "semparse-hitl-ea005032"))


def _blocks():
    import sys
    t = os.path.join(os.path.abspath(HITL), "templates")
    if not os.path.isdir(t):
        pytest.skip("no ea005032 checkout")
    if t not in sys.path:
        sys.path.insert(0, t)
    from tmpl import blocks as B
    return B


def _live(tmp_path, docs=(("d1", 3), ("d2", 2))):
    live = tmp_path / "semparse_cache" / "sent1"; live.mkdir(parents=True)
    p = live / "parsed.jsonl"
    with open(p, "w") as fh:
        for d, n in docs:
            for s in range(1, n + 1):
                row = {"id": "%s.s%d" % (d, s), "dataset": "wmtm-sp2", "doc": d, "sent": s, "text": "Sentence %d of %s." % (s, d),
                       "reply": {"response": {"instances": []}, "mode": "default", "item": {"id": "x"}}}
                fh.write(json.dumps(row) + "\n")
        fh.write(json.dumps({"id": "bad.s1", "doc": "bad", "sent": 1, "text": "t", "reply": {"error": "x"}}) + "\n")
    return p


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


class FakeParse:
    def __init__(self, mode="improvise", err=None, exc=None):
        self.call_ids, self.seen, self.mode, self.err, self.exc = [], [], mode, err, exc

    def __call__(self, text, item_id, context=None):
        self.seen.append((item_id, context))
        self.call_ids.append("c%d" % len(self.seen))
        if self.exc:
            raise self.exc
        if self.err:
            return {"item": {"id": item_id}, "response": None, "error": self.err, "mode": self.mode}
        import hashlib as h
        ctx = h.sha256(context.encode()).hexdigest() if context else None
        return {"item": {"id": item_id, "text": text, "context_sha256": ctx}, "mode": self.mode,
                "response": {"instances": [{"template": "Thing", "args": {"x": "a%d" % len(self.seen)}}]},
                "improvised": ["n"]}


def test_off_by_default(capsys):
    from wmtm import runtime_config as rc
    assert rc.resolve()["improvise_shadow"] is False
    assert IS.main([]) == 0 and '"status": "off"' in capsys.readouterr().out


def test_parses_blocks_in_order_live_untouched(tmp_path):
    B = _blocks(); p = _live(tmp_path); before = _sha(p); mtime = os.stat(p).st_mtime_ns
    rows = IS.live_rows(str(p)); assert len(rows) == 5
    store = tmp_path / "shadow"; f = FakeParse()
    res = IS.run(rows, f, B, str(store))
    assert res["done"] and res["stop"] is None and len(res["calls"]) == 5
    assert [i for i, _ in f.seen] == ["d1.s1", "d1.s2", "d1.s3", "d2.s1", "d2.s2"]
    assert f.seen[0][1] is None and f.seen[1][1]          # sentence 2 gets sentence 1 as context
    assert _sha(p) == before and os.stat(p).st_mtime_ns == mtime
    assert sorted(os.listdir(p.parent)) == ["parsed.jsonl"]
    again = IS.run(rows, FakeParse(), B, str(store))      # resume: nothing left
    assert again["done"] and again["calls"] == []


def test_n_limits_calls(tmp_path):
    B = _blocks(); rows = IS.live_rows(str(_live(tmp_path)))
    res = IS.run(rows, FakeParse(), B, str(tmp_path / "s"), n=2)
    assert len(res["calls"]) == 2 and res["stop"].startswith("n=2")


@pytest.mark.parametrize("kw,why", [({"err": "HTTP 429 Too Many Requests"}, "limit error"),
                                    ({"exc": RuntimeError("usage limit reached")}, "limit error"),
                                    ({"mode": "default"}, "structural"),
                                    ({"exc": PB.ShareFull("share full")}, "share_full"),
                                    ({"err": "bad json"}, "canary")])
def test_stops(tmp_path, kw, why):
    B = _blocks(); rows = IS.live_rows(str(_live(tmp_path)))
    res = IS.run(rows, FakeParse(**kw), B, str(tmp_path / "s"))
    assert not res["done"] and res["stop"].startswith(why) and len(res["calls"]) <= 1


def test_stop_file(tmp_path):
    B = _blocks(); rows = IS.live_rows(str(_live(tmp_path)))
    s = tmp_path / "s"; s.mkdir(); (s / "STOP").write_text("x")
    res = IS.run(rows, FakeParse(), B, str(s))
    assert res["stop"] == "STOP file present" and res["calls"] == []


def test_store_inside_live_refused(tmp_path):
    cfg = {"semparse_dir": str(tmp_path / "semparse_cache"), "parse_live_dir": ""}
    with pytest.raises(PB.LiveDirWriteRefused):
        IS.check_store(str(tmp_path / "semparse_cache" / "sent1" / "x"), cfg)
    assert IS.check_store(str(tmp_path / "improvise_shadow"), cfg)


def test_task_budget_refuses_live_dir(tmp_path):
    live = tmp_path / "live"; live.mkdir()
    with pytest.raises(PB.LiveDirWriteRefused):
        PB.ParseBudget("task", cfg={"parse_live_dir": str(live), "parse_budget_dir": str(tmp_path / "b")},
                       cache_dir=str(live / "x"))


def test_docs_window_newest_first(tmp_path):
    p = _live(tmp_path)
    rows = IS.live_rows(str(p), docs=1)
    assert [r["id"] for r in rows] == ["d2.s1", "d2.s2"]
    rows = IS.live_rows(str(p), docs=2)
    assert [r["doc"] for r in rows] == ["d2", "d2", "d1", "d1", "d1"]


def test_baseline_skips_docs(tmp_path, monkeypatch):
    p = _live(tmp_path)
    b = tmp_path / "base.json"; b.write_text('["d1"]')
    rows = [r for r in IS.live_rows(str(p)) if r.get("doc") not in set(__import__("json").loads(b.read_text()))]
    assert {r["doc"] for r in rows} == {"d2"}
