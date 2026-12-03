#!/usr/bin/env python3
"""t-2026-11-24-wmtm-s1-shadow-bundle: build the master_ops spec for the 20 notes from one frozen parse run (no parser calls).
ARM: off | xr (R-01 extra rules; R-11 Not Current/Valid wording applies at admission whenever their goals exist)
     | ni (R-12 note-implication goals; shadow_note_impl_premise stays off) | lr (P-03 label replace) | cl (P-01 class_links) | all
Note dates from the note id as created_at (stub store). Usage: build_spec_s1.py NOTE_IDS PARSED SPH_TEMPLATES OUT_SPEC ARM REPO"""
import sys, json, datetime as dt
sys.path.insert(0, sys.argv[6])
from wmtm import pc_shadow as PS, runtime_config as rc, semparse_adapter as SA
calls = {}
for name in ("narrow_preload", "parse", "parse_sentence", "parse_text"):
    f = getattr(SA, name, None)
    if callable(f):
        calls[name] = 0
        def spy(*a, _f=f, _n=name, **k):
            calls[_n] += 1; return _f(*a, **k)
        setattr(SA, name, spy)
class It:
    def __init__(s, i):
        s.id = i; s.source_type = "note"
        s.created_at = dt.datetime.strptime(i.split("-")[-1], "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
class St:
    def __init__(s, ids): s.ids = ids
    def get_active_set(s): return [It(i) for i in s.ids]
ids_path, parsed, tdir, out, arm = sys.argv[1:6]
assert arm in ("off", "xr", "ni", "lr", "cl", "all"), arm
notes = [l.strip() for l in open(ids_path) if l.strip()]
cfg = rc.resolve()
cfg.update(shadow_load_order="master_ops", shadow_sph_templates=tdir, shadow_master_parsed=parsed, shadow_max_goals=0)
on = lambda a: arm in (a, "all")
cfg["shadow_extra_rules"] = on("xr")
cfg["shadow_note_impl_goals"] = on("ni")
cfg["shadow_note_impl_premise"] = False
cfg["shadow_label_replace"] = on("lr")
cfg["class_links"] = on("cl")
cfg["shadow_reference_time"] = False
sp = PS.build_snapshot(St(notes), k=len(notes), cfg=cfg)
sp.pop("ts", None)
json.dump(sp, open(out, "w"), sort_keys=True)
print(json.dumps({"arm": arm, "goals": len(sp["goals"]), "master_ops": len(sp["master_ops"]),
                  "master_meta": sp["master_meta"], "semparse_items": sp["semparse_items"], "unparsed_items": sp["unparsed_items"],
                  "spy": calls}, sort_keys=True, default=str))
