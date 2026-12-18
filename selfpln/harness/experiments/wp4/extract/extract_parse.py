#!/usr/bin/env python3
"""WP4 inventory, group 'parse': P-01 / P-01a (class links), R-02 (chaining), P-05 (question goals),
R-10 (admission confidence floor), R-08 (same-turn conclusions).

Read-only. stdlib only. Usage:
    extract_parse.py <wmtm-worktree>                    -> CSV on stdout
    extract_parse.py <wmtm-worktree> --json OUT.json     -> also writes the histories JSON
Ids, counts, hashes, flag names and commit hashes only; no note/turn/conclusion content is emitted.
Reader case ids are (note-timestamp-id ':' reader-rule-code) taken from the Clerk A/B reader table.
"""
import csv, hashlib, io, json, os, re, subprocess, sys

WT = os.path.abspath(sys.argv[1])
JSON_OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
EV = "/srv/hive-evidence"
READER_TSV = EV + "/t-2026-11-18-wmtm-clerk-ab/review3/refs/reader_expect.tsv"
RUNS = ["A0", "A1", "r1", "r2", "r3"]
COLS = ["history", "feature", "step", "version", "commit", "flags", "case_group", "case_id", "conversation",
        "outcome", "k", "n", "granularity", "source", "source_sha256"]

T_P01 = "t-2026-11-24-wmtm-p01-class-links"
T_P01A = "t-2026-11-26-wmtm-p01a-individual-class-links"
T_RP01A = "t-2026-11-30-wmtm-rebase-p01a"
T_R02 = "t-2026-11-24-wmtm-r02-chaining"
T_RR02 = "t-2026-11-26-wmtm-rebase-r02"
T_P05 = "t-2026-11-24-wmtm-p05-questions-goals"
T_RP05 = "t-2026-11-27-wmtm-rebase-p05"
T_R08 = "t-2026-12-14-wmtm-r08-same-turn-conclusions"


def git(*a):
    return subprocess.run(["git", "-C", WT] + list(a), capture_output=True, check=True).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


_cache = {}


def load(src):
    """src: repo-relative path, absolute /srv path, or git:<branch>:<path>. Returns bytes."""
    if src not in _cache:
        if src.startswith("git:"):
            _, br, p = src.split(":", 2)
            _cache[src] = git("show", f"{br}:{p}")
        elif src.startswith("/"):
            _cache[src] = open(src, "rb").read()
        else:
            _cache[src] = open(os.path.join(WT, src), "rb").read()
    return _cache[src]


def repo_or_branch(path, branch):
    """Prefer the main worktree file; fall back to the task branch."""
    return path if os.path.exists(os.path.join(WT, path)) else f"git:{branch}:{path}"


def jload(src):
    return json.loads(load(src))


def cdate(commit):
    if not commit:
        return ""
    try:
        return git("log", "-1", "--format=%cI", commit).decode().strip()
    except subprocess.CalledProcessError:
        return ""


def added_date(src):
    """Committer date of the commit that first added the file (git log --all --diff-filter=A)."""
    if src.startswith("/"):
        return ""
    p = src.split(":", 2)[2] if src.startswith("git:") else src
    out = git("log", "--all", "--diff-filter=A", "--format=%cI", "--", p).decode().split()
    return min(out) if out else ""


def mtime_iso(path):
    import datetime as dt
    return dt.datetime.fromtimestamp(os.stat(path).st_mtime).astimezone().isoformat(timespec="seconds")


ROWS = []


def row(history, feature, step, version, commit, flags, group, case_id, conv, outcome, k, n, gran, src):
    ROWS.append(dict(history=history, feature=feature, step=step, version=version, commit=commit, flags=flags,
                     case_group=group, case_id=case_id, conversation=conv,
                     outcome="" if outcome is None else int(outcome), k=k, n=n, granularity=gran,
                     source=src, source_sha256=sha(load(src))))


