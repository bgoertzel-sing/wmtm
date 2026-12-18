#!/usr/bin/env python3
"""WP4: build the one table of WMTM's past replays, and the curated list of histories for Experiment 3.

    python3 experiments/wp4/build_table.py WMTM RERUN_DIR results/wp4

WMTM       a checkout of wmtm (any commit that has the reports/ and experiments/ folders; other branches are read with
           git show, /srv/hive-evidence directly)
RERUN_DIR  outputs of the two reruns (see rerun_identity.py and results/wp4/README.md)
Writes results/wp4/replays.csv (one line per version and case, or per version with totals, marked) and
results/wp4/histories.json (the inventory of results/wp4/inventory/*.json with results/wp4/curation.json applied).
"""
import csv, hashlib, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = ('e07', 'recall', 'parse', 'mem', 'goal', 'switch')
COLS = 'history,feature,step,version,commit,flags,case_group,case_id,conversation,outcome,k,n,granularity,source,source_sha256'.split(',')
RERUN = {'m05-flagoff-synthetic-200', 'm09-flagoff-recall-identity'}
HASH_IDS = {'m03-write-once'}                     # item ids of the live store; some are built from words: hashed
SAFE = re.compile(r'[A-Za-z0-9_.:/|\[\]=+-]+')


def rows_of(cmd):
    out = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout.decode()
    return list(csv.DictReader(io.StringIO(out)))


def main(wmtm, rerun_dir, out):
    rows = []
    for g in GROUPS:
        rows += rows_of([sys.executable, os.path.join(HERE, 'extract', f'extract_{g}.py'), wmtm])
    rows = [r for r in rows if r['history'] not in RERUN] + [dict(r, granularity='per_case_rerun') for r in rows_of([sys.executable, os.path.join(HERE, 'rerun_identity.py'), rerun_dir])]
    totals = [r for r in rows_of([sys.executable, os.path.join(HERE, 'extract', 'extract_mem.py'), wmtm]) if r['history'] in RERUN]
    rows += [dict(r, granularity='totals_only_superseded_by_rerun') for r in totals]          # kept, marked
    for r in rows:
        if r['history'] in HASH_IDS: r['case_id'] = 'id-' + hashlib.sha256(r['case_id'].encode()).hexdigest()[:12]
        for k in ('case_id', 'conversation', 'version', 'case_group'):
            assert not r[k] or SAFE.fullmatch(r[k]), (r['history'], k)
    rows.sort(key=lambda r: (r['history'], int(r['step']), r['version'], r['case_group'], r['case_id']))
    with open(os.path.join(out, 'replays.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, COLS, lineterminator='\n'); w.writeheader(); w.writerows(rows)

    with open(os.path.join(out, 'curation.json')) as f: C = json.load(f)
    H = []
    for g in GROUPS:
        with open(os.path.join(out, 'inventory', f'histories_{g}.json')) as f: x = json.load(f)
        H += [dict(h, group=g) for h in (x['histories'] if isinstance(x, dict) else x)]
    have = {(r['history'], r['version']) for r in rows if r['granularity'].startswith('per_case')}
    P = C['parents']
    for h in H:
        name = h['history']; h['in_experiment3'] = name not in C['exclude_histories']
        if not h['in_experiment3']: h['excluded_why'] = C['exclude_histories'][name]
        h['exclude_groups'] = sorted(C['exclude_groups'].get(name, {}))
        if name in C['contract'] and h.get('contract'): h['contract'] = dict(h['contract'], **C['contract'][name])
        seen, first = set(), None
        for v in sorted(h['versions'], key=lambda v: v['step']):
            v['declared_inventory'] = v['declared']
            if name in RERUN: v['granularity'] = 'per_case_rerun'
            why = C['exclude_versions'].get(name, {}).get(v['version'])
            base = (v.get('replicate_of') or v['version'].rsplit('.r', 1)[0]) if h['group'] == 'goal' else v['version']
            if why is None and v['step'] in seen: why = 'replicate of a version at the same step (rule 7: one item, one identifier)'
            if why is None and (name, v['version']) not in have: why = 'no per-case outcome kept'
            v['in_experiment3'] = why is None
            if why: v['excluded_why'] = why; continue
            seen.add(v['step'])
            d = C['declared'].get(name, {}).get(v['version'])
            if d: v['declared'] = dict(v['declared'], **{k: x for k, x in d.items() if k != 'why'}, curation=d['why'])
            if first is None: first = prev = v['version']; v['parent'] = None; continue
            v['parent'] = P.get(name, {}).get(v['version'])
            if not v['parent'] and name in P['_settings']: v['parent'] = first
            if not v['parent'] and h['group'] == 'goal': v['parent'] = P['_goal'].get(base)
            if not v.get('parent'): v['parent'] = prev
            prev = v['version']
            continue
        # parents named by their base name (goal histories) are resolved to the kept replicate
        kept = {v['version'] for v in h['versions'] if v['in_experiment3']}
        for v in h['versions']:
            p = v.get('parent')
            if p and p not in kept:
                cand = [k for k in kept if k.rsplit('.r', 1)[0] == p]
                v['parent'] = cand[0] if cand else None
                if not cand: v['in_experiment3'], v['excluded_why'] = False, 'the version it was made from has no kept outcome'
    with open(os.path.join(out, 'histories.json'), 'w') as f: json.dump(H, f, indent=1, sort_keys=True); f.write('\n')
    print(f'{len(rows)} lines, {len({r["history"] for r in rows})} histories, {len({(r["history"], r["version"]) for r in rows})} versions')


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:4])
