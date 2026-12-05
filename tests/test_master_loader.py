"""master-adopt-v2: the recipe loader (wmtm/master_loader.py) on synthetic notes only (no note-derived content).
Needs the sph 24e37182 templates: WMTM_PC_SHADOW_SPH_TEMPLATES=<checkout>/templates."""
import os, pytest
from wmtm import master_loader as ML

T = os.environ.get("WMTM_PC_SHADOW_SPH_TEMPLATES", "")
pytestmark = pytest.mark.skipif(not (T and os.path.isfile(os.path.join(T, "tmpl", "lower.py"))), reason="sph templates not set")


def _note(*sents):
    ML._tmpl(T)
    from tmpl import blocks as B
    return [{"k": k, "text": t, "instances": B.qualify(i, k)} for k, (t, i) in enumerate(sents, 1)]


def _sold(name, cls="quilt", mods=None):
    w = {"t": "witness", "id": "x1", "class": cls}
    if mods: w["mods"] = mods
    return [{"t": "named-entity", "id": "n1", "name": name}, w,
            {"t": "transfer", "id": "e1", "verb": "sell", "giver": "@n1", "object": "@x1", "tense": "past"}]


def _plan(notes, **kw):
    ML._tmpl(T)
    return ML.plan(T, notes, **kw)


def test_shared_class_definition_loaded_once():
    ops, meta = _plan([("na", _note(("A progress report was sold.", _sold("Lamine", "report", ["progress"])))),
                       ("nb", _note(("A progress report was sold.", _sold("Yusra", "report", ["progress"]))))], rules=False)
    defs = [x for k, x in ops if k == "atom" and x.startswith("(: kind__report__mod_progress ")]
    assert len(defs) == 1
    assert meta["notes"]["na"]["definitions"] >= 1 and meta["notes"]["nb"]["definitions_shared"] >= 1


def test_named_individual_shared_via_name_table():
    ops, meta = _plan([("na", _note(("Lamine sold a quilt.", _sold("Lamine")))),
                       ("nb", _note(("Lamine sold a quilt.", _sold("Lamine"))))], rules=False)
    atoms = [x for k, x in ops if k == "atom"]
    assert any("(Name lamine " in a for a in atoms)
    assert not any("sk_lamine" in a for a in atoms)
    quilts = {a.split("(Member ")[1].split()[0] for a in atoms if "(Member " in a and " quilt)" in a}
    assert len(quilts) == 2 and all(q.endswith(("__na", "__nb")) for q in quilts)   # witnesses kept apart


def test_predicates_declared_before_load():
    ops, meta = _plan([("na", _note(("A progress report was sold.", _sold("Lamine", "report", ["progress"]))))])
    first_atom = next(i for i, (k, _) in enumerate(ops) if k == "atom")
    assert meta["kb_predicates"] > 0 and all(k == "pred" for k, _ in ops[:meta["kb_predicates"]])
    assert first_atom >= meta["kb_predicates"] and meta["rules"] > 0
    pos = {x: i for i, (k, x) in enumerate(ops) if k == "pred"}
    assert "report__mod_progress" in pos
    use = next(i for i, (k, x) in enumerate(ops) if k == "atom" and "report__mod_progress" in x)
    assert pos["report__mod_progress"] < use


def test_statement_labels_unique_across_notes():
    ops, meta = _plan([("na", _note(("Lamine sold a quilt.", _sold("Lamine")))),
                       ("nb", _note(("Yusra sold a quilt.", _sold("Yusra"))))], rules=False)
    import re as _re
    labs = [_re.match(r"\(: (\S+) ", x).group(1) for k, x in ops if k == "atom" and not x.startswith("(: kind__")
            and not x.startswith("(: by_")]
    assert len(labs) == len(set(labs))
    assert any(l.endswith("__na") for l in labs) and any(l.endswith("__nb") for l in labs)


# t-2026-11-15-wmtm-master-shadow-wiring: goal builder + cached-parse note reader (synthetic only)

