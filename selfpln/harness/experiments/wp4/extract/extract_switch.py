#!/usr/bin/env python3
"""WP4 inventory, group 'switch' (S1/S2 replays, prequery, writeback, snapshot guard, improvise, derived).

Usage:  extract_switch.py <wmtm-worktree>            -> CSV of per-case rows on stdout
        extract_switch.py <wmtm-worktree> --json     -> {"histories": [...], "excluded": [...]} on stdout

Read only. Stdlib only. Reads /srv/hive-evidence directly and other branches via git show.
Emits ids, counts, hashes, flag names and commit hashes only. Case ids are cycle numbers, parse-run ids,
note timestamp ids, reader-row sentence indices, P-02 row indices, frozen-state ids or pytest node ids.
"""
import csv, hashlib, io, json, re, subprocess, sys

WT = sys.argv[1]
EV = "/srv/hive-evidence"
COLS = ["history", "feature", "step", "version", "commit", "flags", "case_group", "case_id", "conversation",
        "outcome", "k", "n", "granularity", "source", "source_sha256"]

_cache = {}


def git(*a):
    return subprocess.run(["git", "-C", WT] + list(a), check=True, capture_output=True).stdout


def raw(src):
    """src: absolute path, repo-relative path, or git:<branch>:<path>. Returns bytes."""
    if src not in _cache:
        if src.startswith("git:"):
            _, br, p = src.split(":", 2)
            _cache[src] = git("show", f"{br}:{p}")
        elif src.startswith("/"):
            _cache[src] = open(src, "rb").read()
        else:
            _cache[src] = open(f"{WT}/{src}", "rb").read()
    return _cache[src]


def sha(src):
    return hashlib.sha256(raw(src)).hexdigest()


def js(src):
    return json.loads(raw(src).decode())


def txt(src):
    return raw(src).decode()


def cdate(commit):
    if not commit:
        return ""
    try:
        return git("show", "-s", "--format=%cI", commit).decode().strip()
    except subprocess.CalledProcessError:
        return ""


def adate(ref, path):
    """committer date of the commit that first added <path> on <ref>."""
    try:
        out = git("log", ref, "--diff-filter=A", "--format=%cI", "--", path).decode().split()
        if not out:  # local 'main' ref may lag the worktree: fall back to HEAD, then all refs
            out = git("log", "HEAD", "--diff-filter=A", "--format=%cI", "--", path).decode().split()
        if not out:
            out = git("log", "--all", "--diff-filter=A", "--format=%cI", "--", path).decode().split()
        return out[-1] if out else ""  # git log lists newest first: last = first adding commit
    except subprocess.CalledProcessError:
        return ""


ROWS = []


def row(h, feat, step, ver, commit, flags, group, cid, conv, outcome, src):
    ROWS.append(dict(history=h, feature=feat, step=step, version=ver, commit=commit, flags=flags,
                     case_group=group, case_id=cid, conversation=conv, outcome=int(outcome), k=int(outcome),
                     n=1, granularity="per_case", source=src, source_sha256=sha(src)))


def fl(d):
    return ";".join(f"{k}={json.dumps(v, separators=(',', ':')) if isinstance(v, (dict, list)) else v}"
                    for k, v in sorted(d.items()))


# ---------------------------------------------------------------- 1. S1 shadow bundle, strict reader /75
S1B = "hive/t-2026-11-24-wmtm-s1-shadow-bundle"
S1B_READER = f"git:{S1B}:reports/t-2026-11-24-wmtm-s1-shadow-bundle/reader.json"
CLERK_EXPECT = f"{EV}/t-2026-11-18-wmtm-clerk-ab/review3/refs/reader_expect.tsv"
S1B_ARMS = [("off", {}), ("xr", {"shadow_extra_rules": True}), ("ni", {"shadow_note_impl_goals": True}),
            ("lr", {"shadow_label_replace": True}), ("cl", {"class_links": True}),
            ("all", {"shadow_extra_rules": True, "shadow_note_impl_goals": True, "shadow_label_replace": True,
                     "class_links": True})]