# ---------------------------------------------------------------- reader universe (75 rows, ids only)
RT = list(csv.DictReader(io.StringIO(load(READER_TSV).decode()), delimiter="\t"))
assert len(RT) == 75
READER_CASES = sorted({(r["note"], r["rule"]) for r in RT})
assert len(READER_CASES) == 75
READER_SHA = sha(load(READER_TSV))


def reader_rows(history, feature, step, version, commit, flags, src, field_fn):
    d = jload(src)
    for run in RUNS:
        hit = {tuple(x) for x in field_fn(d["runs"][run])}
        assert hit <= set(READER_CASES), (history, run)
        for note, rule in READER_CASES:
            o = 1 if (note, rule) in hit else 0
            row(history, feature, step, version, commit, flags, run, f"{note}:{rule}", note, o, o, 1, "per_case", src)


def cwu(s):
    c, w, u, q = (int(x) for x in s.split("/"))
    return c, w, u, q


HIST = []


def V(step, version, commit, flags, gran, result_src, declared=None, extra=None):
    v = dict(step=step, version=version, commit=commit, commit_date_iso=cdate(commit),
             result_date_iso=added_date(result_src) if result_src else "", flags=flags,
             declared=declared or dict(code="none", scope_groups=[], named_cases=[], source=""),
             granularity=gran)
    if result_src:
        v["result_source"] = result_src
    if result_src and result_src.startswith("/") and os.path.exists(result_src):
        v["result_file_mtime_iso"] = mtime_iso(result_src)
    if extra:
        v.update(extra)
    return v


def NOCHANGE_REBASE(src):
    return dict(code="no_change", scope_groups=["all"], named_cases=[], source=src)


# ================================================================ R-02 chaining
R02_DIR = f"reports/{T_R02}"
r02_reader = repo_or_branch(f"{R02_DIR}/reader.json", f"hive/{T_R02}")
r02_score = repo_or_branch(f"{R02_DIR}/score.json", f"hive/{T_R02}")
R02_ARMS = [  # step, arm, flags vs s1 (from evidence tools/build_spec_r02.py)
    (0, "s1", ""),
    (1, "s1cl", "class_links=1"),
    (2, "k2", "shadow_chain_k=2"),
    (3, "k3", "shadow_chain_k=3"),
    (4, "k2cl", "shadow_chain_k=2;class_links=1"),
    (5, "k3cl", "shadow_chain_k=3;class_links=1"),
    (6, "k2g", "shadow_chain_k=2;shadow_chain_no_coref=1"),
    (7, "k3g", "shadow_chain_k=3;shadow_chain_no_coref=1"),
]
R02_COMMIT = "9dd612f"
for step, arm, fl in R02_ARMS:
    reader_rows("r02-reader", "R-02", step, arm, R02_COMMIT, fl, r02_reader, lambda x, a=arm: x[a]["rows"])
    sc = jload(r02_score)
    for run in RUNS:
        c, w, u, q = cwu(sc["runs"][run][arm]["new_CWU?"])
        o = 1 if w == 0 else 0
        row("r02-countrule", "R-02", step, arm, R02_COMMIT, fl, "runs", run, run, o, o, 1, "per_case", r02_score)

# rebase-r02: specs only (no shadow run, no outcomes). Hash comparisons only.
rr_notes = []
rr_s1_eq = rr_s1cl_eq = rr_s1cl_eq_s1 = 0
for run in RUNS:
    r02_s1 = sha(load(f"{EV}/{T_R02}/runs/{run}/s1/spec.json"))
    r02_s1cl = sha(load(f"{EV}/{T_R02}/runs/{run}/s1cl/spec.json"))
    rb_s1 = sha(load(f"{EV}/{T_RR02}/runs/{run}/s1/spec.json"))
    rb_s1cl = sha(load(f"{EV}/{T_RR02}/runs/{run}/s1cl/spec.json"))
    rr_s1_eq += rb_s1 == r02_s1
    rr_s1cl_eq += rb_s1cl == r02_s1cl
    rr_s1cl_eq_s1 += rb_s1cl == r02_s1
    rr_notes.append(f"{run}:rebase_s1_spec_eq_r02_s1={rb_s1 == r02_s1};rebase_s1cl_spec_eq_r02_s1cl={rb_s1cl == r02_s1cl};rebase_s1cl_spec_eq_r02_s1={rb_s1cl == r02_s1}")