def test_rule_goals_forward_one_step():
    rule = "(: r1 (Implication (Member $x quilt) (Member $x textile)) (STV 1.0 0.9))"
    ops = [("pred", "Member"), ("atom", rule),
           ("atom", "(: s1 (Member q1 quilt) (STV 1.0 0.9))"),
           ("atom", "(: s2 (Member q2 quilt) (STV 1.0 0.9))"),
           ("atom", "(: s3 (Member q2 textile) (STV 1.0 0.9))")]
    goals, per = ML.rule_goals(ops, [rule])
    assert goals == {"(Member q1 textile)": "r1"}          # q2 already stated -> not a goal
    assert per == {"r1": 1}


def test_rule_goals_ignores_unseeded_implications():
    rule = "(: r1 (Implication (Member $x quilt) (Member $x textile)) (STV 1.0 0.9))"
    ops = [("atom", rule), ("atom", "(: s1 (Member q1 quilt) (STV 1.0 0.9))")]
    goals, _ = ML.rule_goals(ops, [])
    assert goals == {}


def test_notes_from_parsed_missing_cache_reports_absent(tmp_path):
    notes, info = ML.notes_from_parsed(T, str(tmp_path / "none.jsonl"), ["na", "nb"])
    assert notes == [] and info["complete"] == 0 and info["absent"] == ["na", "nb"]


# review 1, finding 3: build_snapshot with shadow_load_order=master_ops (synthetic parsed.jsonl, no note-derived content)

def _parsed_rows(doc, sents, good=True):
    """Rows of a sentence-mode parsed.jsonl for one synthetic note: each reply made under the context of the earlier
    sentences (context_sha256 as tmpl.blocks.walk checks it)."""
    ML._tmpl(T)
    from tmpl import blocks as B
    rows, prior = [], []
    for k, (text, inst) in enumerate(sents, 1):
        ctx = B.context_section(prior)
        reply = {"response": {"instances": inst, "unmapped": []},
                 "item": {"context_sha256": B._sha(ctx) if ctx else None}}
        if not good:
            reply = {"error": "synthetic failure"}
        rows.append({"id": "%s.s%02d" % (doc, k), "dataset": "syn", "doc": doc, "sent": k, "text": text, "reply": reply})
        prior.append({"k": k, "text": text, "instances": B.qualify(inst, k)})
    return rows


class _It:
    def __init__(s, i, st="note"): s.id = i; s.source_type = st


class _St:
    def __init__(s, ids): s.items = [_It(*x) if isinstance(x, tuple) else _It(x) for x in ids]
    def get_active_set(s): return list(s.items)


def _snap(tmp_path, ids, rows, **over):
    import json
    from wmtm import pc_shadow as PS, runtime_config as rc
    p = tmp_path / "parsed.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    cfg = rc.resolve()
    cfg.update(shadow_load_order="master_ops", shadow_sph_templates=T, shadow_master_parsed=str(p), shadow_max_goals=0)
    cfg.update(over)
    return PS.build_snapshot(_St(ids), k=len(ids), cfg=cfg)


def _rows_two_notes():
    return (_parsed_rows("na", [("A progress report was sold.", _sold("Lamine", "report", ["progress"]))])
            + _parsed_rows("nb", [("A progress report was sold.", _sold("Yusra", "report", ["progress"]))]))


def test_build_snapshot_master_ops_recipe_order_and_sources(tmp_path):
    sp = _snap(tmp_path, ["na", "nb", "nc", ("d1", "derived")], _rows_two_notes()
               + _parsed_rows("nbad", [("Lamine sold a quilt.", _sold("Lamine"))], good=False))
    ops, meta = sp["master_ops"], sp["master_meta"]
    assert sp["load_order"] == "master_ops" and sp["atoms"] == []
    assert meta["kb_predicates"] > 0 and all(k == "pred" for k, _ in ops[:meta["kb_predicates"]])
    rules = ML.seeded_rules(T)
    assert [x for _, x in ops[meta["kb_predicates"]:meta["kb_predicates"] + len(rules)]] == list(dict.fromkeys(rules))
    atoms = [x for k, x in ops if k == "atom"]; preds = [x for k, x in ops if k == "pred"]
    assert len(atoms) == len(set(atoms)) and len(preds) == len(set(preds))
    defs = [x for x in atoms if x.startswith("(: kind__report__mod_progress ")]
    assert len(defs) == 1 and meta["shared_definitions"] >= 1                     # shared definition once
    srcs = {s for v in sp["atom_src"].values() for s in (v if isinstance(v, (list, tuple, set)) else [v])}
    assert {"na", "nb"} <= srcs and sp["label_fact"]                              # sources present in the spec
    assert sp["master_notes"]["complete"] == 2 and sp["master_notes"]["absent"] == ["nc"]
    assert sp["semparse_items"] == 2 and sp["unparsed_items"] == 1 and sp["derived_items"] == 1