S1B_FEAT = {"off": "S1", "xr": "R-01/R-11", "ni": "R-12", "lr": "P-03", "cl": "P-01", "all": "S1-bundle"}


def expect_rows():
    # only id columns are kept (note id, sentence index, rule id, status); text columns are dropped at once
    rdr = csv.DictReader(io.StringIO(txt(CLERK_EXPECT)), delimiter="\t")
    return [{"note": r["note"], "sent": r["sent"], "rule": r["rule"], "status": r["status"]} for r in rdr]


S1B_CHECK = {}


def h_s1b():
    R = js(S1B_READER)
    E = expect_rows()
    assert len(E) == 75
    for step, (arm, flags) in enumerate(S1B_ARMS):
        for run in ["A0", "A1", "r1", "r2", "r3"]:
            hits = {tuple(x) for x in R["runs"][run][arm]["rows"]}
            tot = 0
            for i, e in enumerate(E):
                o = (not e["rule"].startswith("GAP")) and (e["note"], e["rule"]) in hits
                tot += o
                row("s1-bundle-reader75", S1B_FEAT[arm], step, arm, "6dddd8e", fl(flags), "reader75",
                    f"{run}/row{i:02d}/{e['note']}/{e['sent']}", run, o, S1B_READER)
            S1B_CHECK[(run, arm)] = (tot, R["runs"][run][arm]["reader_of_75"])


# ---------------------------------------------------------------- 2. S2 exit check: design s12 tests, defaults vs s2_all
S2X = f"{EV}/t-2026-12-02-wmtm-s2-exit-check/obs"
S2X_BR = "hive/t-2026-12-02-wmtm-s2-exit-check"
S2ALL_SRC = f"git:{S2X_BR}:configs/s2_all.json"


def s2all_flags():
    d = js(S2ALL_SRC)
    return {k: v for k, v in d.items() if not k.startswith("_")}


def h_s12():
    for step, (ver, f, flags) in enumerate([("defaults", "s12_default.txt", {}),
                                             ("s2_all", "s12_s2all.txt", s2all_flags())]):
        src = f"{S2X}/{f}"
        for line in txt(src).splitlines():
            m = re.match(r"(PASSED|FAILED|XFAIL|XPASS|SKIPPED)\s+(\S+)", line)
            if not m or m.group(1) == "SKIPPED":
                continue
            row("s12-s2all", "S2", step, ver, "7ca6109", fl(flags), "design_s12", m.group(2), "",
                m.group(1) in ("PASSED", "XPASS"), src)


# ---------------------------------------------------------------- 3. prequery KB cache (answers identical to cache-off arm)
PQC = f"{EV}/t-2026-12-01-wmtm-prequery-cache/obs"


def parse_ab(src):
    out = {}
    for line in txt(src).splitlines():
        m = re.match(r"(off|on) (?:cycle=)?(\d+) (?:status=)?(\S+) .*qsha[ =]([0-9a-f]+)", line)
        if m:
            out[(m.group(1), int(m.group(2)))] = (m.group(3), m.group(4)[:8])
    return out


def h_pqc():
    A1 = f"{PQC}/ab_live_1856Z.txt"
    A1b = f"{PQC}/ab_live_c22131.txt"
    A2 = f"{PQC}/ab_live2_1922Z.txt"
    a2 = parse_ab(A2)
    for (arm, cyc), (st, q) in sorted(a2.items()):
        if arm == "off":
            row("pqc-kbcache-answers", "S1-prequery", 0, "off", "b672e97", "", "live_specs", f"c{cyc}", "",
                st == "ok", A2)
    for src in (A1, A1b):
        a = parse_ab(src)
        for (arm, cyc), (st, q) in sorted(a.items()):
            if arm == "on":
                off = a[("off", cyc)]
                row("pqc-kbcache-answers", "S1-prequery", 1, "kbcache_v1", "3b712ee", "shadow_kb_cache=True",
                    "live_specs", f"c{cyc}", "", st == "ok" and off[0] == "ok" and q == off[1], src)
    for (arm, cyc), (st, q) in sorted(a2.items()):
        if arm == "on":
            off = a2[("off", cyc)]
            row("pqc-kbcache-answers", "S1-prequery", 2, "kbcache_gcfix", "b672e97", "shadow_kb_cache=True",
                "live_specs", f"c{cyc}", "", st == "ok" and off[0] == "ok" and q == off[1], A2)