RR02_REPORT = repo_or_branch(f"reports/{T_RR02}/REPORT.md", f"hive/{T_RR02}")
rebase_r02_versions = [
    V(8, "rebase-s1", "6583b88", "", "none", RR02_REPORT, NOCHANGE_REBASE(f"order {T_RR02} (as restated in {RR02_REPORT})"),
      dict(unscored=True, spec_sha_equal_to_step0_runs=rr_s1_eq)),
    V(9, "rebase-s1cl", "6583b88", "class_links=1", "none", RR02_REPORT,
      NOCHANGE_REBASE(f"order {T_RR02} (as restated in {RR02_REPORT})"),
      dict(unscored=True, spec_sha_equal_to_r02_s1cl_runs=rr_s1cl_eq, spec_sha_equal_to_r02_s1_runs=rr_s1cl_eq_s1)),
]

r02_case_set = dict(code="reader75x5runs", n_cases=75 * 5, n_conversations=len({c[0] for c in READER_CASES}),
                    universe_source=READER_TSV, universe_sha256=READER_SHA,
                    n_gap_rows_per_run=sum(r.startswith("GAP") for _, r in READER_CASES),
                    case_id_code="note_timestamp_id:reader_rule_code (ids from reader table, not text)")
HIST.append(dict(
    history="r02-reader", feature="R-02", task_ids=[T_R02, T_RR02],
    outcome_measure="reader.json runs[run][arm].rows (strict reader pass of 75 among proved goals; report column 'reader strict /75', the order's gain measure)",
    case_set=r02_case_set,
    versions=[V(s, a, R02_COMMIT, f, "per_case", r02_reader) for s, a, f in R02_ARMS] + rebase_r02_versions,
    contract=None,
    rerun=dict(possible=True, why="steps 8-9 unscored: rebased spec.json exist, shadow (PeTTaChainer) not run on them",
               frozen_inputs_path=f"{EV}/{T_RR02}/runs/<run>/<arm>/spec.json", needs_parse_or_llm=False),
    notes_code=["s1_spec_eq_p05_s1_spec(p05 basecheck)", "s1cl_needs_S1_loader_hook_6dddd8e_absent_on_main",
                "superseded_v1_cross_note_check_unscored", "GAP_rows_cannot_pass_by_construction",
                "base fd48815 + S1 branch 7fa69af"] + rr_notes))
HIST.append(dict(
    history="r02-countrule", feature="R-02", task_ids=[T_R02, T_RR02],
    outcome_measure="score.json runs[run][arm]['new_CWU?'] W field == 0 (count rule: no new wrong conclusion vs s1; the report's headline acceptance measure)",
    case_set=dict(code="frozen_runs_A0_A1_r1_r2_r3", n_cases=5, n_conversations=5),
    versions=[V(s, a, R02_COMMIT, f, "per_case", r02_score) for s, a, f in R02_ARMS] + rebase_r02_versions,
    contract=dict(group="runs", pass_line_k=5, of_n=5,
                  source=f"order {T_R02} count rule (no new W), as restated in {R02_DIR}/REPORT.md; order file not found locally"),
    rerun=dict(possible=True, why="steps 8-9 unscored (spec only)", frozen_inputs_path=f"{EV}/{T_RR02}/runs", needs_parse_or_llm=False),
    notes_code=["per-conclusion verdict file in evidence holds goal atoms: not read",
                "failing_WU.tsv lists failing conclusion ids by arm (ids only)"]))

