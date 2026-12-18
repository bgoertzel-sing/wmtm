#!/usr/bin/env python3
"""WP4 inventory extractor, group 'mem' (WMTM memory features M-02, M-03, M-05, M-06, M-07, M-09, M-12).

Usage: python3 extract_mem.py <wmtm-worktree> [--histories OUT.json]
Prints the CSV of per-case / totals rows to stdout.  With --histories, also writes the history
objects (versions, declarations, contracts, rerun notes) to OUT.json.

Read-only: reads /srv/hive-evidence/<task>/ files, files of the worktree, and other branches via
'git show'.  Writes nothing except the optional --histories file.  Output holds ids, counts,
hashes, flag names and commit hashes only (no note/message text).  Free-text columns of the
spot-check tables (the reviewer's reason) are never read into the output.
"""
import csv, hashlib, json, os, re, subprocess, sys

EV = "/srv/hive-evidence"
COLS = ["history", "feature", "step", "version", "commit", "flags", "case_group", "case_id",
        "conversation", "outcome", "k", "n", "granularity", "source", "source_sha256"]

WT = None
_cache = {}


# ---------------------------------------------------------------- file access
def read_bytes(src):
    """src: absolute path, repo-relative path, or git:<branch>:<path>."""
    if src in _cache:
        return _cache[src]
    if src.startswith("git:"):
        _, br, path = src.split(":", 2)
        b = subprocess.run(["git", "-C", WT, "show", "%s:%s" % (br, path)],
                           capture_output=True, check=True).stdout
    elif os.path.isabs(src):
        with open(src, "rb") as f:
            b = f.read()
    else:
        with open(os.path.join(WT, src), "rb") as f:
            b = f.read()
    _cache[src] = b
    return b


def sha(src):
    return hashlib.sha256(read_bytes(src)).hexdigest()


def jload(src):
    return json.loads(read_bytes(src).decode())


def text(src):
    return read_bytes(src).decode()