def test_build_snapshot_master_ops_deterministic_no_narrow_preload(tmp_path, monkeypatch):
    from wmtm import semparse_adapter as SA
    calls = []
    monkeypatch.setattr(SA, "narrow_preload", lambda *a, **k: calls.append(1))
    a = _snap(tmp_path, ["na", "nb"], _rows_two_notes())
    b = _snap(tmp_path, ["nb", "na"], _rows_two_notes())                     # store order must not matter
    assert a["master_ops"] == b["master_ops"] and a["goals"] == b["goals"] and calls == []


def test_build_snapshot_master_ops_goal_cap_and_templates_required(tmp_path):
    full = _snap(tmp_path, ["na", "nb"], _rows_two_notes())
    if full["goal_total"] > 1:
        cap = _snap(tmp_path, ["na", "nb"], _rows_two_notes(), shadow_max_goals=1)
        assert cap["goals"] == full["goals"][:1] and cap["goal_total"] == full["goal_total"]
    with pytest.raises(RuntimeError):
        _snap(tmp_path, ["na"], _rows_two_notes(), shadow_sph_templates="")


def test_build_snapshot_flag_off_has_no_master_ops(tmp_path, monkeypatch):
    import _fake_semparse; _fake_semparse.install(monkeypatch)
    from wmtm import pc_shadow as PS, runtime_config as rc
    from wmtm.store import WMTMStore
    st = WMTMStore(); st.admit("s0", "cat is a mammal", source_type="recalled", initial_sti=1.0)
    for lo in (None, "legacy", ""):
        cfg = rc.resolve(); cfg.update(shadow_master_parsed=str(tmp_path / "bogus.jsonl"), shadow_sph_templates=T)
        if lo is not None: cfg["shadow_load_order"] = lo
        sp = PS.build_snapshot(st, k=1, cfg=cfg)
        assert "master_ops" not in sp and sp.get("load_order") != "master_ops"



# Keys of master_meta written by the base (wmtm 24b0442) master_ops build; flag off must write exactly these.
BASE_META_KEYS = {"kb_predicates", "rules", "shared_definitions", "ops"}


def test_extra_rules_after_seeded_rules_flag_off_by_default():
    """t-2026-11-17-wmtm-extra-rules-v2: plan(extra=True) loads the extra rules right after the seeded rules;
    plan() without the flag writes no extra_rules key in meta."""
    off, moff = _plan([])
    base, mbase = _plan([], extra=False)
    on, mon = _plan([], extra=True)
    xr = ML.extra_rules()
    assert "extra_rules" not in moff and off == base and moff == mbase
    assert not any(a in xr for k, a in off if k == "atom")
    assert mon["extra_rules"] == len(xr) == 4
    assert on[:len(off)] == off and [a for k, a in on[len(off):]] == xr
    from wmtm import runtime_config as rc
    assert rc.resolve()["shadow_extra_rules"] is False


