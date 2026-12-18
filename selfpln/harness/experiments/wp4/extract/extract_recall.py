#!/usr/bin/env python3
"""WP4 inventory, group 'recall': graph recall / recall budget / spread-seed replays (t-2026-11-10 .. 11-13).

Usage: extract_recall.py <wmtm worktree> [--histories OUT.json]
Prints the inventory CSV (SPEC.md columns) to stdout; with --histories also writes histories_recall.json.
Read only: reads report files in the worktree and older trees via 'git show <ref>:<path>'; writes only OUT.json.
Only ids, counts, hashes, flag names and commit hashes are emitted.  Case ids of the probe histories are
't<turn index>:<synthetic cluster id>' (cluster ids are generator hex ids 'syn-<hex>', not text; any id that is
not a plain token is replaced by the first 12 hex digits of its sha256).
Consistency checks (replicates agree per case, sums equal the reports' summary.json) go to stderr.
"""
import csv, hashlib, json, os, re, subprocess, sys
from collections import OrderedDict, defaultdict

COLS = ["history", "feature", "step", "version", "commit", "flags", "case_group", "case_id", "conversation",
        "outcome", "k", "n", "granularity", "source", "source_sha256"]
WT = None
_sha_cache, _git_cache = {}, {}
CHECKS = []


def warn(*a):
    print("[extract_recall]", *a, file=sys.stderr)


def git(*args):
    return subprocess.run(["git", "-C", WT] + list(args), check=True, capture_output=True).stdout


def git_text(*args):
    return git(*args).decode().strip()


def read_bytes(src):
    """src: repo-relative path, absolute path, or git:<ref>:<path>."""
    if src.startswith("git:"):
        _, ref, path = src.split(":", 2)
        return git("show", "%s:%s" % (ref, path))
    p = src if os.path.isabs(src) else os.path.join(WT, src)
    with open(p, "rb") as f:
        return f.read()


def sha(src):
    if src not in _sha_cache:
        _sha_cache[src] = hashlib.sha256(read_bytes(src)).hexdigest()
    return _sha_cache[src]


def commit_date(c):
    if not c:
        return ""
    key = ("cd", c)
    if key not in _git_cache:
        try:
            _git_cache[key] = git_text("log", "-1", "--format=%cI", c)
        except subprocess.CalledProcessError:
            _git_cache[key] = ""
    return _git_cache[key]


def added_date(src):
    """committer date of the commit that first added the file (git log --all --diff-filter=A)."""
    path = src.split(":", 2)[2] if src.startswith("git:") else src
    key = ("ad", path)
    if key not in _git_cache:
        out = git_text("log", "--all", "--diff-filter=A", "--format=%h %cI", "--", path).splitlines()
        _git_cache[key] = out[-1].split()[1] if out else ""
    return _git_cache[key]


def safe_id(x):
    if re.fullmatch(r"[A-Za-z0-9_.:\-]+", x):
        return x
    return hashlib.sha256(x.encode()).hexdigest()[:12]


ROWS = []


def row(**kw):
    r = {c: "" for c in COLS}
    r.update({k: ("" if v is None else v) for k, v in kw.items()})
    r["source_sha256"] = sha(r["source"])
    ROWS.append(r)


# -----------------------------------------------------------------------------------------------------------
# 1. gap12-tests-1110: tests of t-2026-11-10-wmtm-graph-recall, base 265062e vs b9c9d51
# -----------------------------------------------------------------------------------------------------------
GR = "reports/t-2026-11-10-wmtm-graph-recall"
GAP_TESTS = ["test_s3_3_spreading_activation_recalls_linked_cluster_without_keywords",
             "test_s8_1_spreading_activation_follows_promotes_from"]


def test_case_id(name, param):
    """test function name (an identifier) + parameter; a non-token parameter is replaced by sha256[:12]."""
    if param is None:
        return name
    return "%s[%s]" % (name, safe_id(param))