# ---------------------------------------------------------------- 4. prequery note image (note-diff-v2)
PND = f"{EV}/t-2026-12-02-wmtm-prequery-note-diff-v2/obs"


def h_pnd():
    AB = f"{PND}/ab_summary.json"
    FX = f"{PND}/imgfix_summary.json"
    ab, fx = js(AB), js(FX)
    for g in ("s1_0", "s1_1"):
        for c in ab[g]["per_cycle"]:
            off = c["off"]
            cid = f"c{c['cycle']}"
            row("pq-note-image", "S1-prequery", 0, "off", "2aa5498", "", g, cid, "", off["status"] == "ok", AB)
            for step, arm, ver, flags in ((1, "cache", "kbcache", "shadow_kb_cache=True"),
                                          (2, "img", "note_image_v1",
                                           "shadow_kb_cache=True;shadow_kb_note_image=True")):
                a = c[arm]
                row("pq-note-image", "S1-prequery", step, ver, "2aa5498", flags, g, cid, "",
                    a["status"] == "ok" and a["qsha_strict"] == off["qsha_strict"], AB)
        for c in fx[g]["per_cycle"]:
            row("pq-note-image", "S1-prequery", 3, "note_image_prefixfix", "9b4bd2b",
                "shadow_kb_cache=True;shadow_kb_note_image=True", g, f"c{c['cycle']}", "",
                c["status"] == "ok" and bool(c["same_strict"]), FX)


# ---------------------------------------------------------------- 5. prequery stable order (arms A, B, D)
PSO = f"{EV}/t-2026-12-02-wmtm-prequery-stable-order/ab"
PSO_SKIP = {"shadow_dir", "runtime_dir"}


def pso_flags(s, arm):
    A = js(f"{PSO}/cfg/s{s}_A.json")
    X = js(f"{PSO}/cfg/s{s}_{arm}.json")
    return {k: X.get(k) for k in set(A) | set(X) if k not in PSO_SKIP and A.get(k) != X.get(k)}


def h_pso():
    AB = f"{PSO}/ab_summary.json"
    ab = js(AB)
    for s in ("0", "1"):
        for r in ab[s]["rows"]:
            A = r["A"]
            cid = f"c{r['cycle']}"
            row("pq-stable-order", "S1-prequery", 0, "A_off", "bb58987", "", f"s1_{s}", cid, "",
                A["status"] == "ok", AB)
            for step, arm, ver in ((1, "B", "B_stable_order"), (2, "D", "D_stable_order_images")):
                a = r[arm]
                row("pq-stable-order", "S1-prequery", step, ver, "bb58987", fl(pso_flags(s, arm)), f"s1_{s}", cid,
                    "", a["status"] == "ok" and a["qsha"] == A["qsha"] and a["strict"] == A["strict"], AB)


# ---------------------------------------------------------------- 6. writeback once (R1-R3 frozen states, 40 turns)
WBO = "reports/t-2026-12-01-wmtm-writeback-once"


def h_wbo():
    CO = f"{WBO}/compare.out"
    LT = f"{WBO}/lifetimes.out"
    co, lt = txt(CO), txt(LT)
    writes = {}
    for b in re.split(r"(?m)^== ", co)[1:]:
        rid = b.split(":", 1)[0]
        m = re.search(r"writes\s+base (\d+) of \d+ ids.*?\| branch (\d+) of", b)
        writes[rid] = (int(m.group(1)), int(m.group(2)), "other outputs identical" in b)
    for b in re.split(r"(?m)^== ", lt)[1:]:
        rid = b.split(":", 1)[0]
        twice = int(re.search(r"ids written twice: (\d+)", b).group(1))
        same_turn = int(re.search(r"same-turn repeats: (\d+)", b).group(1))
        recreated = len(re.findall(r"re-created \(new lifetime\) at turn", b))
        base_w, br_w, ident = writes[rid]
        # base: same eviction/recall sequence (other outputs identical), so base writes beyond the branch's
        # once-per-lifetime writes are repeats inside one lifetime -> fail
        row("writeback-once", "writeback", 0, "base", "9ae53b4", "", "frozen_states", rid, rid,
            ident and base_w <= br_w, CO)
        row("writeback-once", "writeback", 1, "writeback_once", "8b080cb", "", "frozen_states", rid, rid,
            same_turn == 0 and recreated == twice, LT)