# ================================================================ P-05 questions / R-10 floor
P05_DIR = f"reports/{T_P05}"
p05_reader = repo_or_branch(f"{P05_DIR}/reader.json", f"hive/{T_P05}")
p05_score = repo_or_branch(f"{P05_DIR}/score.json", f"hive/{T_P05}")
P05_COMMIT = "1c42c1b"
P05_ARMS = [(0, "s1", ""), (1, "q", "shadow_question_goals=1")]
for step, arm, fl in P05_ARMS:
    reader_rows("p05-reader", "P-05", step, arm, P05_COMMIT, fl, p05_reader, lambda x, a=arm: x[a]["rows"])
    sc = jload(p05_score)
    for run in RUNS:
        c, w, u, q = cwu(sc["runs"][run][arm]["new_CWU?"])
        o = 1 if w == 0 else 0
        row("p05-countrule", "P-05", step, arm, P05_COMMIT, fl, "runs", run, run, o, o, 1, "per_case", p05_score)
R10_ARMS = [(0, "s1", ""), (1, "f075", "reasoner_conf_floor=0.75"), (2, "f089", "reasoner_conf_floor=0.89"),
            (3, "f095", "reasoner_conf_floor=0.95"),
            (4, "qf075", "shadow_question_goals=1;reasoner_conf_floor=0.75"),
            (5, "qf089", "shadow_question_goals=1;reasoner_conf_floor=0.89"),
            (6, "qf095", "shadow_question_goals=1;reasoner_conf_floor=0.95")]
for step, arm, fl in R10_ARMS:
    reader_rows("r10-reader-admitted", "R-10", step, arm, P05_COMMIT, fl, p05_reader, lambda x, a=arm: x[a]["rows_admitted"])

rp_notes = []
rp_q_eq = rp_s1_eq = 0
for run in RUNS:
    for arm in ("s1", "q"):
        a = sha(load(f"{EV}/{T_P05}/runs/{run}/{arm}/spec.json"))
        b = sha(load(f"{EV}/{T_RP05}/R_runs/{run}/{arm}/spec.json"))
        if arm == "q":
            rp_q_eq += a == b
        else:
            rp_s1_eq += a == b
        rp_notes.append(f"{run}/{arm}:rebased_spec_eq_p05_{arm}={a == b}")
RP05_REPORT = repo_or_branch(f"reports/{T_RP05}/REPORT.md", f"hive/{T_RP05}")
p05_rebase = [V(2, "rebase-q", "1ab2661", "shadow_question_goals=1", "none", RP05_REPORT,
                NOCHANGE_REBASE(f"order {T_RP05} (as restated in {RP05_REPORT})"),
                dict(unscored=True, spec_sha_equal_to_p05_q_runs=rp_q_eq, rebased_s1_spec_equal_runs=rp_s1_eq))]
HIST.append(dict(
    history="p05-reader", feature="P-05", task_ids=[T_P05, T_RP05],
    outcome_measure="reader.json runs[run][arm].rows (reader pass of 75 among proved goals; report column 'reader proved /75')",
    case_set=r02_case_set,
    versions=[V(s, a, P05_COMMIT, f, "per_case", p05_reader) for s, a, f in P05_ARMS] + p05_rebase,
    contract=None,
    rerun=dict(possible=True, why="rebase-q unscored: spec.json only", frozen_inputs_path=f"{EV}/{T_RP05}/R_runs", needs_parse_or_llm=False),
    notes_code=["0_parsed_questions_in_frozen_runs", "q_goals_eq_s1_goals", "s1_spec_eq_r02_s1(basecheck)"] + rp_notes))
HIST.append(dict(
    history="p05-countrule", feature="P-05", task_ids=[T_P05, T_RP05],
    outcome_measure="score.json runs[run][arm]['new_CWU?'] W field == 0 (count rule)",
    case_set=dict(code="frozen_runs_A0_A1_r1_r2_r3", n_cases=5, n_conversations=5),
    versions=[V(s, a, P05_COMMIT, f, "per_case", p05_score) for s, a, f in P05_ARMS] + p05_rebase,
    contract=dict(group="runs", pass_line_k=5, of_n=5,
                  source=f"order {T_P05} count rule, as restated in {P05_DIR}/REPORT.md; order file not found locally"),
    rerun=dict(possible=True, why="rebase-q unscored", frozen_inputs_path=f"{EV}/{T_RP05}/R_runs", needs_parse_or_llm=False),
    notes_code=["count_rule_trivial:0_new_goals"]))
