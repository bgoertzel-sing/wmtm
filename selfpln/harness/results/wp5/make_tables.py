# Turns summary_<tag>.json into markdown tables for REPORT.md (ProtomegaTron, WP5).
import json, sys
d = json.load(open(sys.argv[1])); P, per = d['pooled'], d['per']
K = ['coverage', 'cov_first', 'cov_last', 'accuracy', 'lost', 'caught', 'bad', 'wrong_decl_caught', 'wrong_decl_bad', 'takebacks_right', 'takebacks', 'used']
f = lambda v: 'nan' if v != v else (f'{v:.3f}' if abs(v) < 10 else f'{v:.0f}')
print('| method | ' + ' | '.join(K) + ' |'); print('|' + '---|' * (len(K) + 1))
for m, x in P.items(): print(f'| {m} | ' + ' | '.join(f'{f(x[k][0])} [{f(x[k][1])},{f(x[k][2])}]' for k in K) + ' |')
print('\nPer season (policy):\n\n| season | ' + ' | '.join(K) + ' |'); print('|' + '---|' * (len(K) + 1))
for key, x in per.items():
    m, s = key.split('|')
    if m == 'policy': print(f'| {s} | ' + ' | '.join(f(x[k]) for k in K) + ' |')
# Pass lines P1-P3 from PREREG.md (pooled means) and the "what counts against" checks.
pol, r3, ak = P['policy'], P['new record 50'], P['always keep']
p1 = pol['coverage'][0] >= 0.85
p2 = pol['cov_last'][0] >= pol['cov_first'][0] - 0.05
p3 = pol['accuracy'][0] >= r3['accuracy'][0] and pol['lost'][0] <= r3['lost'][0]
print(f"\nP1 coverage {pol['coverage'][0]:.3f} >= 0.85: {'PASS' if p1 else 'FAIL'}")
print(f"P2 last {pol['cov_last'][0]:.3f} vs first {pol['cov_first'][0]:.3f} (-0.05): {'PASS' if p2 else 'FAIL'}")
print(f"P3 acc {pol['accuracy'][0]:.3f} vs r3 {r3['accuracy'][0]:.3f}; lost {pol['lost'][0]:.3f} vs {r3['lost'][0]:.3f}: {'PASS' if p3 else 'FAIL'}")
print(f"ALL: {'PASS' if p1 and p2 and p3 else 'FAIL'}; vs always-keep acc {ak['accuracy'][0]:.3f} lost {ak['lost'][0]:.3f}")
wd_c = sum(per[k]['wrong_decl_caught'] for k in per if k.startswith('policy|')); wd_b = sum(per[k]['wrong_decl_bad'] for k in per if k.startswith('policy|'))
b_c = sum(per[k]['caught'] for k in per if k.startswith('policy|')); b_b = sum(per[k]['bad'] for k in per if k.startswith('policy|'))
print(f"bad with wrong declaration kept {wd_b-wd_c}/{wd_b}; bad without kept {(b_b-wd_b)-(b_c-wd_c)}/{b_b-wd_b}")
# What-counts-against checks (PREREG lines 62-64), stated explicitly.
r_wd = (wd_b-wd_c)/wd_b if wd_b else float('nan'); r_nd = ((b_b-wd_b)-(b_c-wd_c))/(b_b-wd_b) if b_b-wd_b else float('nan')
print(f"AGAINST policy acc < always-keep: {pol['accuracy'][0] < ak['accuracy'][0]}; kept-rate with decl {f(r_wd)} > without {f(r_nd)}: {r_wd > r_nd}")