# ---------------------------------------------------------------- 7. snapshot note guard (offline rebuild of stored specs)
SNG = f"{EV}/t-2026-12-05-wmtm-snapshot-note-guard"


def h_sng():
    for step, ver, commit, files in ((0, "base", "318cc89", ("replay_base.json", "replay_live_base.json")),
                                     (1, "note_guard", "b52837e", ("replay_guard.json", "replay_live_guard.json"))):
        for f in files:
            src = f"{SNG}/{f}"
            for r in js(src):
                if r["cycle"] == 23652:  # already-built spec without raw_items: not replayable (report excludes it)
                    continue
                row("snapshot-note-guard", "S1-snapshot", step, ver, commit, "", "stored_specs", f"c{r['cycle']}",
                    "", r["status"] == "ok", src)


# ---------------------------------------------------------------- 8. improvise-validate filters, P-02 rows (of 33)
IMV = "reports/t-2026-12-06-wmtm-improvise-validate/data/filters"
IMV_F = ["F0_none", "F1_all", "F2_faithful_only", "F2b_drop_judged_bad", "F3_allow_time_partwhole_portion",
         "F4_rule_read_templates", "F5_discount_all"]


def p02_universe():
    return sum(1 for e in expect_rows() if e["status"] in ("premise_not_parsed", "premise_loaded_not_derived"))


def h_imv():
    N = p02_universe()
    for step, f in enumerate(IMV_F):
        src = f"{IMV}/{f}.json"
        d = js(src)
        flags = "" if step == 0 else f"improvise_filter={f}"
        for run in ("r1", "r2", "r3"):
            hit = set(d["runs"][run]["p02_rows"])
            assert max(hit, default=0) < N
            for i in range(N):
                row("improvise-filter-p02", "P-02/improvise", step, f, "bfb46b5", flags, "p02_rows", f"p02:{i}", run,
                    i in hit, src)


# ================================================================ histories JSON
def dec(code, src="", groups=None, named=None):
    return {"code": code, "scope_groups": groups or [], "named_cases": named or [], "source": src}


def versions_from_rows(h, meta):
    seen = {}
    for r in ROWS:
        if r["history"] == h and r["step"] not in seen:
            seen[r["step"]] = r
    out = []
    for st in sorted(seen):
        r = seen[st]
        m = meta.get(st, {})
        out.append({"step": st, "version": r["version"], "commit": r["commit"], "commit_date_iso": cdate(r["commit"]),
                    "result_date_iso": m.get("result_date", ""), "flags": r["flags"],
                    "declared": m.get("declared", dec("none")), "granularity": "per_case"})
    return out


def case_set(h, code):
    rs = [r for r in ROWS if r["history"] == h]
    cases = {(r["case_group"], r["case_id"], r["conversation"]) for r in rs}
    convs = {r["conversation"] for r in rs if r["conversation"]}
    return {"code": code, "n_cases": len(cases), "n_conversations": len(convs)}