def hist_gap_tests():
    H, F = "gap12-tests-1110", "GAP-1+GAP-2"
    tfile = "git:b9c9d51:tests/test_graph_recall.py"
    lines = read_bytes(tfile).decode().splitlines()
    cases = []  # (group, pytest id, case id)
    for idx, ln in enumerate(lines):
        m = re.match(r"def (test_\w+)\(", ln)
        if not m:
            continue
        prev = lines[idx - 1] if idx else ""
        pm = re.match(r'@pytest\.mark\.parametrize\("(\w+)", (.*)\)\s*$', prev)
        if pm and pm.group(2).startswith("range("):
            n = int(re.match(r"range\((\d+)\)", pm.group(2)).group(1))
            cases += [("property", "%s[%d]" % (m.group(1), i), test_case_id(m.group(1), str(i))) for i in range(n)]
        elif pm:
            for v in re.findall(r'"([^"]*)"', pm.group(2)):
                cases.append(("new_tests", "%s[%s]" % (m.group(1), v), test_case_id(m.group(1), v)))
        else:
            cases.append(("new_tests", m.group(1), m.group(1)))
    base_log = GR + "/failing_on_base.log"
    bl = read_bytes(base_log).decode()
    failed = set(l.split("::", 1)[1].strip() for l in bl.splitlines() if l.startswith("FAILED "))
    m = re.search(r"(\d+) failed, (\d+) passed", bl)
    nf, npass = int(m.group(1)), int(m.group(2))
    known = set(c[1] for c in cases)
    ok = nf == len(failed) and nf + npass == len(cases) and failed <= known
    CHECKS.append({"history": H, "check": "failing_on_base counts match collected test ids", "ok": ok})
    if not ok:
        warn("gap tests: count mismatch", nf, npass, len(failed), len(cases))
    after_log = GR + "/full_suite.log"
    al = read_bytes(after_log).decode()
    after_ok = "EXIT=0" in al and not re.search(r"^FAILED", al, re.M)
    base_gap_src = "git:265062e:tests/test_design_s12_gapcheck.py"
    bg = read_bytes(base_gap_src).decode()
    base_gap = {}
    for t in GAP_TESTS:
        i = bg.find("def %s(" % t)
        head = bg[max(0, bg.rfind("\n\n", 0, i - 2)):i]
        base_gap[t] = 0 if "xfail(strict=True" in head else 1
    vers = [(0, "base-265062e", "265062e", ""),
            (1, "graph-recall-b9c9d51", "b9c9d51", "code:graph_recall=1;code:promotes_from_depth1=1")]
    for step, ver, com, flags in vers:
        for grp, pid, cid in cases:
            if step == 0:
                out, s = (0 if pid in failed else 1), base_log
            else:
                out, s = (1 if after_ok else 0), after_log
            row(history=H, feature=F, step=step, version=ver, commit=com, flags=flags, case_group=grp,
                case_id=cid, conversation="", outcome=out, k=out, n=1, granularity="per_case", source=s)
        for t in GAP_TESTS:
            if step == 0:
                out, s = base_gap[t], base_gap_src
            else:
                out, s = (1 if after_ok else 0), after_log
            row(history=H, feature=F, step=step, version=ver, commit=com, flags=flags, case_group="gap_xfail",
                case_id=t, conversation="", outcome=out, k=out, n=1, granularity="per_case", source=s)
    return {
        "history": H, "feature": F,
        "task_ids": ["t-2026-11-10-wmtm-graph-recall", "t-2026-11-10-wmtm-design-gap-check"],
        "outcome_measure": "pytest pass per test id (base: FAILED lines of failing_on_base.log; b9c9d51: full_suite.log "
                           "EXIT=0 with no failures; GAP tests: strict xfail on 265062e = fail)",
        "case_set": {"code": "tests/test_graph_recall.py@b9c9d51 (12 named incl. 2 params + 300 property seeds) + 2 GAP tests "
                             "of tests/test_design_s12_gapcheck.py",
                     "n_cases": len(cases) + len(GAP_TESTS), "n_conversations": 0},
        "versions": [
            {"step": 0, "version": "base-265062e", "commit": "265062e", "commit_date_iso": commit_date("265062e"),
             "result_date_iso": added_date(base_log), "flags": "",
             "declared": {"code": "none", "scope_groups": [], "named_cases": [], "source": ""}, "granularity": "per_case"},
            {"step": 1, "version": "graph-recall-b9c9d51", "commit": "b9c9d51", "commit_date_iso": commit_date("b9c9d51"),
             "result_date_iso": added_date(after_log), "flags": vers[1][3],
             "declared": {"code": "touches_named", "scope_groups": ["gap_xfail"], "named_cases": GAP_TESTS,
                          "source": "265062e:tests/test_design_s12_gapcheck.py (strict xfail markers GAP-1/GAP-2, written by the gap check before the change)"},
             "granularity": "per_case"}],
        "contract": {"group": "gap_xfail", "pass_line_k": 2, "of_n": 2,
                     "source": GR + "/REPORT.md acceptance row 1 (order criterion as restated in the report; the order file itself was not found)"},
        "rerun": None,
        "notes_code": "new_tests/property outcomes on b9c9d51 inferred from full_suite.log EXIT=0 (log lists failures only); "
                      "new tests were written together with the change, so only the 2 GAP tests count as pre-declared; "
                      "base GAP outcome from the strict-xfail marker, consistent with xfailed 8 (base) -> 6 (after); "
                      "parametrized EvidenceFor ids hashed (sha256[:12]) because the parameter is not a plain token",
    }


