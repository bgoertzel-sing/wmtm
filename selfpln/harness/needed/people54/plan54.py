"""Do 5: interval widths, labelling hours, judge cost for the 54-case set. Reads the private store for COUNTS only;
writes numbers only. Usage: python3 needed/people54/plan54.py results/needed/people54 <private_dir>"""
import sys, json, math, random
res, D = sys.argv[1], sys.argv[2]
c = [json.loads(l) for l in open(f"{D}/cases.jsonl")]
w = [len(x["message"].split()) + sum(len(n["text"].split()) for n in x["notes"]) for x in c]
ch = [len(x["message"]) + sum(len(n["text"]) for n in x["notes"]) for x in c]
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z*z/n; m = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return round(2*h, 3)
N = len(c); P = 25 * N
widths = {}
for p in (0.02, 0.05, 0.10, 0.20, 0.50):
    # pair-level Wilson (ignores clustering) and a case-clustered bootstrap with ICC 0.3 simulated
    rnd = random.Random(20261223); a = 0.3
    sims = []
    for _ in range(400):
        cp = [min(1, max(0, rnd.betavariate(p*(1-a)/a, (1-p)*(1-a)/a))) for _ in range(N)]
        y = [sum(rnd.random() < q for _ in range(25)) for q in cp]
        bs = sorted(sum(y[rnd.randrange(N)] for _ in range(N)) / P for _ in range(200))
        sims.append(bs[194] - bs[5])
    widths[str(p)] = dict(pairs_wilson=wilson(round(p*P), P), cases_needing_any_wilson=None,
                          clustered_boot_icc03=round(sorted(sims)[200], 3))
# share of messages that need >=1 note: binomial over 54 cases
case_any = {str(q): wilson(round(q*N), N) for q in (0.2, 0.5, 0.8)}
mean_w, med_w = sum(w)/N, sorted(w)[N//2]
# hours: same method as JUDGE40 (9-12 min for ~2700 words) scaled by words, plus 25 decisions x 4-8 s
lo = sum(x/300 + 25*4/60 for x in w)/60; hi = sum(x/200 + 25*8/60 for x in w)/60
tok_in = [x/3.6 + 450 for x in ch]   # ~3.6 chars/token + prompt overhead
cost = {f"think{t}k": round(sum(i*4e-6 + (300+1000*t)*20e-6 for i in tok_in), 2) for t in (1, 3)}
out = dict(cases=N, pairs=P, words_median=med_w, words_mean=round(mean_w), words_max=max(w), words_min=min(w),
           ci95_width_needed_rate=widths, ci95_width_share_cases_needing_any=case_any,
           ben_hours_low=round(lo, 1), ben_hours_high=round(hi, 1),
           judge_input_tokens_mean=round(sum(tok_in)/N), judge_cost_usd_54_calls=cost,
           note="hours: 200-300 wpm reading + 4-8 s per yes/no; viewer mechanics only were measured before, not human reading. Cost: $4/Mtok in, $20/Mtok out; no judge call made.")
json.dump(out, open(f"{res}/plan54.json", "w"), indent=1); print(json.dumps(out)[:1500])
