#!/usr/bin/env python3
"""WP4 inventory extractor, group 'goal' (G-01 goal engine: g01 rev2/rev3, g01b r1-r4, g01c r1-r3).

Usage: extract_goal.py <wmtm worktree> [--json]
  default: CSV (WP4 SPEC columns) to stdout
  --json : the histories list (histories_goal.json) to stdout

Stdlib only. Reads the repo worktree (read only), /srv/hive-evidence/<task>/ (read only) and git metadata.
Emits only ids, counts, hashes, flag names and commit hashes. The goallogs proposals.jsonl files hold free-text
fields; only their 'items' id lists are read. Case ids are journal note ids (ep-note-<timestamp>), not text.

Histories (all per_case):
  g01-open23        hand-read open items (old 15 = seed 20261213 sample, new 8 = held-out seed 20261214 sample);
                    outcome = proposed at the turn where the item was open (recall_engine_r*.json field at_turn).
  g01-markercand27  the 27 marker-candidate notes read as open (g01b recall_read_r3.json, read_verdict=open_item);
                    outcome = item proposed at any turn of the run (field proposed_r3, measure item_recall).
  g01-slots408      the order's recall method (recall_judge.py): 30 seeded turns x marker candidates open at that
                    turn (408 slots); outcome = proposed matching at that turn. Only arm-runs with 0 proposals on every
                    sampled turn are scorable per slot; g01b r3/r4 and g01c are left out (matching not recorded).
Case-set labels (open / not open) are single-reader agent hand reads, recorded; used as recorded, never re-judged.
Outcomes are mechanical (engine proposal logs / per-turn proposal counts); no LLM-judged outcome is used.
"""
import hashlib, json, os, re, subprocess, sys

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
WT = os.path.abspath(ARGS[0]) if ARGS else "/home/openclaw/research-agent/projects/omegaclaw/selfpln-wp4/wt"
MODE_JSON = "--json" in sys.argv

T1, T1B, T1C = ("t-2026-12-13-wmtm-g01-goal-engine-ab", "t-2026-12-13-wmtm-g01b-goal-engine-feed",
                "t-2026-12-14-wmtm-g01c-goal-engine-closure")
R1, R1B, R1C = ("experiments/" + t for t in (T1, T1B, T1C))
E1, E1B, E1C = ("/srv/hive-evidence/" + t for t in (T1, T1B, T1C))
JOURNAL = "m04s_j_all"          # replay journal id (rev2/inputs/m04s_j_all.metta, 135 turns)

_sha = {}
def _abs(path): return path if path.startswith("/") else os.path.join(WT, path)
def sha(path):
    p = _abs(path)
    if p not in _sha:
        with open(p, "rb") as f: _sha[p] = hashlib.sha256(f.read()).hexdigest()
    return _sha[p]

def load(path):
    with open(_abs(path)) as f: return json.load(f)

