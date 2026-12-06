#!/usr/bin/env python3
"""t-2026-12-04-wmtm-manhin-ea005032: counts-only scoring of the three-arm A/B (off settings = today's live flags).
Same verdict sources and the same admission path as t-2026-11-24-wmtm-s1-shadow-bundle score_s1.py (copied below,
unchanged in meaning): seeded b01..b105, clerk-ab verdicts_unmatched + verdicts_new_varruns, extra-rules verdicts_xr,
note-impl verdicts_nimpl, S1 verdicts_s1.tsv, plus this task's EV/verdicts_ab.tsv (note, rule, goalkey, verdict).
Per run: goals, proved, admitted (pc_admit.load_candidates, cap lifted to 1000 as in S1) C/W/U/?, narrow C/W/U/?,
wide C/W/U/?; unjudged proved goals are listed (ids/keys only) for judging.
Usage: score_ab.py EV REPO RUNSPEC...   RUNSPEC = label=dir (dir holds spec.json, shadow.jsonl, admit.json)"""
import sys, os, json, csv, re, tempfile, shutil, atexit, collections
EV, REPO = sys.argv[1], sys.argv[2]
RUNS = [a.split("=", 1) for a in sys.argv[3:]]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "reports/t-2026-11-14-wmtm-trivial-filter-coref/tools"))
from wmtm import pc_admit as P
import rescore as RS
TMP = tempfile.mkdtemp(prefix="ab_"); os.chmod(TMP, 0o700); atexit.register(lambda: shutil.rmtree(TMP, ignore_errors=True))
MSW = "/srv/hive-evidence/t-2026-11-15-wmtm-master-shadow-wiring"; C = "/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab"
XR = "/srv/hive-evidence/t-2026-11-17-wmtm-extra-rules"; NI = "/srv/hive-evidence/t-2026-11-17-wmtm-note-implication-goals-v2"
S1 = "/srv/hive-evidence/t-2026-11-24-wmtm-s1-shadow-bundle"
J = lambda p: json.load(open(p)); JL = lambda p: [json.loads(l) for l in open(p) if l.strip()][-1]
strip = lambda g: re.sub(r"__(i_)?ep_note_\d+T\d+Z", "", g)
desk = lambda g: re.sub(r"_\d+\b", "", g)
def note(g):
    m = re.search(r"\d{8}T(\d{6}Z)", g); return m.group(1) if m else None
def key(g, rule): return (note(g), rule, desk(strip(RS.norm(g))))
V = {}; RESTATE = set()
ref = JL(MSW + "/run_apply/shadow.jsonl"); gid = {RS.norm(q["goal"]): "b%02d" % (i + 1) for i, q in enumerate(ref["queries"])}
vd = {r["goal"]: r["verdict"][0].upper() for f in ("verdicts_restate.tsv", "verdicts23.tsv") for r in RS.tsv(f"{MSW}/inputs/verdicts/{f}")}
rest_ids = {r["goal"] for r in RS.tsv(f"{MSW}/inputs/verdicts/verdicts_restate.tsv")}
gr0 = J(f"{S1}/runs/A0/off/spec.json")["goal_rule"]
for g in gr0:
    b = gid[RS.norm(g)]; k = key(g, gr0[g]); V[k] = vd[b]
    if b in rest_ids: RESTATE.add(k)
for f in (C + "/armload/verdicts_unmatched.tsv", C + "/a1varload/verdicts_new_varruns.tsv"):
    for r in csv.DictReader(open(f), delimiter="\t"):
        V.setdefault((r["note"], r["rule"], desk(r["goal"])), r["verdict"][0].upper())
old_on = JL(XR + "/on/shadow.jsonl"); old_gr = J(XR + "/on/spec.json")["goal_rule"]
old_x = [q["goal"] for q in old_on["queries"] if old_gr[q["goal"]].startswith("xr_")]
for r, g in zip(csv.DictReader(open(XR + "/on/verdicts_xr.tsv"), delimiter="\t"), old_x):
    V[key(g, old_gr[g])] = r["verdict"][0].upper()
for r in csv.DictReader(open(NI + "/both/verdicts_nimpl.tsv"), delimiter="\t"):
    V[("NI", desk(strip(RS.norm(r["goal"]))))] = r["verdict"][0].upper()
for own in (os.path.join(S1, "verdicts_s1.tsv"), os.path.join(EV, "verdicts_ab.tsv")):
    if os.path.exists(own):
        for r in csv.DictReader(open(own), delimiter="\t"):
            k = (None if r["note"] in ("", "None") else r["note"], r["rule"], r["goalkey"]); V[k] = r["verdict"][0].upper()  # note-less goals: key() gives None
            if r.get("restatement") == "1": RESTATE.add(k)
def verdict(g, rule):
    k = key(g, rule)
    if k in V: return V[k]
    nk = ("NI", desk(strip(RS.norm(g))))
    if rule.startswith("nimpl") or nk in V: return V.get(nk, "?")
    return "?"
NARROW_EXCL = {"same_coref", "coref_bearer", "so_sym", "coref_sym", "between_sym"}
ids = [l.strip() for l in open(os.path.join(EV, "note_ids.txt")) if l.strip()]
def cwu(lst):
    c = collections.Counter(lst); return "%d/%d/%d/%d" % (c["C"], c["W"], c["U"], c["?"])
out = {"runs": {}, "unjudged": {}}
for label, D in RUNS:
    sp = J(D + "/spec.json"); gr = sp["goal_rule"]; sh = JL(D + "/shadow.jsonl")
    assert sh.get("status") == "ok" and sh.get("canary", {}).get("ok") and not sh.get("neg", {}).get("ok"), (label, "structural: run not ok / canary")
    q = {x["goal"]: x for x in sh["queries"]}; ok = {g: bool(x.get("ok")) for g, x in q.items()}
    adm = J(D + "/admit.json"); sd = os.path.join(TMP, label.replace("/", "_")); os.makedirs(sd, mode=0o700)
    json.dump(adm, open(os.path.join(sd, P.ADMIT_FILE), "w"))
    cands, info = P.load_candidates({"shadow_dir": sd, "reasoner_max_admit": 1000, "gate_max_per_fact": 0}, None,
                                    now=float(adm.get("spec_ts") or adm["ts"]) + 1, live_ids=ids)
    ag = [x.provenance["goal"] for x in (cands or [])]
    proved = [g for g in sp["goals"] if ok.get(g)]
    nonrest = [g for g in proved if key(g, gr[g]) not in RESTATE and gr[g] not in NARROW_EXCL]
    unj = sorted({"%s\t%s\t%s" % key(g, gr.get(g, "?")) for g in ag if verdict(g, gr.get(g, "?")) == "?"})
    out["unjudged"][label] = unj
    out["runs"][label] = {"goals": len(sp["goals"]), "proved": len(proved), "timeouts": sh.get("timeouts"),
                          "skipped_budget": sh.get("skipped_budget"), "notes_complete": (sp.get("master_notes") or {}).get("complete"),
                          "admitted": len(ag), "admitted_CWU?": cwu(verdict(g, gr.get(g, "?")) for g in ag),
                          "narrow_nonrestatement_CWU?": cwu(verdict(g, gr[g]) for g in nonrest),
                          "wide_all_CWU?": cwu(verdict(g, gr[g]) for g in proved),
                          "trivial_refused": len(info.get("trivial_refused") or []), "unjudged_admitted": len(unj)}
print(json.dumps(out, indent=1, sort_keys=True))