def git(*args):
    r = subprocess.run(["git", "-C", WT] + list(args), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def commit_date(c):
    return git("show", "-s", "--format=%cI", c) if c else ""


def first_add_date(path):
    out = git("log", "--all", "--diff-filter=A", "--format=%cI", "--", path)
    return out.splitlines()[-1] if out else ""


ROWS = []


def row(h, step, version, commit, flags, group, case_id, conv, outcome, k, n, gran, src):
    ROWS.append({"history": h["history"], "feature": h["feature"], "step": step, "version": version,
                 "commit": commit, "flags": flags, "case_group": group, "case_id": case_id,
                 "conversation": conv, "outcome": "" if outcome is None else int(outcome),
                 "k": k, "n": n, "granularity": gran, "source": src, "source_sha256": sha(src)})


def same_json(a_src, b_src, ignore=()):
    a, b = jload(a_src), jload(b_src)
    for key in ignore:
        a.pop(key, None)
        b.pop(key, None)
    return a == b


def same_bytes(a_src, b_src):
    return read_bytes(a_src) == read_bytes(b_src)


def sid(snapshot_sha):
    return (snapshot_sha or "")[:12]


# ---------------------------------------------------------------- history specs
HISTORIES = []


def H(**kw):
    HISTORIES.append(kw)
    return kw


def ver(step, version, commit, flags="", declared=None, granularity="per_case", result_path="",
        result_commit=""):
    return {"step": step, "version": version, "commit": commit, "flags": flags,
            "declared": declared or {"code": "none", "scope_groups": [], "named_cases": [], "source": ""},
            "granularity": granularity, "_result_path": result_path, "_result_commit": result_commit}


def decl(code, groups, source, named=()):
    return {"code": code, "scope_groups": list(groups), "named_cases": list(named), "source": source}


# ---- M-02 flag-off identity (3 frozen states)
M02 = EV + "/t-2026-11-30-wmtm-m02-usefulness"
M02_REP = "reports/t-2026-11-30-wmtm-m02-usefulness/REPORT.md"
h_m02 = H(history="m02-flagoff-identity", feature="M-02",
          task_ids=["t-2026-11-30-wmtm-m02-usefulness"],
          outcome_measure="flagoff_diff: run output JSON (all fields) of the version with usefulness_signal off "
                          "equal to base f0 output on the same frozen state (1=identical)",
          case_code="m02-frozen-states-R1R2R3-40x3-seed7",
          contract={"group": "frozen_states", "pass_line_k": 3, "of_n": 3,
                    "source": "order requirement (flag off identical to main), as restated in " + M02_REP +
                              " (order text not located)"},
          versions=[ver(0, "base-6505b58-f0", "6505b58", result_path=M02_REP),
                    ver(1, "m02-rev1-f0", "3f4beae",
                        declared=decl("no_change", ["frozen_states"], "commit 3f4beae (flag default off)"),
                        result_path=M02_REP),
                    ver(2, "m02-rev2-f0", "b5b2e3b",
                        declared=decl("none", ["frozen_states"], "commit b5b2e3b (fix described for flag-on path only)"),
                        result_commit="d4ff999")],
          notes_code=["outcome_relative_to_step0", "step0_rows_trivially_1",
                      "flag_on_arms_exist_no_pass_fail(R*.m02.f1*: continuous utility/eviction stats)",
                      "rev2_base_f0_replicate_of_rev1_base_f0", "synthetic_turn_script_on_real_frozen_states",
                      "rev2_result_date=report_rev2_commit_d4ff999"])


def build_m02(h):
    vs = h["versions"]
    for st in ("R1", "R2", "R3"):
        base = "%s/out/%s.base.f0.json" % (M02, st)
        conv = sid(jload(base).get("snapshot_sha256"))
        row(h, 0, vs[0]["version"], vs[0]["commit"], "", "frozen_states", st, conv, 1, 1, 1, "per_case", base)
        for v, d in ((vs[1], M02 + "/out"), (vs[2], M02 + "/rev2/out")):
            src = "%s/%s.m02.f0.json" % (d, st)
            o = same_json(src, "%s/%s.base.f0.json" % (d, st))
            row(h, v["step"], v["version"], v["commit"], "", "frozen_states", st, conv, o, int(o), 1, "per_case", src)


# ---- M-02 fresh-instance api tests (red/green, from report)
M02_TESTS = ["test_api_fresh_instance_per_turn_displayed_only_item_gains_no_use_with_flag_on",
             "test_api_fresh_instance_matches_persistent_instance_flag_on",
             "test_api_fresh_instance_flag_off_display_and_query_still_count_as_use"]
h_m02t = H(history="m02-fresh-instance-tests", feature="M-02",
           task_ids=["t-2026-11-30-wmtm-m02-usefulness"],
           outcome_measure="pytest pass (1) / fail (0) of the review-1 fresh-instance api tests, as reported "
                           "in REPORT.md section Red/green (no per-test output file kept)",
           case_code="m02-fresh-instance-api-tests",
           contract=None,
           versions=[ver(0, "api-at-5d6b484", "5d6b484", result_commit="d4ff999"),
                     ver(1, "m02-rev2", "b5b2e3b",
                         declared=decl("improves", ["api_tests"], "commit b5b2e3b"),
                         result_commit="d4ff999")],
           notes_code=["values_transcribed_from_report_prose", "third_test_flag_off_outcome_at_5d6b484_inferred",
                       "tests_added_in_same_commit_as_fix", "flags_column_marks_tests_set_flag_themselves"])


def build_m02t(h):
    t = text(M02_REP)
    for name in M02_TESTS:
        assert name in t, name
    assert re.search(r"set back to 5d6b484, the first two new tests fail", t)
    old = [0, 0, 1]
    for i, name in enumerate(M02_TESTS):
        row(h, 0, "api-at-5d6b484", "5d6b484", "", "api_tests", name, "", old[i], old[i], 1, "per_case", M02_REP)
        row(h, 1, "m02-rev2", "b5b2e3b", "", "api_tests", name, "", 1, 1, 1, "per_case", M02_REP)


# ---- M-03 promotion: flag-off identity vs 9ae53b4 (4 runs)
M03 = EV + "/t-2026-11-30-wmtm-m03-promotion"
M03_REP = "reports/t-2026-11-30-wmtm-m03-promotion/REPORT.md"
h_m03o = H(history="m03-flagoff-identity-9ae53b4", feature="M-03",
           task_ids=["t-2026-11-30-wmtm-m03-promotion", "t-2026-12-01-wmtm-m03-scrub"],
           outcome_measure="flagoff_diff.py KEYS (writes, eviction_order, final, pc_runs, final_state_sha256, ...) "
                           "of branch with eviction_writeback off equal to base (1=identical); whole JSON compared here",
           case_code="m03-frozen-states-R1R2R3-40x3+R3pc-60x3-seed7",
           contract={"group": "frozen_states", "pass_line_k": 4, "of_n": 4,
                     "source": "order requirement (switch off identical to main), as restated in " + M03_REP +
                               " (order text not located)"},
           versions=[ver(0, "base-9ae53b4-off", "9ae53b4", result_path=M03_REP),
                     ver(1, "m03-off", "4a3cee6",
                         declared=decl("no_change", ["frozen_states"], "commit 4eb1e2a (switch default off)"),
                         result_path=M03_REP)],
           notes_code=["outcome_relative_to_step0", "step0_rows_trivially_1",
                       "code_commit_4eb1e2a_driver_4a3cee6", "R3pc=R3_with_S1_pc_runs_injected"])


def build_m03o(h):
    vs = h["versions"]
    for st in ("R1", "R2", "R3", "R3pc"):
        base = "%s/out/%s.base.off.json" % (M03, st)
        br = "%s/out/%s.br.off.json" % (M03, st)
        conv = sid(jload(base).get("snapshot_sha256"))
        row(h, 0, vs[0]["version"], vs[0]["commit"], "", "frozen_states", st, conv, 1, 1, 1, "per_case", base)
        o = same_json(br, base)
        row(h, 1, vs[1]["version"], vs[1]["commit"], "", "frozen_states", st, conv, o, int(o), 1, "per_case", br)


# ---- M-03 rebase: flag-off identity vs 7c53db1 (3 states, two resolutions)
RB = EV + "/t-2026-12-01-wmtm-rebase-m03-scrub"
RBR = "reports/t-2026-12-01-wmtm-rebase-m03-scrub/evidence"
RB_REP = "reports/t-2026-12-01-wmtm-rebase-m03-scrub/REPORT.md"
h_rbo = H(history="m03-rebase-flagoff-identity-7c53db1", feature="M-03",
          task_ids=["t-2026-12-01-wmtm-rebase-m03-scrub"],
          outcome_measure="compare.out whole output equal: rebased tree with eviction_writeback off vs main "
                          "7c53db1 on the same frozen state (1=identical)",
          case_code="m03-frozen-states-R1R2R3-40x3-seed7-on-7c53db1",
          contract={"group": "frozen_states", "pass_line_k": 3, "of_n": 3,
                    "source": "order requirement (switch-off path = main), as restated in " + RB_REP +
                              " (order text not located)"},
          versions=[ver(0, "main-7c53db1-off", "7c53db1", result_path=RBR + "/out/R1.main.off.json"),
                    ver(1, "rebase-a23f51a-off", "a23f51a",
                        declared=decl("no_change", ["frozen_states"], "commit a23f51a (cherry-pick of be2a272, switch default off)"),
                        result_path=RBR + "/rev1/out/R1.rb.off.json"),
                    ver(2, "rebase-62b806b-off", "62b806b",
                        declared=decl("no_change", ["frozen_states"], "commit 62b806b (fix scoped to eviction_writeback on)"),
                        result_path=RBR + "/out/R1.rb.off.json")],
          notes_code=["outcome_relative_to_step0", "step0_rows_trivially_1", "rev1_main_off_replicate_of_main_off",
                      "evidence_also_committed_in_repo_fc5525e"])


def build_rbo(h):
    vs = h["versions"]
    for st in ("R1", "R2", "R3"):
        base = "%s/out/%s.main.off.json" % (RB, st)
        conv = sid(jload(base).get("snapshot_sha256"))
        row(h, 0, vs[0]["version"], vs[0]["commit"], "", "frozen_states", st, conv, 1, 1, 1, "per_case", base)
        for v, d in ((vs[1], RB + "/rev1/out"), (vs[2], RB + "/out")):
            src = "%s/%s.rb.off.json" % (d, st)
            o = same_json(src, "%s/%s.main.off.json" % (d, st))
            row(h, v["step"], v["version"], v["commit"], "", "frozen_states", st, conv, o, int(o), 1, "per_case", src)


# ---- M-03 written exactly once, switch on (S1 pc runs injected, 60x3 turns)
WO_SOURCES = [("m03-3c6b715-on", "3c6b715", M03 + "/shadow/%s.on.all.json"),
              ("m03-scrub-be2a272-on", "be2a272", RB + "/rev1/out/%s.m03.on.json"),
              ("rebase-a23f51a-on", "a23f51a", RB + "/rev1/out/%s.rb.on.json"),
              ("rebase-62b806b-on", "62b806b", RB + "/out/%s.rb.on.json")]
h_wo = H(history="m03-write-once", feature="M-03",
         task_ids=["t-2026-11-30-wmtm-m03-promotion", "t-2026-12-01-wmtm-m03-scrub",
                   "t-2026-12-01-wmtm-rebase-m03-scrub"],
         outcome_measure="per would-be write id: written exactly once in the run (writes list count==1 -> 1, "
                         "else 0); compare.out field 'ids written more than once'",
         case_code="m03-switch-on-R1R2R3-60x3-seed7-S1-injected; case = write id per state (R1 writes none)",
         contract={"group": "write_ids", "pass_line_k": None, "of_n": None,
                   "source": "M-03 order (written back or promoted exactly once), as restated in " + M03_REP +
                             " Question (order text not located); pass line = all ids"},
         versions=[ver(0, "m03-3c6b715-on", "3c6b715", result_path=M03_REP),
                   ver(1, "m03-scrub-be2a272-on", "be2a272",
                       declared=decl("no_change", ["write_ids"], "commit be2a272 (scrub: report text only)"),
                       result_path=RBR + "/rev1/out/R2.m03.on.json"),
                   ver(2, "rebase-a23f51a-on", "a23f51a",
                       declared=decl("restores", ["write_ids"], "rebase order (keep PR 69 switch-on behaviour), as "
                                     "restated in " + RB_REP + "; commit a23f51a"),
                       result_path=RBR + "/rev1/out/R2.rb.on.json"),
                   ver(3, "rebase-62b806b-on", "62b806b",
                       declared=decl("improves", ["write_ids"], "commit 62b806b"),
                       result_path=RBR + "/out/R2.rb.on.json")],
         notes_code=["all_arms_eviction_writeback=true", "be2a272_run_twice(rev1/out,out)=replicate_one_version",
                     "step0_shadow_settings_arms(off,m05,m02,rerun)_excluded_different_case_sets",
                     "62b806b_written_after_rev1_failure_seen", "R1_no_writes_in_any_version"])


def build_wo(h):
    allids = 0
    for st in ("R1", "R2", "R3"):
        counts = []
        ids = set()
        for _, _, pat in WO_SOURCES:
            d = jload(pat % st)
            c = {}
            for w in d.get("writes") or []:
                c[w["id"]] = c.get(w["id"], 0) + 1
            counts.append((d, c))
            ids |= set(c)
        allids += len(ids)
        for step, ((vname, com, pat), (d, c)) in enumerate(zip(WO_SOURCES, counts)):
            conv = sid(d.get("snapshot_sha256"))
            for i in sorted(ids):
                o = c.get(i, 0) == 1
                row(h, step, vname, com, "", "write_ids", i, "%s:%s" % (st, conv), o, int(o), 1, "per_case", pat % st)
    h["contract"]["pass_line_k"] = allids
    h["contract"]["of_n"] = allids
    for st in ("R1", "R2", "R3"):
        a, b = jload(RB + "/rev1/out/%s.m03.on.json" % st), jload(RB + "/out/%s.m03.on.json" % st)
        assert a.get("writes") == b.get("writes"), "be2a272 replicate differs on " + st


# ---- M-05 flag-off identity on frozen snapshots (replay_ff 16 configs + branch tool 6 configs)
M05 = EV + "/t-2026-11-27-wmtm-m05-frozen-replay"
M05_SNAPS = ["backup-wmtm-", "live-copy-20"]
h_m05 = H(history="m05-flagoff-identity", feature="M-05",
          task_ids=["t-2026-11-26-wmtm-m05-eviction", "t-2026-11-27-wmtm-m05-frozen-replay"],
          outcome_measure="flagoff_diff: every replay_ff field equal base vs branch with composite_eviction off "
                          "(ignoring wrapper metadata forget_phase_takes_cfg); tool runs: byte-identical jsonl",
          case_code="m05-frozen-snapshots(live-copy-20261127,backup-20261114) x cap{native,45,30,15} x cycles{1,3} "
                    "(+ tool x cap{native,30,15})",
          contract={"group": "all", "pass_line_k": 22, "of_n": 22,
                    "source": "order of t-2026-11-27-wmtm-m05-frozen-replay (flag off byte-identical to base 915bc8c), "
                              "as restated in its /srv REPORT.md summary (order text not located)"},
          versions=[ver(0, "base-915bc8c-f0", "915bc8c"),
                    ver(1, "m05-f0", "7de2756",
                        declared=decl("no_change", ["replay_ff", "tool"], "commit c88abb2 (flag default off)"))],
          notes_code=["outcome_relative_to_step0", "step0_rows_trivially_1", "result_files_not_in_git",
                      "base_driver_one_line_adapted(m05_replay_base.diff)",
                      "flag_on_arms_exist_no_pass_fail(derived_evicted_counts, jaccard)",
                      "conversation=snapshot_sha12"])


def build_m05(h):
    for snap in M05_SNAPS:
        for cap in ("native", "45", "30", "15"):
            for k in ("1", "3"):
                b = "%s/out/%s.c%s.k%s.base.f0.json" % (M05, snap, cap, k)
                m = "%s/out/%s.c%s.k%s.m05.f0.json" % (M05, snap, cap, k)
                conv = sid(jload(b).get("snapshot_sha256"))
                cid = "%s.c%s.k%s" % (snap.rstrip("-"), cap, k)
                row(h, 0, "base-915bc8c-f0", "915bc8c", "", "replay_ff", cid, conv, 1, 1, 1, "per_case", b)
                o = same_json(m, b, ignore=("forget_phase_takes_cfg",))
                row(h, 1, "m05-f0", "7de2756", "", "replay_ff", cid, conv, o, int(o), 1, "per_case", m)
        for cap in ("native", "30", "15"):
            b = "%s/out/%s.tool.c%s.base.f0.jsonl" % (M05, snap, cap)
            m = "%s/out/%s.tool.c%s.m05.f0.jsonl" % (M05, snap, cap)
            cid = "%s.tool.c%s" % (snap.rstrip("-"), cap)
            conv = sid(jload("%s/out/%s.c%s.k1.base.f0.json" % (M05, snap, cap)).get("snapshot_sha256"))
            row(h, 0, "base-915bc8c-f0", "915bc8c", "", "tool", cid, conv, 1, 1, 1, "per_case", b)
            o = same_bytes(m, b)
            row(h, 1, "m05-f0", "7de2756", "", "tool", cid, conv, o, int(o), 1, "per_case", m)


# ---- M-05 eviction task: local 200-seed synthetic differential (totals only)
M05_REP = "reports/t-2026-11-26-wmtm-m05-eviction/REPORT.md"
h_m05s = H(history="m05-flagoff-synthetic-200", feature="M-05",
           task_ids=["t-2026-11-26-wmtm-m05-eviction"],
           outcome_measure="flagoff_replay.py: eviction traces + forget logs of 200 seeded admit/forget sequences "
                           "byte-identical base vs branch (only the whole-output sha256 was kept)",
           case_code="m05-synthetic-seeded-200",
           contract={"group": "all", "pass_line_k": 200, "of_n": 200,
                     "source": "order requirement (flag-off behaviour exactly as today), as restated in " + M05_REP},
           versions=[ver(0, "base-915bc8c", "915bc8c", granularity="totals_only", result_path=M05_REP),
                     ver(1, "m05-c88abb2-f0", "c88abb2", granularity="totals_only",
                         declared=decl("no_change", ["synthetic"], "commit c88abb2 (flag default off)"),
                         result_path=M05_REP)],
           rerun={"possible": True,
                  "why": "outputs not kept; generator is seeded and synthetic; whole-output sha equality already "
                         "implies every sequence identical, a rerun would only label per-seed rows",
                  "frozen_inputs_path": "reports/t-2026-11-26-wmtm-m05-eviction/tools/flagoff_replay.py (no data input)",
                  "needs_parse_or_llm": False},
           notes_code=["whole_output_sha_equal_implies_all_cases_equal", "seed_ids_not_recorded",
                       "frozen_pop-os_replay_done_later_in_m05-flagoff-identity"])


def build_m05s(h):
    t = text(M05_REP)
    n = int(re.search(r"runs (\d+) seeds", t).group(1))
    assert re.search(r"byte-identical: sha256 ([0-9a-f]{64}) for both", t)
    for v in h["versions"]:
        row(h, v["step"], v["version"], v["commit"], "", "synthetic", "all", "", None, n, n, "totals_only", M05_REP)


# ---- M-06 / M-12 flag-off replay identity on synthetic fixtures (fresh / single modes)
M06 = EV + "/t-2026-12-02-wmtm-m06-lti-recall"
M12 = EV + "/t-2026-12-02-wmtm-m12-attention-growth"
M06_REP = "reports/t-2026-12-02-wmtm-m06-lti-recall/REPORT.md"
M12_REP = "reports/t-2026-12-02-wmtm-m12-attention-growth/REPORT.md"


def build_fixture_identity(h, path):
    for line in text(path).splitlines():
        m2 = re.match(r"(\w+) steps (\d+) diffs (.*) sha main ([0-9a-f]+) head ([0-9a-f]+)", line)
        if not m2:
            continue
        mode = m2.group(1)
        o = m2.group(3).strip() == "[]" and m2.group(4) == m2.group(5)
        v0, v1 = h["versions"]
        row(h, 0, v0["version"], v0["commit"], "", "synthetic_fixture", mode, "", 1, 1, 1, "per_case", path)
        row(h, 1, v1["version"], v1["commit"], "", "synthetic_fixture", mode, "", o, int(o), 1, "per_case", path)


h_m06 = H(history="m06-weight0-identity", feature="M-06",
          task_ids=["t-2026-12-02-wmtm-m06-lti-recall"],
          outcome_measure="flagoff_replay.txt: synthetic replay fixtures, 17 steps per mode, diffs [] and sha equal "
                          "main vs head with recall_lti_weight 0 / writeback_lti off (1=identical)",
          case_code="synthetic-replay-fixtures-fresh-single-17steps",
          contract={"group": "synthetic_fixture", "pass_line_k": 2, "of_n": 2,
                    "source": "order (weight 0 by default, flag-off identical), as restated in " + M06_REP +
                              " (order text not located)"},
          versions=[ver(0, "main-12d6b99", "12d6b99", result_path=M06_REP),
                    ver(1, "m06-3e92695-w0", "3e92695",
                        declared=decl("no_change", ["synthetic_fixture"], "commit e2410f8 (weight 0, writeback_lti off)"),
                        result_path=M06_REP)],
          notes_code=["case=mode(17 steps each)", "same_fixture_and_main_sha_as_m12-flagoff-identity",
                      "outcome_relative_to_step0", "not_on_real_frozen_state"])

h_m06s = H(history="m06-spotcheck", feature="M-06",
           task_ids=["t-2026-12-02-wmtm-m06-lti-recall"],
           outcome_measure="spotcheck.tsv verdict (better/same/worse for the LTI arm) on each top-10 swap; an arm "
                           "scores 1 unless the other arm was judged better (same -> both 1)",
           case_code="m06-shadow-swaps-w0.1-cap8 (10 of 11 swaps; case = query id|moved-up cluster id)",
           contract=None,
           versions=[ver(0, "w0", "3e92695", result_path=M06_REP),
                     ver(1, "w0.1-cap8", "3e92695", flags="recall_lti_weight=0.1;recall_lti_cap=8",
                         result_path=M06_REP)],
           notes_code=["pairwise_verdict_encoding", "one_reader_judgment", "reason_column_not_read",
                       "queries_are_recent_notes_not_turns", "other_arms(cap30,w1,w5)_no_spotcheck",
                       "frozen_copies_in_evidence(copy/)"])


def build_spot_m06(h):
    p = M06 + "/obs/spotcheck.tsv"
    lines = text(p).splitlines()
    hdr = lines[0].split("\t")
    qi, mi, vi = hdr.index("query"), hdr.index("moved_up_lti_cluster"), hdr.index("verdict")
    for ln in lines[1:]:
        f = ln.split("\t")
        if len(f) <= vi:
            continue
        v = f[vi].strip()
        assert v in ("better", "same", "worse"), "unexpected verdict code"
        cid = "%s|%s" % (f[qi], f[mi])
        o0, o1 = v != "better", v != "worse"
        row(h, 0, "w0", "3e92695", "", "swaps", cid, f[qi], o0, int(o0), 1, "per_case", p)
        row(h, 1, "w0.1-cap8", "3e92695", "recall_lti_weight=0.1;recall_lti_cap=8", "swaps", cid, f[qi], o1, int(o1), 1,
            "per_case", p)


# ---- M-07 forgotten derivations on frozen live state (totals) + new tests red/green
M07 = EV + "/t-2026-11-26-wmtm-m07-forgetting-log"
M07_REP = "reports/t-2026-11-26-wmtm-m07-forgetting-log/REPORT.md"
h_m07 = H(history="m07-forgotten-derivs", feature="M-07",
          task_ids=["t-2026-11-26-wmtm-m07-forgetting-log"],
          outcome_measure="replay.out B_forgotten_derivs of B_total_derivs: derivations still treated as forgotten "
                          "after a sequential replay with cap 100 on the frozen live state",
          case_code="m07-frozen-live-state-cycle20584-cap100-derivations",
          contract={"group": "derivations", "pass_line_k": 79, "of_n": 79,
                    "source": "order (forgotten conclusion re-admitted only via STI test however long ago), as restated "
                              "in " + M07_REP + "; n taken from replay.out"},
          versions=[ver(0, "main-915bc8c", "915bc8c", granularity="totals_only", result_path=M07_REP),
                    ver(1, "m07-f966a9e", "f966a9e", granularity="totals_only",
                        declared=decl("improves", ["derivations"], "order as restated in REPORT; commit f966a9e"),
                        result_path=M07_REP)],
          rerun={"possible": True,
                 "why": "replay.out keeps counts only; per-derivation keys (hashes) would need m07_replay.py extended "
                        "to print them, run on 915bc8c and f966a9e (WMTM code run, not done here)",
                 "frozen_inputs_path": M07 + "/frozen_state_input.json.private (contains note text)",
                 "needs_parse_or_llm": False},
          notes_code=["A_load_as_is_83_of_83_both_versions_not_used", "change_superset_of_main_presumed_not_verified",
                      "window_ids_hash_equal_both", "single_commit_holds_code_and_result"])


def build_m07(h):
    p = M07 + "/replay.out"
    res = {}
    for ln in text(p).splitlines():
        if " " in ln:
            name, js = ln.split(" ", 1)
            res[name] = json.loads(js)
    for v, key in zip(h["versions"], ("main", "change")):
        r = res[key]
        row(h, v["step"], v["version"], v["commit"], "", "derivations", "all", "",
            None, r["B_forgotten_derivs"], r["B_total_derivs"], "totals_only", p)


h_m07t = H(history="m07-new-tests", feature="M-07",
           task_ids=["t-2026-11-26-wmtm-m07-forgetting-log"],
           outcome_measure="pytest pass (1) / fail (0) of the 10 new tests in tests/test_m07_forgetting_log_cap.py",
           case_code="m07-new-tests-10",
           contract=None,
           versions=[ver(0, "main-915bc8c", "915bc8c", result_path=M07_REP),
                     ver(1, "m07-f966a9e", "f966a9e",
                         declared=decl("improves", ["tests"], "commit f966a9e"),
                         result_path=M07_REP)],
           notes_code=["tests_written_with_change", "change_run_quiet_mode_names_from_main_run"])


def build_m07t(h):
    p0, p1 = M07 + "/new_tests_on_main.out", M07 + "/new_tests_on_change.out"
    names = re.findall(r"^FAILED \S+::(test_\w+)", text(p0), re.M)
    m1 = re.search(r"(\d+) passed", text(p1))
    allpass = bool(m1) and int(m1.group(1)) == len(names) and "failed" not in text(p1)
    for nm in names:
        row(h, 0, "main-915bc8c", "915bc8c", "", "tests", nm, "", 0, 0, 1, "per_case", p0)
        row(h, 1, "m07-f966a9e", "f966a9e", "", "tests", nm, "", allpass, int(allpass), 1, "per_case", p1)


# ---- M-09 flag-off recall replay (totals only)
M09_BR = "origin/hive/t-2026-11-27-wmtm-m09-semantic-recall"
M09_REP = "git:%s:reports/t-2026-11-27-wmtm-m09-semantic-recall/REPORT.md" % M09_BR
h_m09 = H(history="m09-flagoff-recall-identity", feature="M-09",
          task_ids=["t-2026-11-27-wmtm-m09-semantic-recall"],
          outcome_measure="flagoff_recall_replay.py: ids and scores of 600 recalls (300 seeded queries x 2 arg sets) "
                          "branch == base, one whole-output sha256",
          case_code="m09-synthetic-journal-36-clusters-300q-x2",
          contract={"group": "all", "pass_line_k": 600, "of_n": 600,
                    "source": "order (flag off: recall exactly as on main), as restated in the branch REPORT.md"},
          versions=[ver(0, "base-915bc8c", "915bc8c", granularity="totals_only",
                        result_path="reports/t-2026-11-27-wmtm-m09-semantic-recall/REPORT.md"),
                    ver(1, "m09-8c8d656-off", "8c8d656", granularity="totals_only",
                        declared=decl("no_change", ["synthetic"], "commit 8c8d656 (recall_semantic default off)"),
                        result_path="reports/t-2026-11-27-wmtm-m09-semantic-recall/REPORT.md")],
          rerun={"possible": True,
                 "why": "only the whole-output sha256 is recorded; per-recall rows need the tool rerun on both commits "
                        "(seeded, frozen clock); flag off loads no embedding model",
                 "frozen_inputs_path": "tests/fixtures/synthetic (journal) + git:" + M09_BR +
                                       ":reports/t-2026-11-27-wmtm-m09-semantic-recall/tools/flagoff_recall_replay.py",
                 "needs_parse_or_llm": False},
          notes_code=["no_evidence_dir", "branch_only_report", "whole_output_sha_equal_implies_all_cases_equal",
                      "flag_on_shadow_not_run(model_absent)"])


def build_m09(h):
    t = text(M09_REP)
    n = int(re.search(r"Output: (\d+) recalls", t).group(1))
    assert re.search(r"branch == 915bc8c, sha256 [0-9a-f]{64}", t)
    for v in h["versions"]:
        row(h, v["step"], v["version"], v["commit"], "", "synthetic", "all", "", None, n, n, "totals_only", M09_REP)


# ---- M-12 flag-off identity + spot-check
h_m12 = H(history="m12-flagoff-identity", feature="M-12",
          task_ids=["t-2026-12-02-wmtm-m12-attention-growth"],
          outcome_measure="flagoff_replay.txt: synthetic replay fixtures, 17 steps per mode, diffs [] and sha equal "
                          "main vs head with bounded_stimulus off (1=identical)",
          case_code="synthetic-replay-fixtures-fresh-single-17steps",
          contract={"group": "synthetic_fixture", "pass_line_k": 2, "of_n": 2,
                    "source": "order (bounded fix behind a flag off by default), as restated in " + M12_REP +
                              " (order text not located)"},
          versions=[ver(0, "main-12d6b99", "12d6b99", result_path=M12_REP),
                    ver(1, "m12-e7b9404-off", "e7b9404",
                        declared=decl("no_change", ["synthetic_fixture"], "commit 6d03731 (bounded_stimulus off)"),
                        result_path=M12_REP)],
          notes_code=["case=mode(17 steps each)", "same_fixture_and_main_sha_as_m06-weight0-identity",
                      "outcome_relative_to_step0", "not_on_real_frozen_state"])

h_m12s = H(history="m12-spotcheck", feature="M-12",
           task_ids=["t-2026-12-02-wmtm-m12-attention-growth"],
           outcome_measure="spotcheck.tsv verdict (better/same/worse for the bounded arm) on each context top-10 swap; "
                           "an arm scores 1 unless the other arm was judged better (same -> both 1)",
           case_code="m12-shadow-context-swaps (10 of 83; case = cycle|query id|entered id)",
           contract=None,
           versions=[ver(0, "off", "e7b9404", result_path=M12_REP),
                     ver(1, "bounded-on", "e7b9404", flags="bounded_stimulus=true", result_path=M12_REP)],
           notes_code=["pairwise_verdict_encoding", "one_reader_judgment", "reason_column_not_read",
                       "queries_are_recent_notes_not_turns", "recall_top10_unchanged_0_of_25",
                       "frozen_copies_in_evidence(copy/)"])


def build_spot_m12(h):
    p = M12 + "/obs/spotcheck.tsv"
    lines = text(p).splitlines()
    hdr = lines[0].split("\t")
    ci, qi, ei, vi = hdr.index("cycle"), hdr.index("query"), hdr.index("entered_ctx_on"), hdr.index("verdict")
    for ln in lines[1:]:
        f = ln.split("\t")
        if len(f) <= vi:
            continue
        v = f[vi].strip()
        assert v in ("better", "same", "worse"), "unexpected verdict code"
        cid = "c%s|%s|%s" % (f[ci], f[qi], f[ei])
        o0, o1 = v != "better", v != "worse"
        row(h, 0, "off", "e7b9404", "", "context_swaps", cid, f[qi], o0, int(o0), 1, "per_case", p)
        row(h, 1, "bounded-on", "e7b9404", "bounded_stimulus=true", "context_swaps", cid, f[qi], o1, int(o1), 1,
            "per_case", p)


BUILDERS = [(h_m02, build_m02), (h_m02t, build_m02t), (h_m03o, build_m03o), (h_rbo, build_rbo), (h_wo, build_wo),
            (h_m05, build_m05), (h_m05s, build_m05s),
            (h_m06, lambda h: build_fixture_identity(h, M06 + "/obs/flagoff_replay.txt")),
            (h_m06s, build_spot_m06), (h_m07, build_m07), (h_m07t, build_m07t), (h_m09, build_m09),
            (h_m12, lambda h: build_fixture_identity(h, M12 + "/obs/flagoff_replay.txt")), (h_m12s, build_spot_m12)]


def histories_json():
    out = []
    for h, _ in BUILDERS:
        rows = [r for r in ROWS if r["history"] == h["history"]]
        cases = {(r["case_group"], r["conversation"], r["case_id"]) for r in rows if r["granularity"] == "per_case"}
        convs = {r["conversation"].split(":")[0] for r in rows if r["conversation"]}
        n_cases = len(cases) if cases else max([int(r["n"]) for r in rows] or [0])
        vs = []
        for v in h["versions"]:
            rd = ""
            if v["_result_commit"]:
                rd = commit_date(v["_result_commit"])
            elif v["_result_path"]:
                rd = first_add_date(v["_result_path"])
            vs.append({"step": v["step"], "version": v["version"], "commit": v["commit"],
                       "commit_date_iso": commit_date(v["commit"]), "result_date_iso": rd,
                       "flags": v["flags"], "declared": v["declared"], "granularity": v["granularity"]})
        out.append({"history": h["history"], "feature": h["feature"], "task_ids": h["task_ids"],
                    "outcome_measure": h["outcome_measure"],
                    "case_set": {"code": h["case_code"], "n_cases": n_cases, "n_conversations": len(convs)},
                    "versions": vs, "contract": h.get("contract"),
                    "rerun": h.get("rerun"), "notes_code": h.get("notes_code", [])})
    return out


def main():
    global WT
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: extract_mem.py <wmtm-worktree> [--histories OUT.json]")
    WT = os.path.abspath(args[0])
    hist_out = args[args.index("--histories") + 1] if "--histories" in args else None
    for h, b in BUILDERS:
        b(h)
    w = csv.DictWriter(sys.stdout, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in ROWS:
        w.writerow(r)
    if hist_out:
        with open(hist_out, "w") as f:
            json.dump(histories_json(), f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