def histories():
    S1B_RD = adate(S1B, "reports/t-2026-11-24-wmtm-s1-shadow-bundle/reader.json")
    S2X_RD = adate("main", "reports/t-2026-12-02-wmtm-s2-exit-check/REPORT.md")
    PQC_RD = adate("main", "reports/t-2026-12-01-wmtm-prequery-cache/evidence/ab_live_1856Z.txt")
    PQC_RD2 = adate("main", "reports/t-2026-12-01-wmtm-prequery-cache/evidence/ab_live2_1922Z.txt")
    PND_RD = adate("main", "reports/t-2026-12-02-wmtm-prequery-note-diff-v2/REPORT.md")
    WBO_RD = adate("main", f"{WBO}/compare.out")
    WBO_LT = adate("main", f"{WBO}/lifetimes.out")
    SNG_RD = adate("main", "reports/t-2026-12-05-wmtm-snapshot-note-guard/REPORT.md")
    IMV_RD = adate("main", f"{IMV}/F0_none.json")
    ORDER_SO = f"{EV}/t-2026-12-02-wmtm-prequery-stable-order/REPORT.md (task restated in Summary)"
    H = []
    H.append({
        "history": "s1-bundle-reader75", "feature": "S1 (R-01/R-11, R-12, P-03, P-01)",
        "task_ids": ["t-2026-11-24-wmtm-s1-shadow-bundle"],
        "outcome_measure": "reader_of_75 (strict Clerk A/B reader pass: non-GAP (note, rule) pair present among "
                           "proved goals); per-case rows = 75 reader_expect rows x 5 frozen parse runs",
        "case_set": case_set("s1-bundle-reader75", "clerk-ab-reader75 x parse runs A0,A1,r1,r2,r3"),
        "versions": versions_from_rows("s1-bundle-reader75", {
            0: {"result_date": S1B_RD},
            1: {"result_date": S1B_RD, "declared": dec("improves", "reports/t-2026-11-17-wmtm-extra-rules-v2/REPORT.md",
                                                       ["reader75"])},
            2: {"result_date": S1B_RD},
            3: {"result_date": S1B_RD},
            4: {"result_date": S1B_RD, "declared": dec("no_change", "reports/t-2026-11-24-wmtm-p01-class-links/REPORT.md",
                                                       ["reader75"])},
            5: {"result_date": S1B_RD}}),
        "contract": None, "rerun": None,
        "notes_code": "all arms one commit 6dddd8e (flags differ); off spec byte-identical to base fd48815 "
                      "(basecheck); xr prior claim used the sentence upper-bound method, not strict; count rule "
                      "(new W=0) is the other acceptance, not per-case; reader_expect.tsv read for id columns only; "
                      "per-row sum vs reader_of_75: " + (
                          "ok" if all(a == b for a, b in S1B_CHECK.values()) else "MISMATCH " + json.dumps(
                              {f"{k[0]}/{k[1]}": v for k, v in S1B_CHECK.items() if v[0] != v[1]}))})
    H.append({
        "history": "s12-s2all", "feature": "S2 (M-02,M-03/M-11,M-04/E-07,M-05,M-06,M-07,M-09,M-12)",
        "task_ids": ["t-2026-12-02-wmtm-s2-exit-check"],
        "outcome_measure": "pytest status of tests/test_design_s12_gapcheck.py (PASSED/XPASS=1, FAILED/XFAIL=0, "
                           "SKIPPED dropped)",
        "case_set": case_set("s12-s2all", "design-s12-gapcheck tests"),
        "versions": versions_from_rows("s12-s2all", {0: {"result_date": S2X_RD}, 1: {"result_date": S2X_RD}}),
        "contract": None, "rerun": None,
        "notes_code": "both arms at branch 7ca6109 (main 6564c90 + local merges m06/m12); s2_all flags from "
                      "configs/s2_all.json; single/pair-flag bisect arms on the 4 failing tests (obs/bisect_*.txt) "
                      "not included; s2-interactions fix (e879acd) reported only as totals on a changed test file, "
                      "not added as a step"})
    H.append({
        "history": "pqc-kbcache-answers", "feature": "S1-prequery (shadow_kb_cache)",
        "task_ids": ["t-2026-12-01-wmtm-prequery-cache", "t-2026-12-02-wmtm-prequery-cache-v2"],
        "outcome_measure": "answers identical to the same run's cache-off arm (qsha, status ok); the report's "
                           "headline target prequery_s<=12 is a latency goal, met by 0 runs in every arm",
        "case_set": case_set("pqc-kbcache-answers", "captured live specs c22128-c22133"),
        "versions": versions_from_rows("pqc-kbcache-answers", {
            0: {"result_date": PQC_RD2}, 1: {"result_date": PQC_RD}, 2: {"result_date": PQC_RD2}}),
        "contract": None, "rerun": None,
        "notes_code": "step0 rows are the reference arm (outcome = status ok); step1 ran 4 specs, step2 5 specs; "
                      "ab_live2 ran before commit b672e97 was recorded (working tree); v2 task added no run"})
    H.append({
        "history": "pq-note-image", "feature": "S1-prequery (shadow_kb_note_image)",
        "task_ids": ["t-2026-12-02-wmtm-prequery-note-diff-v2"],
        "outcome_measure": "identical_strict: qsha_strict (proof strings and STV) equal to the off arm, status ok",
        "case_set": case_set("pq-note-image", "24 captured live cycles x S1 off/on"),
        "versions": versions_from_rows("pq-note-image", {
            0: {"result_date": PND_RD},
            1: {"result_date": PND_RD, "declared": dec("no_change", "e1eac44", ["s1_0", "s1_1"])},
            2: {"result_date": PND_RD},
            3: {"result_date": PND_RD, "declared": dec("restores", "9b4bd2b", ["s1_1"],
                                                       ["c22129", "c22131", "c22134", "c22141"])}}),
        "contract": None, "rerun": None,
        "notes_code": "v1 mismatches only at S1=1 on image-hit cycles (one goal STV); fix commit written after v1 "
                      "result, before the fix run; step0 reference arm"})
    H.append({
        "history": "pq-stable-order", "feature": "S1-prequery (shadow_note_stable_order, note image fracs)",
        "task_ids": ["t-2026-12-02-wmtm-prequery-stable-order"],
        "outcome_measure": "answers identical to arm A (qsha and strict proof hash), status ok",
        "case_set": case_set("pq-stable-order", "21 captured live cycles x S1 off/on"),
        "versions": versions_from_rows("pq-stable-order", {
            0: {}, 1: {"declared": dec("no_change", ORDER_SO, ["s1_0", "s1_1"])},
            2: {"declared": dec("no_change", ORDER_SO, ["s1_0", "s1_1"])}}),
        "contract": None, "rerun": None,
        "notes_code": "no result file on any branch (result_date empty); arm C configured, not run; D c22128 S1=1 "
                      "canary timeout under load (outcome 0); solo rerun ab/rerun_s1D_c22128 rc=0 not merged into rows"})
    H.append({
        "history": "writeback-once", "feature": "writeback (active_writeback, written-set persistence)",
        "task_ids": ["t-2026-12-01-wmtm-writeback-once"],
        "outcome_measure": "each id written at most once per item lifetime over the 40-turn replay (branch: "
                           "lifetimes.out per state; base: inferred from compare.out write counts)",
        "case_set": case_set("writeback-once", "frozen states R1-R3"),
        "versions": versions_from_rows("writeback-once", {
            0: {"result_date": WBO_RD},
            1: {"result_date": WBO_LT, "declared": dec(
                "improves", "order (restated in reports/t-2026-12-01-wmtm-writeback-once/REPORT.md Summary)",
                ["frozen_states"])}}),
        "contract": None, "rerun": None,
        "notes_code": "base fail inferred: other outputs identical so lifetimes equal, base writes > branch writes; "
                      "replay driver tools/m03_replay.py from be2a272"})
    H.append({
        "history": "snapshot-note-guard", "feature": "S1-snapshot (master_loader per-note guard)",
        "task_ids": ["t-2026-12-05-wmtm-snapshot-note-guard", "t-2026-12-06-wmtm-guard-mh-stepb-v2"],
        "outcome_measure": "status == ok of build_snapshot on the stored spec",
        "case_set": case_set("snapshot-note-guard", "stored addfail specs + live c23943"),
        "versions": versions_from_rows("snapshot-note-guard", {
            0: {"result_date": SNG_RD},
            1: {"result_date": SNG_RD, "declared": dec(
                "touches_named", "reports/t-2026-12-03-wmtm-s1-step2-budget/REPORT.md (56088d5/1cba2ef)",
                ["stored_specs"], ["c23788", "c23792", "c23805", "c23820", "c23834"])}}),
        "contract": None, "rerun": None,
        "notes_code": "c23652 excluded (not replayable, both fail); c23786 and c23943 also flip but were not named "
                      "before; 25 clean specs sha-identical; guard-mh-stepb-v2 replay_step1 files are byte-identical "
                      "copies of replay_live_* here"})
    H.append({
        "history": "improvise-filter-p02", "feature": "P-02/improvise (filters on improvised instances)",
        "task_ids": ["t-2026-12-06-wmtm-improvise-validate"],
        "outcome_measure": "p02_rows: P-02 premise row present (of 33) per frozen improvise parse run",
        "case_set": case_set("improvise-filter-p02", "P-02 rows x improvise runs r1-r3"),
        "versions": versions_from_rows("improvise-filter-p02", {i: {"result_date": IMV_RD} for i in range(7)}),
        "contract": None, "rerun": None,
        "notes_code": "report headline measure is admitted correct count (admitted_CWUQ, not k-of-n); filters are "
                      "spec-level atom drops on arm C of t-2026-12-04-wmtm-manhin-ea005032, worker at bfb46b5; "
                      "F0 = arm C replicate; step order = label order (all built in one task)"})
    return H