HIST.append(dict(
    history="r10-reader-admitted", feature="R-10", task_ids=[T_P05, T_RP05],
    outcome_measure="reader.json runs[run][arm].rows_admitted (reader rows among ADMITTED goals; report column 'reader admitted /75'). "
                    "The report's own trade-off measure is score.json base_admitted_dropped_CWU? / admitted_CWU? (counts only; per-conclusion verdicts not committed)",
    case_set=r02_case_set,
    versions=[V(s, a, P05_COMMIT, f, "per_case", p05_reader) for s, a, f in R10_ARMS] +
             [V(7, "rebase-floor", "1ab2661", "", "none", RP05_REPORT, NOCHANGE_REBASE(f"order {T_RP05} (as restated in {RP05_REPORT})"),
                dict(unscored=True, note_code="floor hunk patch-identical; floor=0 path unchanged"))],
    contract=None,
    rerun=dict(possible=True, why="floor is admission-side: admit.json per run in evidence; rerun = pc_admit.load_candidates (wmtm code), no parse",
               frozen_inputs_path=f"{EV}/{T_P05}/runs/<run>/s1/admit.json", needs_parse_or_llm=False),
    notes_code=["qf arms read the q run dir; q adds 0 goals so qfNNN == fNNN expected",
                "floor values chosen from observed confidence tiers (same report as results)"]))

# ================================================================ P-01 / P-01a class links (totals only)
P01_REPORT = repo_or_branch(f"reports/{T_P01}/REPORT.md", f"hive/{T_P01}")
P01A_REPORT = f"{EV}/{T_P01A}/REPORT.md"
RP01A_REPORT = repo_or_branch(f"reports/{T_RP01A}/REPORT.md", f"hive/{T_RP01A}")


def md_reader_col(src, header_must):
    """Return {run: reader int} from the first markdown table whose header contains header_must."""
    lines = load(src).decode().splitlines()
    out = {}
    for i, l in enumerate(lines):
        if l.startswith("|") and header_must in l:
            cells = [c.strip() for c in l.strip("|").split("|")]
            ci = next(j for j, c in enumerate(cells) if c.startswith("reader"))
            for l2 in lines[i + 2:]:
                if not l2.startswith("|"):
                    break
                c2 = [c.strip() for c in l2.strip("|").split("|")]
                run = c2[0].split()[0] if c2[0] else ""
                if run in RUNS:
                    out[run] = int(re.match(r"\d+", c2[ci]).group(0))
            break
    assert set(out) == set(RUNS), (src, out)
    return out


p01_reader = md_reader_col(P01_REPORT, "reader /75 |")
p01a_reader = md_reader_col(P01A_REPORT, "reader /75 (off = on)")


def eq_flags(src):
    rs = [json.loads(l) for l in load(src).decode().splitlines() if l.strip().startswith("{")]
    return sum(1 for r in rs if r.get("on_goals_eq_off") is True and r.get("new_goals_on") == 0), len(rs)


p01_eq = eq_flags(repo_or_branch(f"reports/{T_P01}/recompute.out", f"hive/{T_P01}"))
p01a_eq = eq_flags(f"{EV}/{T_P01A}/recompute.rev2.out")
P01_VERS = [(0, "off", "b14f9ef", "", p01_reader, P01_REPORT, p01_eq),
            (1, "cl", "b14f9ef", "class_links=1", p01_reader, P01_REPORT, p01_eq),
            (2, "cl+id", "a22e483", "class_links=1;class_links_identity=1", p01a_reader, P01A_REPORT, p01a_eq)]