def test_build_snapshot_extra_rules_flag_off_byte_identical(tmp_path):
    """t-2026-11-17-wmtm-extra-rules-v2: with shadow_extra_rules off (False, or the key absent as at 24b0442),
    the master_ops spec is byte-identical, master_meta included, and master_meta has only the base keys.
    Flag on: the extra rules are appended after the seeded rules and master_meta gains extra_rules; nothing else
    in the recipe moves."""
    import json
    rows = _rows_two_notes()
    def dump(sp):
        sp = dict(sp); sp.pop("ts", None)
        return json.dumps(sp, sort_keys=True).encode()
    off = _snap(tmp_path, ["na", "nb"], rows, shadow_extra_rules=False)
    from wmtm import runtime_config as rc
    cfg_absent = {k: v for k, v in rc.resolve().items() if k != "shadow_extra_rules"}
    from wmtm import pc_shadow as PS
    p = tmp_path / "parsed.jsonl"
    cfg_absent.update(shadow_load_order="master_ops", shadow_sph_templates=T, shadow_master_parsed=str(p), shadow_max_goals=0)
    absent = PS.build_snapshot(_St(["na", "nb"]), k=2, cfg=cfg_absent)
    assert dump(off) == dump(absent)
    assert set(off["master_meta"]) == BASE_META_KEYS
    assert not any(x in ML.extra_rules() for _, x in off["master_ops"])
    assert not any(str(g).startswith("xr_") for g in off["rule_candidates"])
    on = _snap(tmp_path, ["na", "nb"], rows, shadow_extra_rules=True)
    assert set(on["master_meta"]) == BASE_META_KEYS | {"extra_rules"} and on["master_meta"]["extra_rules"] == 4
    n = off["master_meta"]["kb_predicates"] + off["master_meta"]["rules"]
    assert on["master_ops"][:n] == off["master_ops"][:n] and on["master_ops"][n + 4:] == off["master_ops"][n:]
    assert {g: r for g, r in on["goal_rule"].items() if not r.startswith("xr_")} == off["goal_rule"]


def test_coref_mention_same_symbol_as_theme_argument():
    """t-2026-11-17-wmtm-steps-3-5 step 3: the Coref atom's mention symbol is the same symbol as the Theme argument of
    the later event, and its antecedent is the earlier sentence's symbol, so coref_theme can fire."""
    s1 = [{"t": "named-entity", "id": "n1", "name": "Mira"}, {"t": "witness", "id": "x1", "class": "guitar", "mods": ["old"]},
          {"t": "activity", "id": "e1", "verb": "tune", "actor": "@n1", "patient": "@x1", "tense": "past"}]
    s2 = [{"t": "mention", "id": "m1", "word": "she"}, {"t": "mention", "id": "m2", "word": "it"},
          {"t": "transfer", "id": "e1", "verb": "sell", "giver": "@m1", "object": "@m2", "tense": "past"},
          {"t": "coref", "id": "c1", "mention": "@m1", "antecedent": "@s1.n1", "certainty": "certain"},
          {"t": "coref", "id": "c2", "mention": "@m2", "antecedent": "@s1.x1", "certainty": "certain"}]
    ops, _ = _plan([("nm", _note(("Mira tuned the old guitar.", s1), ("She then sold it.", s2)))], rules=False)
    atoms = [a for k, a in ops if k == "atom"]
    import re
    coref = [a for a in atoms if "(Coref sk_it_" in a]
    assert len(coref) == 1
    mention, ante = re.search(r"\(Coref (\S+) (\S+)\)", coref[0]).groups()
    assert ante.startswith("sk_guitar_") and ante.endswith("__nm")
    assert any(f"(Theme " in a and f" {mention})" in a for a in atoms)          # sell's Theme argument is the mention
    assert any(f" {ante})" in a and "tune" in a or f"(Patient " in a and f" {ante})" in a for a in atoms)


def _ladder_note():
    s1 = [{"t": "witness", "id": "x1", "class": "ladder"},
          {"t": "motion", "id": "m1", "verb": "bring", "moved": "@x1", "tense": "present"},
          {"t": "imperative", "id": "s1", "over": ["@m1"]}]
    s2 = [{"t": "mention", "id": "m1", "word": "it"},
          {"t": "copular", "id": "c1", "subject": "@m1", "predicate": "tall", "form": "adjective", "tense": "present"},
          {"t": "coref", "id": "c2", "mention": "@m1", "antecedent": "@s1.x1", "certainty": "certain"}]
    return _note(("Bring a ladder.", s1), ("It is tall.", s2))