# -----------------------------------------------------------------------------------------------------------
# 2. floor-replay-1110: 6 arm configs (full/noseed x caches p3/533/f44) x A/B, frozen parses
# -----------------------------------------------------------------------------------------------------------
FR = "reports/t-2026-11-10-wmtm-graph-recall-floor-replay"
GR_FLAGS = "code:graph_recall=1;recall_relevance_floor=0.1;code:pf_direct_weight=0.5"


def hist_floor():
    H, F = "floor-replay-1110", "s8.2-floor+pf-weight"
    src = FR + "/results/judge.out"
    txt = read_bytes(src).decode()
    res = {}
    for m in re.finditer(r"^([AB])_(full|noseed)_[AB]_(\w+) (\{[^}]*\})", txt, re.M):
        d = json.loads(m.group(4).replace("'", '"'))
        res[(m.group(1), "%s_%s" % (m.group(2), m.group(3)))] = d
    arms = sorted({a for _, a in res})
    vers = [(0, "A-265062e", "265062e", ""), (1, "B-26e7769", "26e7769", GR_FLAGS)]
    same = all(res[("A", a)] == res[("B", a)] for a in arms)
    CHECKS.append({"history": H, "check": "A and B judge dicts equal in every arm", "ok": same})
    for step, ver, com, flags in vers:
        X = ver[0]
        for arm in arms:
            d = res[(X, arm)]
            out = 1 if d["W1"] + d["W2"] + d["W3"] == 0 else 0
            row(history=H, feature=F, step=step, version=ver, commit=com, flags=flags, case_group="arm_w123_zero",
                case_id=arm, conversation="frozen20notes", outcome=out, k=out, n=1, granularity="per_case", source=src)
            n = d["CORRECT"] + d["WRONG"] + d["UNCLEAR"] + d["UNJUDGED"]
            if n:
                row(history=H, feature=F, step=step, version=ver, commit=com, flags=flags, case_group="goals_correct",
                    case_id=arm, conversation="frozen20notes", outcome="", k=d["CORRECT"], n=n,
                    granularity="totals_only", source=src)
    vd = lambda: {"code": "none", "scope_groups": [], "named_cases": [], "source": ""}
    return {
        "history": H, "feature": F, "task_ids": ["t-2026-11-10-wmtm-graph-recall-floor-replay"],
        "outcome_measure": "per arm config: W1+W2+W3 == 0 in the version's judge.out dict (the report's 'count rule HOLDS' / "
                           "Mesto s11 W1-W3 = 0); totals rows: CORRECT of goals judged (UNCLEAR/UNJUDGED counted not correct)",
        "case_set": {"code": "20 frozen-parse notes, 6 arm configs (full|noseed x cache p3|533|f44)", "n_cases": len(arms),
                     "n_conversations": 1},
        "versions": [
            {"step": 0, "version": "A-265062e", "commit": "265062e", "commit_date_iso": commit_date("265062e"),
             "result_date_iso": added_date(src), "flags": "", "declared": vd(), "granularity": "per_case+totals_only"},
            {"step": 1, "version": "B-26e7769", "commit": "26e7769", "commit_date_iso": commit_date("26e7769"),
             "result_date_iso": added_date(src), "flags": GR_FLAGS,
             "declared": {"code": "touches_some", "scope_groups": ["graph-only candidates (depth-2 dropped, direct PF kept)"],
                          "named_cases": [],
                          "source": "reports/t-2026-11-10-wmtm-graph-recall/REPORT.md (floor trade-off stated before this replay)"},
             "granularity": "per_case+totals_only"}],
        "contract": None,
        "rerun": {"possible": "partial",
                  "why": "noseed arms need only the frozen caches + 20-note input; full arms also need the seed journal snapshot "
                         "(77c7f485..., not in the repo)",
                  "frozen_inputs_path": "/home/openclaw/research-agent/projects/omegaclaw/frozen_parses/inputs/raw_spec_20notes.json "
                                        "(+ semparse caches nov5_1f1a7a6f, ppv_r1_533c2274, nov9_f44d7b74)",
                  "needs_parse_or_llm": False},
        "notes_code": "A == B on every per-turn row and every judge dict (12 arms); graph-only path never reached, so this "
                      "replay cannot separate A and B; goal ids not stored per goal, so goal verdicts are totals only; "
                      "arms with 0 goals (533, f44) give no totals row; B also carries b9c9d51 graph recall",
    }