for step, ver, com, fl, rd, src, _ in P01_VERS:
    for run in RUNS:
        row("p01-classlinks", "P-01", step, ver, com, fl, run, "reader75", run, None, rd[run], 75, "totals_only", src)
HIST.append(dict(
    history="p01-classlinks", feature="P-01", task_ids=[T_P01, T_P01A, T_RP01A],
    outcome_measure="report table column 'reader /75' per run (Clerk A/B goals_arm path; flag on = off because goal sets are equal). "
                    "Reports' acceptance = count rule + gain; 0 new goals in every arm",
    case_set=dict(code="reader75x5runs_totals", n_cases=75 * 5, n_conversations=len({c[0] for c in READER_CASES})),
    versions=[V(s, v, c, f, "totals_only", src, extra=dict(goals_on_eq_off_runs=eq[0]))
              for s, v, c, f, rd, src, eq in P01_VERS] +
             [V(3, "cl+id-rebased", "881d93e", "class_links=1;class_links_identity=1", "none", RP01A_REPORT,
                NOCHANGE_REBASE(f"order {T_RP01A} (as restated in {RP01A_REPORT})"),
                dict(unscored=True, note_code="canary goals byte-equal cl, 0 new goals (basecheck)"))],
    contract=None,
    rerun=dict(possible=True,
               why="per-case reader rows can be recomputed from the frozen goal files (off/on) with the Clerk A/B reader method "
                   "(needs doc-order from frozen parsed files, read only); rows for r1-r3 off already in clerk-ab a1varload/reader.json",
               frozen_inputs_path=f"{EV}/{T_P01}/goals/goals-<run>.<off|on>.jsonl", needs_parse_or_llm=False),
    notes_code=["step0/step1 totals are archived Clerk A/B scores carried over (goal sets equal)",
                "p01a rev1 8de2dd9 == rev2 a22e483 on recompute (byte-identical): one version",
                "p01a gated k2 arm: 0 goals off and on (not an outcome measure)",
                "per-case class_links off/on under shadow proving exists as r02-reader steps 0/1 (s1/s1cl)",
                "P-01 code also exists as 45fa6a8 (rebased under S1/R-02/P-05 branches)",
                f"p01_on_eq_off_runs={p01_eq[0]}/{p01_eq[1]}", f"p01a_on_eq_off_runs={p01a_eq[0]}/{p01a_eq[1]}"]))

# ================================================================ R-08 same-turn conclusions
R08_EV = f"{EV}/{T_R08}"
ON = "same_turn_reasoning=1;same_turn_wait_s=3.0"
R08_ARMS = [  # step, version, commit, flags, evidence file stem
    (0, "off", "83a1654", "", "rw1_off_a"),
    (0, "off", "83a1654", "", "rw1_off_b"),
    (1, "rw1on", "83a1654", ON, "rw1_on_a"),
    (1, "rw1on", "83a1654", ON, "rw1_on_b"),
    (2, "rw2on", "b9e2206", ON, "rw2_on_b"),
    (2, "rw2on.rep", "b9e2206", ON, "rw2_on_a"),
]
idsets = {f: frozenset(jload(f"{R08_EV}/{f}.json")["r08_derived"]) for *_, f in R08_ARMS}
labels = {}
for f in ["rw1_off_a", "rw1_off_b", "rw1_on_a", "rw1_on_b", "rw2_on_a", "rw2_on_b"]:
    if idsets[f] not in labels.values():
        labels["idset" + "ABCDEF"[len(labels)]] = idsets[f]
lab_of = {f: next(k for k, v in labels.items() if v == idsets[f]) for f in idsets}
do1 = jload(repo_or_branch(f"experiments/{T_R08}/results/rw4/do1_timing_table.json", f"hive/{T_R08}"))
do1_key = {"rw1_off_a": "off_a", "rw1_on_a": "on_a", "rw1_off_b": "off_b", "rw1_on_b": "on_b",
           "rw2_on_a": "rw2_on_a", "rw2_on_b": "rw2_on_b"}