def git(*a):
    try: return subprocess.run(["git", "-C", WT] + list(a), capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception: return ""

def commit_date(c): return git("log", "-1", "--format=%cI", c) if c else ""
def added_date(path):
    out = git("log", "--all", "--diff-filter=A", "--format=%cI", "--", path).splitlines()
    return out[-1] if out else ""

_rows = {}
def nprop_by_k(path):
    if path not in _rows:
        _rows[path] = {r["k"]: ((r.get("goal") or {}).get("n_prop") or 0) for r in load(path)["rows"]}
    return _rows[path]

# ---------------------------------------------------------------- versions (code commit, flags vs step-0 off arm)
ENG = "goalchainer=True;goal_engine=v2;goal_prompt=False"
SUG = "goalchainer=True;goal_engine=v2;goal_prompt=True"
PPL = ";speaker_map=live;speaker_self=live;goal_max_item_age_days=0"
FEED = ";goal_feed_store=True;goal_feed_n=12"
JRN = ";goal_feed_source=journal"
FIX = ";goal_plan_markers=True;goal_closure_taskid=True"
# label, step, code commit, flags, task, evidence row file per run, arm key in recall/summary files, repo result file
V = [
 ("off",          0, "f7513bb", "", T1,  {"r1": E1 + "/rev2/r1_off.json", "r2": E1 + "/rev2/r2_off.json"}, "off", R1 + "/rev2/jaccard_r1.json"),
 ("off_g01c",     0, "ee819c4", "", T1C, {"r1": E1C + "/r1_off.json", "r2": E1C + "/r2_off.json"}, "off", R1C + "/analysis_g01c.json"),
 ("eng_rev2",     1, "f7513bb", ENG, T1, {"r1": E1 + "/rev2/r1_eng.json", "r2": E1 + "/rev2/r2_eng.json"}, "eng", R1 + "/rev2/jaccard_r1.json"),
 ("sug_rev2",     2, "f7513bb", SUG, T1, {"r1": E1 + "/rev2/r1_sug.json", "r2": E1 + "/rev2/r2_sug.json"}, "sug", R1 + "/rev2/jaccard_r1.json"),
 ("eng_rev3",     3, "f7513bb", ENG + PPL, T1, {"r1": E1 + "/rev3/r1_eng.json", "r2": E1 + "/rev3/r2_eng.json"}, "eng", R1 + "/rev3/recall_r1.json"),
 ("sug_rev3",     4, "f7513bb", SUG + PPL, T1, {"r1": E1 + "/rev3/r1_sug.json", "r2": E1 + "/rev3/r2_sug.json"}, "sug", R1 + "/rev3/recall_r1.json"),
 ("feed_store",   5, "2557c13", ENG + PPL + FEED, T1B, {"r1": E1B + "/r1_feed.json", "r2": E1B + "/r2_feed.json"}, "feed", R1B + "/recall_r1.json"),
 ("fsug_store",   6, "2557c13", SUG + PPL + FEED, T1B, {"r1": E1B + "/r1_fsug.json", "r2": E1B + "/r2_fsug.json"}, "fsug", R1B + "/recall_r1.json"),
 ("feed_journal", 7, "08d0d60", ENG + PPL + FEED + JRN, T1B, {"r3": E1B + "/r3_feed.json", "r4": E1B + "/r4_feed.json"}, "feed", R1B + "/recall_read_r3.json"),
 ("fsug_journal", 8, "08d0d60", SUG + PPL + FEED + JRN, T1B, {"r3": E1B + "/r3_fsug.json", "r4": E1B + "/r4_fsug.json"}, "fsug", R1B + "/recall_read_r3.json"),
 ("fix",          9, "ee819c4", ENG + PPL + FEED + JRN + FIX, T1C, {"r1": E1C + "/r1_fix.json", "r2": E1C + "/r2_fix.json"}, "fix", R1C + "/recall_engine_r1.json"),
 ("fix_ap",      10, "c4adc87", ENG + PPL + FEED + JRN + FIX, T1C, {"r3": E1C + "/r3_fix.json"}, "fix", R1C + "/recall_engine_r3.json"),
]
VD = {v[0]: v for v in V}
RESULT_FILE = {   # per-run repo result file whose first-add commit date is result_date_iso
 ("feed_journal", "r4"): R1B + "/proposals_r4_summary.json", ("fsug_journal", "r4"): R1B + "/proposals_r4_summary.json",
 ("fix", "r2"): R1C + "/recall_engine_r2.json", ("eng_rev2", "r2"): R1 + "/rev2/jaccard_r2.json",
 ("sug_rev2", "r2"): R1 + "/rev2/jaccard_r2.json", ("eng_rev3", "r2"): R1 + "/rev3/recall_r2.json",
 ("sug_rev3", "r2"): R1 + "/rev3/recall_r2.json", ("feed_store", "r2"): R1B + "/recall_r2.json",
 ("fsug_store", "r2"): R1B + "/recall_r2.json", ("off", "r2"): R1 + "/rev2/jaccard_r2.json",
}
SRC_R3REV = R1 + "/rev3/REPORT.md"; SRC_1B = R1B + "/REPORT.md"; SRC_1C = R1C + "/REPORT.md"

# ---------------------------------------------------------------- case sets
def cases_open23():
    e = load(R1C + "/recall_engine_r1.json")
    out = [(grp, r["id"], r["turn"]) for grp in ("old", "new") for r in e["sets"][grp]["rows"]]
    old_read = sorted(r["id"] for r in load(R1B + "/recall_read_sample.json")["rows"] if r["open_item"])
    new_read = sorted(r["id"] for r in load(R1C + "/recall_read_new.json")["rows"] if r["open_item"])
    assert old_read == sorted(i for g, i, _ in out if g == "old") and len(old_read) == 15, "old15 mismatch"
    assert new_read == sorted(i for g, i, _ in out if g == "new") and len(new_read) == 8, "new8 mismatch"
    return [("old15" if g == "old" else "new8", i, k) for g, i, k in out]

def cases_cand27():
    rr = load(R1B + "/recall_read_r3.json")
    assert rr["n_cand"] == 28 and rr["n_read_open"] == 27
    return [("marker_cand_open", r["id"], None) for r in rr["rows"] if r["read_verdict"] == "open_item"]

def _ts(i):
    m = re.search(r"(\d{8}T\d{6})", i) if isinstance(i, str) else None
    return m.group(1) if m else ""
def cases_slots408():
    rc = load(R1 + "/rev3/recall_r1.json")
    cand = rc["marker_cand_ids"]; out = []
    for t in rc["turns"]:
        oc = [i for i in cand if _ts(i) and _ts(i) <= _ts(t["turn_id"])]
        assert len(oc) == t["open_cand"], "slot universe mismatch at k=%s" % t["k"]
        out += [("sampled30", "k%d|%s" % (t["k"], i), t["k"]) for i in oc]
    assert len(out) == rc["totals"]["open_cand"] == 408
    return out

# ---------------------------------------------------------------- outcome readers
def summary_items(path, arm):
    s = load(path)["arms"][arm]
    return {i for p in s["distinct_proposals"] for i in p["items"]}

def goallog_items(path):
    items = set()
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line: items.update(i for i in (json.loads(line).get("items") or []) if isinstance(i, str))
    return items

def score_open23(label, run, cases):
    """-> list of (case, outcome, source), or None when not scorable per case."""
    v = VD[label]
    if label in ("fix", "fix_ap"):
        src = R1C + "/recall_engine_%s.json" % run
        e = load(src); m = {r["id"]: int(bool(r["at_turn"])) for g in ("old", "new") for r in e["sets"][g]["rows"]}
        return [(c, m[c[1]], src) for c in cases]
    if label in ("feed_journal", "fsug_journal"):
        src = R1B + "/proposals_%s_summary.json" % run
        items = summary_items(src, v[6])
        if any(c[1] in items for c in cases): return None
        if run == "r3":   # cross-check against the recorded old-15 read (proposed_r3 all False)
            rs = [r["proposed_r3"] for r in load(R1B + "/recall_read_sample.json")["rows"] if r["open_item"]]
            assert not any(rs)
        return [(c, 0, src) for c in cases]
    src = v[5][run]; npk = nprop_by_k(src)
    if any(npk.get(c[2], 0) for c in cases): return None
    return [(c, 0, src) for c in cases]

def score_cand27(label, run, cases):
    v = VD[label]
    if label in ("fix", "fix_ap"):
        src = E1C + "/goallogs/%s_fix/proposals.jsonl" % run; items = goallog_items(src)
        return [(c, int(c[1] in items), src) for c in cases]
    if label in ("feed_journal", "fsug_journal"):
        if run == "r3":
            src = R1B + "/recall_read_r3.json"; m = {r["id"]: int(bool(r["proposed_r3"])) for r in load(src)["rows"]}
            return [(c, m[c[1]], src) for c in cases]
        src = R1B + "/proposals_%s_summary.json" % run; items = summary_items(src, v[6])
        return [(c, int(c[1] in items), src) for c in cases]
    src = v[5][run]
    if sum(nprop_by_k(src).values()): return None
    return [(c, 0, src) for c in cases]

RECALL_FILE = {("eng_rev2", "r1"): R1 + "/rev3/recall_rev2_r1.json", ("sug_rev2", "r1"): R1 + "/rev3/recall_rev2_r1.json",
               ("eng_rev3", "r1"): R1 + "/rev3/recall_r1.json", ("sug_rev3", "r1"): R1 + "/rev3/recall_r1.json",
               ("eng_rev3", "r2"): R1 + "/rev3/recall_r2.json", ("sug_rev3", "r2"): R1 + "/rev3/recall_r2.json",
               ("feed_store", "r1"): R1B + "/recall_r1.json", ("fsug_store", "r1"): R1B + "/recall_r1.json",
               ("feed_store", "r2"): R1B + "/recall_r2.json", ("fsug_store", "r2"): R1B + "/recall_r2.json"}
def score_slots(label, run, cases):
    v = VD[label]
    rf = RECALL_FILE.get((label, run))
    if rf:
        prop = {t["k"]: (t["proposed"].get(v[6]) or 0) for t in load(rf)["turns"]}
        if any(prop.values()): return None
        return [(c, 0, rf) for c in cases]
    if label in ("feed_journal", "fsug_journal", "fix", "fix_ap"): return None   # proposals on sampled turns; no per-turn item match recorded
    src = v[5][run]; npk = nprop_by_k(src)
    if any(npk.get(c[2], 0) for c in cases): return None
    return [(c, 0, src) for c in cases]

# ---------------------------------------------------------------- declarations (said BEFORE the result; codes only)
def declared(hist, label, cases):
    if label in ("eng_rev3", "sug_rev3"):
        return {"code": "improves", "scope_groups": ["all"], "named_cases": [],
                "source": SRC_R3REV + "#Review 2 fixes item 1 (review 2 of " + T1 + ", before rev3 runs)"}
    if label in ("feed_store", "fsug_store"):
        return {"code": "improves", "scope_groups": ["all"], "named_cases": [],
                "source": SRC_1B + "#Summary (order " + T1B + ", as restated there)"}
    if label == "fix" and hist == "g01-open23":
        return {"code": "touches_named", "scope_groups": ["old15"],
                "named_cases": sorted(c[1] for c in cases if c[0] == "old15"),
                "source": SRC_1C + "#Summary (order " + T1C + ", coverage fix for the g01b-missed 15); ids: " + R1B + "/recall_read_sample.json"}
    if label == "fix" and hist == "g01-markercand27":
        return {"code": "touches_some", "scope_groups": ["marker_cand_open"], "named_cases": [],
                "source": SRC_1C + "#Summary (order " + T1C + ", task-id-aware closure)"}
    if label == "fix_ap":
        return {"code": "none", "scope_groups": [], "named_cases": [],
                "source": "c4adc87 (rule stated as repeat removal only; nothing said about these cases)"}
    return {"code": "none", "scope_groups": [], "named_cases": [], "source": ""}

ALL = ["eng_rev2", "sug_rev2", "eng_rev3", "sug_rev3", "feed_store", "fsug_store", "feed_journal", "fsug_journal", "fix", "fix_ap"]
HIST = [
 ("g01-open23", cases_open23, score_open23, "recall_engine_r*.json sets.{old,new}.rows[].at_turn (recall_at_turn; g01c stop-rule recall)", ["off_g01c"] + ALL,
  "case labels = agent hand reads (recall_read_sample.json old15, recall_read_new.json new8); new8 read before fix-arm output; "
  "secondary field ever: fix r1/r2/r3 1/23 (one old15 item), all other versions 0; versions before g01c scored by zero proposals at the item turn "
  "(rows goal.n_prop) or by proposal item ids (proposals_r*_summary.json)"),
 ("g01-markercand27", cases_cand27, score_cand27, "recall_read_r3.json rows[].proposed_r3 (item_recall over read-open marker candidates)", ["off"] + ALL,
  "case labels = agent hand reads (27 open of 28 marker candidates; 1 not_open excluded); r4 from proposals_r4_summary.json items; "
  "g01c from goallogs proposals.jsonl item ids (derived by extractor, consistent with recall_engine_r*.json ever); "
  "report calls this an upper-bound view (g01b rev2)"),
 ("g01-slots408", cases_slots408, score_slots, "recall_r*.json recall (turns[].proposed per arm vs open_cand slots; order's method, recall_judge.py)", ["off"] + ALL,
  "case set: seeded 30 turns (rev2/judge_sample.json, seed 20261213) x marker_cand items with id-time <= turn; all scored outcomes 0 "
  "(no proposals on any sampled turn); journal-feed and g01c versions excluded: proposals present, per-slot match not recorded"),
]

COMMON = ("; replicate runs rN are separate versions sharing a step (not bound to agree: worker timing, runtime-appended "
          "journal notes); 2557c13 holds the code that was in the g01b worktree at r1/r2 run time but was committed after the runs; "
          "precision verdicts (proposals_judged_r1/r2.json, judge_verdicts_r1.json) are agent/LLM-read labels on per-version "
          "proposal sets, not the same cases, so not used; top-10 Jaccard vs off is not a right/wrong outcome, not used")
HIST = [(a, b, c, d, e, f + COMMON) for a, b, c, d, e, f in HIST]

COLS = "history,feature,step,version,commit,flags,case_group,case_id,conversation,outcome,k,n,granularity,source,source_sha256"

def build():
    rows, hists = [], []
    for hid, cf, sf, measure, labels, note in HIST:
        cases = cf(); vers = []; excluded = []
        for lab in labels:
            v = VD[lab]
            for run in v[5]:
                sc = sf(lab, run, cases)
                vname = "%s.%s" % (lab, run)
                if sc is None: excluded.append(vname); continue
                for (grp, cid, _k), o, src in sc:
                    rows.append([hid, "G-01", v[1], vname, v[2], v[3], grp, cid, JOURNAL, o, o, 1, "per_case", src, sha(src)])
                rf = RESULT_FILE.get((lab, run), v[7])
                vers.append({"step": v[1], "version": vname, "commit": v[2], "commit_date_iso": commit_date(v[2]),
                             "result_date_iso": added_date(rf), "result_file": rf, "flags": v[3], "task": v[4],
                             "run": run, "replicate_of": (lab if len(v[5]) > 1 else ""),
                             "k": sum(o for _, o, _ in sc), "n": len(sc),
                             "declared": declared(hid, lab, cases), "granularity": "per_case",
                             "sources": sorted({s for _, _, s in sc})})
        groups = sorted({c[0] for c in cases})
        h = {"history": hid, "feature": "G-01", "task_ids": [T1, T1B, T1C], "outcome_measure": measure,
             "case_set": {"code": hid.split("-", 1)[1], "groups": {g: sum(1 for c in cases if c[0] == g) for g in groups},
                          "n_cases": len(cases), "n_conversations": 1, "conversation": JOURNAL},
             "versions": vers, "excluded_versions": excluded, "contract": None, "rerun": None, "notes_code": note}
        if hid == "g01-open23":
            h["contract"] = {"group": "all", "pass_line_k": 8, "of_n": 23,
                             "source": SRC_1C + "#Summary/#Stop rule (order stop rule recall < 1/3 -> drop G-01; 8 = least k with k/23 >= 1/3; set of 23 fixed during the task)"}
        hists.append(h)
    return rows, hists

if __name__ == "__main__":
    rows, hists = build()
    if MODE_JSON:
        json.dump(hists, sys.stdout, indent=1); sys.stdout.write("\n")
    else:
        import csv
        w = csv.writer(sys.stdout, lineterminator="\n"); w.writerow(COLS.split(","))
        for r in rows: w.writerow(r)
