#!/usr/bin/env python3
"""t-2026-12-06-wmtm-improvise-validate: result tables (ids, hashes, counts only; no note text) -> tables.json, TABLES.md.
Usage: tables.py OUT"""
import sys, json, re, runpy, io, contextlib, hashlib, collections, csv
OUT = sys.argv[1]; EV = "/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032"; W = "/home/openclaw/research-agent/projects/omegaclaw/mh5/wmtm-wt"
J = lambda p: json.load(open(p)); sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
I, L, PU, S, P2S = J(OUT + "/instances.json"), J(OUT + "/labels.json"), J(OUT + "/proof_use.json"), J(OUT + "/sample.json"), J(OUT + "/p02_src.json")
RR = J(OUT + "/rule_reads.json"); TR = set(RR["templates_read"])
RUNS = ("r1", "r2", "r3")
def admitted(label):
    res = {}
    for run in RUNS:
        D = f"{OUT}/filt/{label}/{run}"
        sys.argv = ["score_ab.py", EV, W, f"C_{run}={D}"]
        with contextlib.redirect_stdout(io.StringIO()):
            G = runpy.run_path(EV + "/tools/score_ab.py", run_name="__main__")
        res[run] = {sha(g)[:12]: G["verdict"](g, G["gr"].get(g, "?")) for g in G["ag"]}
    return res
F = {}
import os
for lab in sorted(os.listdir(OUT + "/filt")):
    if os.path.exists(f"{OUT}/filt/{lab}/result.json"): F[lab] = J(f"{OUT}/filt/{lab}/result.json")