def test_label_replace_later_statement_wins_flag_off_by_default():
    """t-2026-11-17-wmtm-steps-3-5 step 4 (Man Hin 2026-11-17): a statement re-issued under a repeated label
    (blocks revision-needed) replaces the earlier one when label_replace is on; off, plan() is unchanged."""
    off, moff = _plan([("nl", _ladder_note())], rules=False)
    on, mon = _plan([("nl", _ladder_note())], rules=False, label_replace=True)
    lab = lambda ops: [a.split()[1] for k, a in ops if k == "atom" and a.startswith("(: ")]
    assert "label_replaced" not in moff
    assert lab(off).count("s1_s1_directive__nl") == 2
    assert mon["label_replaced"] == 1 and lab(on).count("s1_s1_directive__nl") == 1
    d = [a for k, a in on if k == "atom" and a.startswith("(: s1_s1_directive__nl")][0]
    assert "(Member sk_ladder_1__nl ladder)" not in d                     # the later (re-issued) form is the one kept
    assert [o for o in off if o not in on] == [("atom", [a for k, a in off if k == "atom" and a.startswith("(: s1_s1_directive__nl")][0])]
    two, _ = _plan([("na", _ladder_note()), ("nb", _ladder_note())], rules=False, label_replace=True)
    assert lab(two).count("s1_s1_directive__na") == 1 and lab(two).count("s1_s1_directive__nb") == 1


def test_label_replace_flag_threads_through_snapshot(tmp_path):
    rows = _rows_two_notes()
    import json
    def dump(sp):
        sp = dict(sp); sp.pop("ts", None); return json.dumps(sp, sort_keys=True).encode()
    assert dump(_snap(tmp_path, ["na", "nb"], rows)) == dump(_snap(tmp_path, ["na", "nb"], rows, shadow_label_replace=False))
    on = _snap(tmp_path, ["na", "nb"], rows, shadow_label_replace=True)
    assert on["master_meta"]["label_replaced"] == 0


def test_reference_time_anchors_now_calendar_fields():
    """t-2026-11-17-wmtm-steps-3-5 step 5: a note's reference time reaches block_records, so the @now anchor of a
    deictic gets calendar fields; without one, plan() output is unchanged."""
    from tmpl import blocks as B
    s1 = [{"t": "named-entity", "id": "n1", "name": "Marisol"},
          {"t": "activity", "id": "v1", "verb": "laugh", "actor": "@n1", "tense": "past"},
          {"t": "time", "id": "t1", "event": "@v1", "deictic": "yesterday", "anchor": "@now", "span": "yesterday"}]
    note = [{"k": 1, "text": "Marisol laughed yesterday.", "instances": B.qualify(s1, 1)}]
    off, _ = _plan([("nd", note)], rules=False)
    none, _ = _plan([("nd", note)], rules=False, reference_times={"other": "2026-11-16T09:30"})
    on, _ = _plan([("nd", note)], rules=False, reference_times={"nd": "2026-11-16T09:30"})
    assert off == none
    atoms = [a for k, a in on if k == "atom"]
    assert any("(BeforeBy sk_time_1__nd sk_now_1__nd 1 day)" in a for a in atoms)
    for f in ("(Year sk_now_1__nd 2026)", "(Month sk_now_1__nd november)", "(Day sk_now_1__nd 16)"):
        assert any(f in a for a in atoms), f
    assert not any("(Year sk_now_1__nd" in a for k, a in off if k == "atom")

# t-2026-12-02-wmtm-prequery-stable-order: shadow_note_stable_order (default off)

def _snap_sd(tmp_path, ids, rows, sd, **over):
    import json
    from wmtm import pc_shadow as PS, runtime_config as rc
    p = tmp_path / "parsed.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    cfg = rc.resolve()
    cfg.update(shadow_load_order="master_ops", shadow_sph_templates=T, shadow_master_parsed=str(p), shadow_max_goals=0)
    cfg.update(over)
    return PS.build_snapshot(_St(ids), k=len(ids), cfg=cfg, state_dir=sd)