# -----------------------------------------------------------------------------------------------------------
# 3/4. recall probe histories (graph-only-probe lineage), one per synthetic journal seed.
# case = (turn i, planted-useful cluster of the turn's topic); outcome = cluster id in that turn's context block
# (turns.jsonl field 'shown'); the sum over cases = summary.json whole_run[arm].shown_useful
# ('useful shown (on-topic)'), the measure the sweep/default reports rank by.
# -----------------------------------------------------------------------------------------------------------
GOP = "reports/t-2026-11-11-wmtm-graph-only-probe"
RB = "reports/t-2026-11-11-wmtm-recall-budget-10"
SS = "reports/t-2026-11-11-wmtm-spread-seeds-probe"
SW = "reports/t-2026-11-13-wmtm-spread-seed-sweep"
SD = "reports/t-2026-11-13-wmtm-spread-seed-default"
BUD = GR_FLAGS + ";recall_budget=10"
FEAT = "GAP-1-recall-spread"


def per_case(turns_src, labels_src):
    LAB = json.loads(read_bytes(labels_src))["labels"]
    planted = defaultdict(list)
    for cid, l in LAB.items():
        if l["useful"] and l["topic"] is not None:
            planted[l["topic"]].append(cid)
    out = OrderedDict()
    for ln in read_bytes(turns_src).decode().splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        shown = set(r["shown"])
        for cid in sorted(planted[r["topic"]]):
            out[("t%02d:%s" % (r["i"], safe_id(cid)), r["kind"])] = 1 if cid in shown else 0
    return out


def summary_shown(summary_src, arm):
    return json.loads(read_bytes(summary_src))["whole_run"][arm]["shown_useful"]


def probe_history(H, conv, labels_src, versions, replicates, task_ids, notes):
    vers_out, n_cases = [], None
    for v in versions:
        tsrc = "%s/%s/turns.jsonl" % (v["src_dir"], v["arm"])
        pc = per_case(tsrc, labels_src)
        if n_cases is not None and n_cases != len(pc):
            warn(H, v["version"], "case count differs", len(pc), n_cases)
        n_cases = len(pc)
        tot = sum(pc.values())
        exp = summary_shown(v["summary"], v["arm"])
        CHECKS.append({"history": H, "version": v["version"], "check": "sum of outcomes == summary shown_useful",
                       "sum": tot, "summary": exp, "ok": tot == exp})
        if tot != exp:
            warn(H, v["version"], "sum", tot, "!= summary shown_useful", exp)
        for (cid, kind), o in pc.items():
            row(history=H, feature=FEAT, step=v["step"], version=v["version"], commit=v["commit"], flags=v["flags"],
                case_group=kind, case_id=cid, conversation=conv, outcome=o, k=o, n=1, granularity="per_case",
                source=tsrc)
        reps = []
        for rsrc in replicates.get(v["version"], []):
            same = per_case(rsrc, labels_src) == pc
            reps.append({"source": rsrc, "source_sha256": sha(rsrc), "same_per_case": same})
            CHECKS.append({"history": H, "version": v["version"], "check": "replicate same per case", "source": rsrc,
                           "ok": same})
            if not same:
                warn(H, v["version"], "replicate differs per case:", rsrc)
        vers_out.append({"step": v["step"], "version": v["version"], "commit": v["commit"],
                         "commit_date_iso": commit_date(v["commit"]), "result_date_iso": added_date(tsrc),
                         "flags": v["flags"], "declared": v["declared"], "granularity": "per_case",
                         "outcome_total": tot, "replicates": reps})
    return {"history": H, "feature": FEAT, "task_ids": task_ids,
            "outcome_measure": "per (turn, planted-useful cluster of the turn's topic): cluster id in turns.jsonl 'shown' "
                               "(sum = summary.json whole_run[arm].shown_useful, 'useful shown (on-topic)')",
            "case_set": {"code": "synthetic probe journal %s: 40 turns (kinds Q1,Q2,Q3,R2,R3) x planted-useful clusters of "
                                 "the turn's topic (labels: %s)" % (conv, labels_src),
                         "n_cases": n_cases, "n_conversations": 1},
            "versions": vers_out, "contract": None, "rerun": None, "notes_code": notes}