A2 = admitted("F2_faithful_only")
md = []; T = {}
def row(*c): md.append("| " + " | ".join(str(x) for x in c) + " |")
def lab(s): return L[s]["final"] if s in L else "unjudged"
# T1 / T2 / T3
for pop, title in (("proof", "Proof instances (all improvised instances used in an admitted proof, C_r1-r3, deduplicated)"),
                   ("sample", "Random sample of 60 non-proof improvised instances"), ("p02_provider", "Improvised instances that give C's added P-02 rows their premise (not already above)")):
    md += ["", "### " + title, "", "| bid | sig12 | note | sent | template | atom heads | judge 1 | judge 2 | final | runs | rules fed |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = []
    for s, v in sorted(L.items(), key=lambda x: x[1]["bid"]):
        if v["population"] != pop: continue
        e = I[s]; rows.append(dict(bid=v["bid"], sig12=s[:12], note=e["doc"][-7:], sent=e["sent"], t=e["t"], heads=e["heads"], j1=v["j1"], j2=v["j2"], final=v["final"], runs=e["runs"], rules=sorted(set(e["proof_rules"]))))
        row(v["bid"], s[:12], e["doc"][-7:], e["sent"], e["t"], ",".join(e["heads"]) or "-", v["j1"], v["j2"], "**%s**" % v["final"], ",".join(e["runs"]), ",".join(sorted(set(e["proof_rules"]))) or "-")
    T[pop] = rows
    md.append("Totals: " + json.dumps(collections.Counter(r["final"] for r in rows)))
# T4 extra conclusions
md += ["", "### Extra correct conclusions (admitted, judged correct, proof uses an improvised instance)", "",
       "| run | goal sha12 | rule | improvised used (sig12: final label) | holds on faithful only (labels) | admitted and correct in the faithful-only re-run |", "|---|---|---|---|---|---|"]
T["extra"] = []
for run in RUNS:
    for x in PU[run]:
        if x["verdict"] != "C" or not x["improvised_used"]: continue
        st = all(lab(s) == "faithful" for s in x["improvised_used"]); ms = A2[run].get(x["goal_sha12"]) == "C"
        T["extra"].append(dict(run=run, goal=x["goal_sha12"], rule=x["rule"], used={s[:12]: lab(s) for s in x["improvised_used"]}, holds_static=st, holds_rerun=ms))
        row(run, x["goal_sha12"], x["rule"], "; ".join("%s: %s" % (s[:12], lab(s)) for s in x["improvised_used"]), "yes" if st else "**no**", "yes" if ms else "**no**")
c = collections.Counter((r["run"], r["holds_static"], r["holds_rerun"]) for r in T["extra"])
md.append("Per run (static yes / re-run yes of total): " + "; ".join("%s %d/%d of %d" % (run, sum(1 for r in T["extra"] if r["run"] == run and r["holds_static"]), sum(1 for r in T["extra"] if r["run"] == run and r["holds_rerun"]), sum(1 for r in T["extra"] if r["run"] == run)) for run in RUNS))
# T5 P-02 added rows
p2f = F["F2_faithful_only"]["runs"]
md += ["", "### P-02 rows C adds against A (premise predicate present among the note's atoms)", "",
       "| run | row | providers (non-improvised count; improvised sig12: label) | holds on faithful only (labels) | present in the faithful-only re-run |", "|---|---|---|---|---|"]
T["p02"] = []
for run in RUNS:
    for rk, prov in P2S[run].items():
        i = int(rk.split()[0]); ni = sum(1 for p in prov if p == "non-improvised"); imp = list(dict.fromkeys(p for p in prov if p != "non-improvised"))
        st = ni > 0 or any(lab(s) == "faithful" for s in imp); ms = i in p2f[run]["p02_rows"]
        T["p02"].append(dict(run=run, row=rk, non_improvised=ni, improvised={s[:12]: lab(s) for s in imp}, holds_static=st, holds_rerun=ms))
        row(run, rk, "%d; %s" % (ni, ", ".join("%s: %s" % (s[:12], lab(s)) for s in imp) or "-"), "yes" if st else "**no**", "yes" if ms else "**no**")
# T6 per head
md += ["", "### Per improvised head (instance template), all judged items (final label)", "", "| template | read by a seeded rule | proof F/TS/W | sample F/TS/W | P-02 providers F/TS/W | all F/TS/W |", "|---|---|---|---|---|---|"]
T["per_template"] = {}
ts = sorted({I[s]["t"] for s in L}, key=lambda t: -sum(1 for s in L if I[s]["t"] == t))
def fw(xs): c = collections.Counter(xs); return "%d/%d/%d" % (c["faithful"], c["too_strong"], c["wrong"])
for t in ts:
    by = {p: [L[s]["final"] for s in L if I[s]["t"] == t and L[s]["population"] == p] for p in ("proof", "sample", "p02_provider")}
    allx = [L[s]["final"] for s in L if I[s]["t"] == t]
    T["per_template"][t] = {p: fw(v) for p, v in by.items()} | {"all": fw(allx), "rule_read": t in TR}
    row(t, "yes" if t in TR else "no", fw(by["proof"]), fw(by["sample"]), fw(by["p02_provider"]), fw(allx))
md += ["", "### Per rule fed (proof instances only)", "", "| rule | F/TS/W |", "|---|---|"]
T["per_rule"] = {}
for r in sorted({r for s in L for r in I[s]["proof_rules"]}):
    xs = [L[s]["final"] for s in L if r in I[s]["proof_rules"]]; T["per_rule"][r] = fw(xs); row(r, fw(xs))
# T7 filters
md += ["", "### Filters measured on C_r1-r3 (admitted correct / wrong / unsupported per run; P-02 present of 33)", "",
       "| filter | improvised kept (r1/r2/r3) | correct r1/r2/r3 | correct range | wrong range | unsupported range | P-02 r1/r2/r3 | unjudged admitted |", "|---|---|---|---|---|---|---|---|"]
T["filters"] = {}
for labl, x in F.items():
    cw = [tuple(int(v) for v in x["runs"][r]["admitted_CWUQ"].split("/")) for r in RUNS]
    kept = [sum(len((I[s].get("iids_all") or {}).get(r, [])) for s in I) - x["runs"][r]["instances_dropped"] for r in RUNS] if not x.get("discount") else ["all (discounted)"] * 3
    rng = lambda k: "%d-%d" % (min(c[k] for c in cw), max(c[k] for c in cw))
    T["filters"][labl] = dict(correct=[c[0] for c in cw], wrong=[c[1] for c in cw], unsupported=[c[2] for c in cw], unjudged=[len(x["runs"][r]["unjudged"]) for r in RUNS], p02=[x["runs"][r]["p02"] for r in RUNS], kept=kept)
    row(labl, "/".join(map(str, kept)), "/".join(str(c[0]) for c in cw), rng(0), rng(1), rng(2), "/".join(str(x["runs"][r]["p02"]) for r in RUNS), "/".join(str(len(x["runs"][r]["unjudged"])) for r in RUNS))
md += ["| A (24e37182, sentence mode; prior task) | - | 22/22/21 | 21-22 | 1-1 | 0-0 | 1/1/1 | 0 |", "| B (ea005032 default; prior task) | - | 20/22/21 | 20-22 | 0-1 | 0-3 | 1/1/1 | 0 |"]
md += ["", "### What each filter keeps, on the judged items (final labels F/TS/W)", "", "| filter | proof kept | proof dropped | 60-sample kept | 60-sample dropped | P-02 providers kept | P-02 providers dropped |", "|---|---|---|---|---|---|---|"]
T["filter_keep"] = {}
for labl in F:
    if labl == "F0_none" or F[labl].get("discount"): continue
    dr = set(J(f"{OUT}/drop_{labl}.json"))
    cells = []
    for p in ("proof", "sample", "p02_provider"):
        k = [v["final"] for s_, v in L.items() if v["population"] == p and s_ not in dr]; d = [v["final"] for s_, v in L.items() if v["population"] == p and s_ in dr]
        cells += [fw(k), fw(d)]
    T["filter_keep"][labl] = cells; row(labl, *cells)
json.dump(T, open(OUT + "/tables.json", "w"), indent=1)
open(OUT + "/TABLES.md", "w").write("\n".join(md) + "\n")
print("\n".join(md[-12:]))