def test_stable_order_flag_off_byte_identical_and_no_state(tmp_path):
    import json
    from wmtm import runtime_config as rc, pc_shadow as PS
    def dump(sp):
        sp = dict(sp); sp.pop("ts", None)
        return json.dumps(sp, sort_keys=True).encode()
    sd = tmp_path / "sd"; sd.mkdir(); rows = _rows_two_notes()
    off = _snap_sd(tmp_path, ["na", "nb"], rows, str(sd), shadow_note_stable_order=False)
    base = _snap(tmp_path, ["na", "nb"], rows)                               # no state dir, as before this task
    cfg_absent = {k: v for k, v in rc.resolve().items() if k != "shadow_note_stable_order"}
    cfg_absent.update(shadow_load_order="master_ops", shadow_sph_templates=T,
                      shadow_master_parsed=str(tmp_path / "parsed.jsonl"), shadow_max_goals=0)
    absent = PS.build_snapshot(_St(["na", "nb"]), k=2, cfg=cfg_absent, state_dir=str(sd))
    assert dump(off) == dump(base) == dump(absent)
    assert set(off["master_meta"]) == BASE_META_KEYS and "note_starts" not in off
    assert not os.listdir(sd)                                               # flag off writes no state


def test_stable_order_on_keeps_order_new_note_appended(tmp_path):
    sd = tmp_path / "sd"; sd.mkdir()
    rows = (_parsed_rows("nc", [("A progress report was sold.", _sold("Omar", "report", ["progress"]))])
            + _rows_two_notes())                                            # cache order: nc, na, nb
    one = _snap_sd(tmp_path, ["na", "nb"], rows, str(sd), shadow_note_stable_order=True)
    two = _snap_sd(tmp_path, ["na", "nb", "nc"], rows, str(sd), shadow_note_stable_order=True)
    cache = _snap(tmp_path, ["na", "nb", "nc"], rows)
    so = two["master_meta"]["stable_order"]
    assert so["state"] == "loaded" and so["kept"] == 2 and so["appended"] == 1 and so["removed"] == 0
    n1 = len(one["master_ops"])
    assert two["master_ops"][:n1] == one["master_ops"]                      # last cycle's ops are a prefix
    assert cache["master_ops"][:n1] != one["master_ops"]                     # cache order puts nc first
    assert sorted(map(tuple, two["master_ops"])) == sorted(map(tuple, cache["master_ops"]))   # same ops, other order
    st = two["note_starts"]
    assert len(st) == 3 and st[0] >= two["master_meta"]["kb_predicates"] + two["master_meta"]["rules"]
    assert st[2] == n1                                                      # appended note starts after the old ops


# t-2026-12-05-wmtm-snapshot-note-guard: one note that raises in parse/emit is skipped, counted and logged by id;
# a clean note set gives a byte-identical snapshot (synthetic notes only, no note-derived content)

def _raise_for(monkeypatch, bad_id, exc=KeyError):
    """Make tmpl.blocks.block_records raise exc for the note whose first sentence text is bad_id's marker."""
    ML._tmpl(T)
    from tmpl import blocks as B
    real = B.block_records
    def fake(prior, *a, **k):
        if prior and prior[0].get("text") == "BAD " + bad_id:
            real(prior, *a, **k)            # still runs upstream first (any side effects happen as live)
            raise exc("s8.i1")
        return real(prior, *a, **k)
    monkeypatch.setattr(B, "block_records", fake)


def test_note_guard_skips_raising_note_rest_identical(monkeypatch, caplog):
    good = [("na", _note(("A progress report was sold.", _sold("Lamine", "report", ["progress"])))),
            ("nb", _note(("A progress report was sold.", _sold("Yusra", "report", ["progress"]))))]
    bad = ("nbad", _note(("BAD nbad", _sold("Omar", "report", ["progress"]))))
    base_ops, base_meta = _plan(good)
    _raise_for(monkeypatch, "nbad")
    import logging
    with caplog.at_level(logging.WARNING, logger="wmtm.master_loader"):
        ops, meta = _plan([good[0], bad, good[1]])
    assert ops == base_ops                                               # the bad note left nothing behind
    assert meta["notes_skipped_error"] == 1 and meta["notes_skipped"] == [["nbad", "KeyError"]]
    assert "nbad" not in meta["notes"]
    rest = {k: v for k, v in meta.items() if k not in ("notes_skipped_error", "notes_skipped")}
    assert rest == base_meta
    msgs = [r.getMessage() for r in caplog.records]
    assert msgs == ["master_loader.plan: note skipped: nbad KeyError"]   # id + exception type only