def D_NONE():
    return {"code": "none", "scope_groups": [], "named_cases": [], "source": ""}


def hist_s1():
    L = GOP + "/data/labels.json"
    vs = [
        dict(step=0, version="A-kw-only", arm="A", commit="265062e", flags="", src_dir=GOP + "/results",
             summary=GOP + "/results/summary.json", declared=D_NONE()),
        dict(step=1, version="B-graph-top15", arm="B", commit="26e7769", flags=GR_FLAGS, src_dir=GOP + "/results",
             summary=GOP + "/results/summary.json",
             declared={"code": "improves", "scope_groups": ["linked keyword-free clusters"], "named_cases": [],
                       "source": "b9c9d51 / reports/t-2026-11-10-wmtm-graph-recall/REPORT.md (GAP-1)"}),
        dict(step=2, version="C-budget10", arm="C", commit="207c382", flags=BUD, src_dir=RB + "/results",
             summary=RB + "/results/summary.json",
             declared={"code": "improves", "scope_groups": ["admissions (flooding)"], "named_cases": [],
                       "source": RB + "/REPORT.md Summary (order cites design s8.3 purpose of recall_budget)"}),
        dict(step=3, version="D-seeds-focus", arm="D", commit="af934da", flags=BUD + ";recall_spread_seeds=focus",
             src_dir=SS + "/results", summary=SS + "/results/summary.json", declared=D_NONE()),
        dict(step=4, version="E-seeds-turn", arm="E", commit="af934da", flags=BUD + ";recall_spread_seeds=turn",
             src_dir=SS + "/results", summary=SS + "/results/summary.json", declared=D_NONE()),
        dict(step=5, version="F50", arm="F50", commit="572982e",
             flags=BUD + ";recall_spread_seeds=turn;recall_spread_fallback_pct=50", src_dir=SW + "/results",
             summary=SW + "/results/summary.json",
             declared={"code": "improves", "scope_groups": ["no-match turns (Q3,R3,one Q2)"], "named_cases": [],
                       "source": SW + "/REPORT.md Summary ('agreed plan', fixed before the sweep)"}),
        dict(step=6, version="F25", arm="F25", commit="572982e",
             flags=BUD + ";recall_spread_seeds=turn;recall_spread_fallback_pct=25", src_dir=SW + "/results",
             summary=SW + "/results/summary.json", declared=D_NONE()),
        dict(step=7, version="P10", arm="P10", commit="572982e",
             flags=BUD + ";recall_spread_seeds=turn;recall_spread_add_pct=10", src_dir=SW + "/results",
             summary=SW + "/results/summary.json", declared=D_NONE()),
        dict(step=8, version="P25", arm="P25", commit="572982e",
             flags=BUD + ";recall_spread_seeds=turn;recall_spread_add_pct=25", src_dir=SW + "/results",
             summary=SW + "/results/summary.json", declared=D_NONE()),
    ]
    rs = SD + "/results-s20261111"
    reps = {
        "A-kw-only": [RB + "/results/A/turns.jsonl", SS + "/results/A/turns.jsonl", SW + "/results/A/turns.jsonl",
                      rs + "/A/turns.jsonl"],
        "B-graph-top15": [RB + "/results/B/turns.jsonl"],
        "C-budget10": [SS + "/results/C/turns.jsonl"],
        "E-seeds-turn": [SW + "/results/E/turns.jsonl", rs + "/E/turns.jsonl"],
        "F50": [rs + "/F50/turns.jsonl"], "F25": [rs + "/F25/turns.jsonl"],
        "P10": [rs + "/P10/turns.jsonl", rs + "/D/turns.jsonl"], "P25": [rs + "/P25/turns.jsonl"],
    }
    return probe_history(
        "recall-probe-s20261111", "s20261111", L, vs, reps,
        ["t-2026-11-11-wmtm-graph-only-probe", "t-2026-11-11-wmtm-recall-budget-10",
         "t-2026-11-11-wmtm-spread-seeds-probe", "t-2026-11-13-wmtm-spread-seed-sweep",
         "t-2026-11-13-wmtm-spread-seed-default"],
        "journal generator seed 20261111 (sha256 5e93b344..71bd0, gitignored, regenerable); reasoner/PLN off; fixed clock; "
        "each version read from the report that first ran it, later reruns listed as replicates (spread-seeds C = flag "
        "unset; 2d071ad arms set flags explicitly; 2d071ad default arm D = replicate of P10, default flip declared no_change); "
        "B also carries b9c9d51 graph recall; C's declared aim is on admissions, not on this hit measure; "
        "flags column = effective settings relative to A (code:* = code change without a runtime flag)")


