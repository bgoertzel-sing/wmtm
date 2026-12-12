"""Ablation: why static retire (18 shaped) differs from replay (13 shaped) on 69b4f26.
Usage: python3 ablate_window_rw2.py <replay journal.metta>
Prints shaped superseded count as-is, and with replay-time empty-event_note clusters treated as writeback.
"""
import sys, collections
sys.path.insert(0, ".")
from wmtm.recall_bridge import parse_journal
from wmtm import api, corrections_v2 as C2
cl = parse_journal(api.resolve_supersedes(open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines(True)))
def run(tag):
    _, log = C2._apply(cl)
    sh = [r for r in log if str(r["by_cluster"]).startswith("seed-S")]
    sup = sorted(r["by_cluster"][-2:] for r in sh if r["reason"] == "superseded-by-correction-v2")
    print(tag, dict(collections.Counter(r["reason"] for r in sh)), sup)
orig = C2.is_writeback
run("A_asis")
emp = {c.id for c in cl if not (c.event_note or "").strip()}
C2.is_writeback = lambda cid: orig(cid) or cid in emp
run("D_empty_event_note_as_writeback")
C2.is_writeback = orig