EXCLUDED = [
    {"task_id": "t-2026-11-24-wmtm-s5-ops", "reason": "ops_check_no_versions"},
    {"task_id": "t-2026-11-26-wmtm-s1-switch", "reason": "live_path_switch"},
    {"task_id": "t-2026-11-30-wmtm-s1-switch-retry", "reason": "live_path_switch"},
    {"task_id": "t-2026-12-03-wmtm-s1-step2-budget", "reason": "live_path_switch"},
    {"task_id": "t-2026-12-02-wmtm-s2-exit-check#store-replay", "reason": "no_binary_case_outcome"},
    {"task_id": "t-2026-12-02-wmtm-s2-interactions", "reason": "no_binary_case_outcome; s12_fix_totals_only_changed_test_file"},
    {"task_id": "t-2026-12-03-wmtm-s2-reasoner-replay", "reason": "no_binary_case_outcome (spot-check better/same/worse)"},
    {"task_id": "t-2026-12-02-wmtm-prequery-cache-v2", "reason": "no_new_run (carry-over; listed in pqc-kbcache-answers)"},
    {"task_id": "t-2026-12-01-wmtm-writeback-live-off", "reason": "live_path_switch"},
    {"task_id": "t-2026-12-01-wmtm-writeback-live-off-v2", "reason": "live_path_switch"},
    {"task_id": "t-2026-12-06-wmtm-guard-mh-stepb-v2", "reason": "live_path_switch; replay_step1 duplicate_of_snapshot_note_guard"},
    {"task_id": "t-2026-12-09-wmtm-guard-mh-stepb-v2-rebase", "reason": "no_replay (rebase, pytest only)"},
    {"task_id": "t-2026-12-09-wmtm-derived-grace", "reason": "no_binary_case_outcome (arms base/U/G/G25/GU25 descriptive)"},
    {"task_id": "t-2026-12-10-wmtm-derived-crossnote", "reason": "no_binary_case_outcome"},
    {"task_id": "t-2026-12-09-wmtm-improvise-shadow", "reason": "no_shared_case_outcome (judged shadow arm only)"},
]


def main():
    for f in (h_s1b, h_s12, h_pqc, h_pnd, h_pso, h_wbo, h_sng, h_imv):
        f()
    if "--json" in sys.argv[2:]:
        print(json.dumps({"histories": histories(), "excluded": EXCLUDED}, indent=1))
        return
    w = csv.DictWriter(sys.stdout, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in ROWS:
        w.writerow(r)


if __name__ == "__main__":
    main()