r08_check = []
for step, ver, com, fl, f in R08_ARMS:
    src = f"{R08_EV}/{f}.json"
    D = jload(src)["r08_derived"]
    k_on = 0
    for did in sorted(D):
        o = 1 if D[did].get("lag_admit") == 0 else 0
        k_on += o
        row("r08-same-turn", "R-08", step, ver, com, fl, lab_of[f], did, f"s2turn:{D[did].get('derive_turn')}", o, o, 1, "per_case", src)
    t = do1[do1_key[f]]
    assert len(D) == int(t["n"]) and k_on == int(t["admit_on_time"]), f
    r08_check.append(f"{f}:{lab_of[f]}:n={len(D)}=do1;on_time={k_on}=do1")
early = {f: jload(f"{R08_EV}/{f}.json")["r08_derived"] for f in ("full1", "full_on60")}
inter = len(set(early["full1"]) & set(early["full_on60"]))


def r08src(nm):
    return repo_or_branch(f"experiments/{T_R08}/results/{nm}", f"hive/{T_R08}")


HIST.append(dict(
    history="r08-same-turn", feature="R-08", task_ids=[T_R08],
    outcome_measure="evidence <arm>.json r08_derived[id].lag_admit == 0 (admitted on the turn derived; report 'admit on-time', rw4 do1_timing_table.admit_on_time)",
    case_set=dict(code="derived_ids_per_idset", n_cases=sum(len(v) for v in labels.values()),
                  n_conversations=1, idsets={k: len(v) for k, v in labels.items()},
                  arm_to_idset={f: lab_of[f] for f in idsets},
                  conversation_code="one S2 interaction replay (t-2026-12-02-wmtm-s2-interactions); conversation column = deriving turn index"),
    versions=[V(0, "off", "83a1654", "", "per_case", r08src("rw1/lag_off_a.json"), extra=dict(arms=["rw1_off_a", "rw1_off_b"])),
              V(1, "rw1on", "83a1654", ON, "per_case", r08src("rw1/lag_on_a.json"),
                extra=dict(arms=["rw1_on_a", "rw1_on_b"], code_commits=["bdf0e3c", "83a1654"])),
              V(2, "rw2on", "b9e2206", ON, "per_case", r08src("rw2/lag_rw2_on_b.json"),
                extra=dict(arms=["rw2_on_b"], code_commits=["7f92db6", "b9e2206"])),
              V(2, "rw2on.rep", "b9e2206", ON, "per_case", r08src("rw2/lag_rw2_on_a.json"),
                extra=dict(arms=["rw2_on_a"], replicate_of="rw2on"))],
    contract=dict(group="idsetA", pass_line_k=30, of_n=292,
                  per_group=[dict(group=k, pass_line_k=-(-len(v) // 10), of_n=len(v)) for k, v in labels.items()],
                  rule_code="on_time_admission_must_rise_ge_10pct_vs_off(off=0) AND p95_turn_time_rise_le_3s",
                  source=f"order drop rule 'as written', restated in experiments/{T_R08}/REPORT_rw1.md; order file not found locally"),
    rerun=None,
    notes_code=["all outcomes 0 in every arm (270/270 same-turn passes killed at the 3 s cap)",
                "off_a/off_b and rw2_on_a/rw2_on_b are replicate runs; derived-id sets differ between some replicates",
                f"early arms full1(off) vs full_on60(wait 60 s, Do-2 patch) not on the same cases: ids {len(early['full1'])}/{len(early['full_on60'])}, shared {inter}; excluded",
                "pilot runs (3 turns) excluded", "p95 latency is the second contract criterion (not per case)",
                "evidence arm files also hold turn text fields: only r08_derived read"] + r08_check))

# ---------------------------------------------------------------- output
w = csv.DictWriter(sys.stdout, fieldnames=COLS, lineterminator="\n")
w.writeheader()
for r in ROWS:
    w.writerow(r)
if JSON_OUT:
    with open(JSON_OUT, "w") as fh:
        json.dump(HIST, fh, indent=1)