def test_note_guard_rolls_back_partial_note(monkeypatch):
    """A note that raises after it already added ops (here: in its second sentence's lowering) is fully undone."""
    good = [("na", _note(("A progress report was sold.", _sold("Lamine", "report", ["progress"]))))]
    two = ("nx", _note(("A quilt was sold.", _sold("Omar", "quilt", ["old"])), ("A quilt was sold.", _sold("Omar"))))
    base_ops, base_meta = _plan(good + [("na2", good[0][1])])
    real = ML._label_fact
    n = {"c": 0}
    def boom(s):
        if "__nx" in s:
            n["c"] += 1
            if n["c"] > 1:
                raise ValueError("late")
        return real(s)
    monkeypatch.setattr(ML, "_label_fact", boom)
    ops, meta = _plan(good + [two, ("na2", good[0][1])])
    assert n["c"] > 1 and meta["notes_skipped"] == [["nx", "ValueError"]]
    assert ops == base_ops
    assert {k: v for k, v in meta.items() if k not in ("notes_skipped_error", "notes_skipped")} == base_meta


def test_note_guard_clean_set_snapshot_byte_identical_no_new_keys(tmp_path):
    """No note raises: same ops, same meta keys as before the guard (BASE_META_KEYS), no notes_skipped* anywhere."""
    import json
    sp = _snap(tmp_path, ["na", "nb"], _rows_two_notes())
    assert set(sp["master_meta"]) == BASE_META_KEYS
    assert "notes_skipped" not in json.dumps(sp)


def test_note_guard_snapshot_records_skip(tmp_path, monkeypatch):
    rows = _rows_two_notes() + _parsed_rows("nbad", [("BAD nbad", _sold("Omar"))])
    _raise_for(monkeypatch, "nbad")
    sp = _snap(tmp_path, ["na", "nb", "nbad"], rows)
    assert sp["master_meta"]["notes_skipped_error"] == 1
    assert sp["master_meta"]["notes_skipped"] == [["nbad", "KeyError"]]
    clean = _snap(tmp_path, ["na", "nb"], _rows_two_notes())
    assert sp["master_ops"] == clean["master_ops"] and sp["goals"] == clean["goals"]


def test_note_guard_real_upstream_keyerror_mechanism():
    """The live failure's mechanism at semparse-hitl 24e37182, unpatched: a within-shape over an instance that mints no
    symbol (synthetic: frequency's occasion is an identity) makes emit.content_symbol raise a bare KeyError, which
    block_records does not catch.  The guard skips that note only (synthetic content; no note-derived text)."""
    ML._tmpl(T)
    from tmpl import emit as E
    bad = [{"t": "named-entity", "id": "n1", "name": "Bram"}, {"t": "named-entity", "id": "n2", "name": "Ines"},
           {"t": "identity", "id": "i1", "subject": "@n1", "object": "@n2"},
           {"t": "activity", "id": "e1", "verb": "tune", "actor": "@n1", "tense": "past"},
           {"t": "frequency", "id": "f1", "over": ["@e1"], "occasion": ["@i1"], "every": 1, "unit": "week"}]
    good = [("na", _note(("A progress report was sold.", _sold("Lamine", "report", ["progress"]))))]
    base_ops, base_meta = _plan(good)
    try:
        ops, meta = _plan([("nk", _note(("Bram tuned weekly.", bad)))] + good)
    except Exception as e:                       # cannot happen with the guard; kept explicit for the reader
        raise AssertionError("guard let %s through" % type(e).__name__)
    if not meta.get("notes_skipped"):            # upstream already fixed (EmitError -> malformed): nothing to skip
        pytest.skip("templates raise EmitError here (upstream fix applied)")
    assert meta["notes_skipped"] == [["nk", "KeyError"]] and ops == base_ops