def hist_s2():
    L = SD + "/data-s20261113/labels.json"
    rs = SD + "/results-s20261113"
    S = rs + "/summary.json"
    base = BUD + ";recall_spread_seeds=turn"
    vs = [
        dict(step=0, version="A-kw-only", arm="A", commit="265062e", flags="", src_dir=rs, summary=S, declared=D_NONE()),
        dict(step=1, version="E-seeds-turn", arm="E", commit="2d071ad", flags=base, src_dir=rs, summary=S,
             declared=D_NONE()),
        dict(step=2, version="F50", arm="F50", commit="2d071ad", flags=base + ";recall_spread_fallback_pct=50",
             src_dir=rs, summary=S,
             declared={"code": "improves", "scope_groups": ["no-match turns"], "named_cases": [],
                       "source": SW + "/REPORT.md ('agreed plan')"}),
        dict(step=3, version="F25", arm="F25", commit="2d071ad", flags=base + ";recall_spread_fallback_pct=25",
             src_dir=rs, summary=S, declared=D_NONE()),
        dict(step=4, version="P10", arm="P10", commit="2d071ad", flags=base + ";recall_spread_add_pct=10",
             src_dir=rs, summary=S,
             declared={"code": "improves", "scope_groups": ["all"], "named_cases": [],
                       "source": SD + "/REPORT.md (order: P10 made default after leading on s20261111; asks if it still leads)"}),
        dict(step=5, version="P25", arm="P25", commit="2d071ad", flags=base + ";recall_spread_add_pct=25",
             src_dir=rs, summary=S, declared=D_NONE()),
    ]
    reps = {"P10": [rs + "/D/turns.jsonl"]}
    return probe_history(
        "recall-probe-s20261113", "s20261113", L, vs, reps, ["t-2026-11-13-wmtm-spread-seed-default"],
        "second synthetic journal (generator seed 20261113, sha256 0fb3fded..cfa7c, gitignored, regenerable); E..P25 ran "
        "on 2d071ad with explicit flags (their logic was built in af934da / 572982e); D (new default, no flags) = "
        "replicate of P10 (report: check_rerun_wb true); flags column = effective settings relative to A")


def main():
    global WT
    args = sys.argv[1:]
    hist_out = None
    if "--histories" in args:
        i = args.index("--histories")
        hist_out = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    WT = os.path.abspath(args[0])
    H = [hist_gap_tests(), hist_floor(), hist_s1(), hist_s2()]
    w = csv.DictWriter(sys.stdout, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in ROWS:
        w.writerow(r)
    if hist_out:
        for h in H:
            h["checks"] = [c for c in CHECKS if c["history"] == h["history"]]
        with open(hist_out, "w") as f:
            json.dump(H, f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
