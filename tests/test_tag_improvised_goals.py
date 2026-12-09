"""t-2026-12-09-wmtm-improvise-shadow: scripts/tag_improvised_goals.py on synthetic rows (no note text)."""
import importlib.util, json, os

_P = os.path.join(os.path.dirname(__file__), "..", "scripts", "tag_improvised_goals.py")
_spec = importlib.util.spec_from_file_location("tag_improvised_goals", _P)
tig = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(tig)


def _row(doc, sent, improvised, text="x"):
    return json.dumps({"doc": doc, "sent": str(sent), "text": text, "reply": {"improvised": [{"id": i} for i in improvised]}})


def test_tags_only_improvised_instances():
    parsed = [_row("ep-note-20990101T000000Z", 2, ["i1"]), _row("user-abc123", 1, [])]
    pc = [json.dumps({"queries": [
        {"goal": "(G1)", "proof": "(by r s2_i1_same__ep_note_20990101T000000Z)"},
        {"goal": "(G2)", "proof": "(by r s1_e1_theme__user_abc123)"},
        {"goal": "(G3)", "proof": None}]})]
    out = tig.tag(parsed, pc)
    assert out == [{"goal": "(G1)", "improvised": ["ep-note-20990101T000000Z.s02#i1"]}]


def test_last_row_per_sentence_wins():
    parsed = [_row("derived-ff00", 1, ["n1"]), _row("derived-ff00", 1, [])]
    pc = [json.dumps({"queries": [{"goal": "(G)", "proof": "(by r s1_n1_x__derived_ff00)"}]})]
    assert tig.tag(parsed, pc) == []


def test_main_writes_ids_only(tmp_path):
    p = tmp_path / "p.jsonl"; q = tmp_path / "q.jsonl"; o = tmp_path / "o.json"
    p.write_text(_row("user-abc123", 3, ["t1"], text="SECRET TEXT") + "\n")
    q.write_text(json.dumps({"queries": [{"goal": "(G)", "proof": "s3_t1_y__user_abc123"}]}) + "\n")
    assert tig.main([str(p), str(q), "--out", str(o)]) == 0
    s = o.read_text(); assert "SECRET" not in s and json.loads(s)["tagged"] == 1
