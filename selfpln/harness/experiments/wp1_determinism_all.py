#!/usr/bin/env python3
"""WP1 determinism check, per-turn state hashes (acceptance item 1).

    python3 experiments/wp1_determinism_all.py REPO FREEZE_DIR STRETCH OUT_DIR START_DIR

Builds the start state once (exact snapshot, or replay of gap_turns on a copy), keeps it in START_DIR/<stretch>
(note-derived, outside git), then runs two unchanged copies of it on the stretch's 120 messages and compares the
sha256 of every file in the copy (relative paths) after every turn, and the notes shown.  Writes OUT_DIR/<stretch>.json
with hashes and counts only.
"""
import hashlib, json, os, shutil, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import real


def state_hash(folder):
    h = hashlib.sha256()
    for d, _, files in sorted(os.walk(folder)):
        for f in sorted(files):
            if f.endswith('.lock'): continue
            p = os.path.join(d, f); h.update(os.path.relpath(p, folder).encode() + b'\0')
            with open(p, 'rb') as x: b = x.read()
            if f == '_wmtm_flags.json':                     # the copy's own folder path is not state
                d_ = json.loads(b); d_.pop('parse_budget_dir', None); b = json.dumps(d_, sort_keys=True).encode()
            h.update(b)
    return h.hexdigest()


def main(repo, freeze, name, out, start):
    real.setup(repo); c = real.conversation_real(os.path.join(freeze, name)); t0 = time.perf_counter()
    a = real.RealAgent(c); a.replay_gap(); tg = time.perf_counter() - t0
    a.mem.save(); dst = os.path.join(start, name)
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(a.folder, dst); h0 = state_hash(a.folder)
    runs = []
    for rep in range(2):
        b = a.copy(); hs, shown = [], []; t = time.perf_counter()
        for i in range(len(c['turns'])):
            s = b.turn(i); shown.append(hashlib.sha256(json.dumps(s).encode()).hexdigest()); hs.append(state_hash(b.folder))
        runs.append(dict(state=hs, shown=shown, s_per_turn=round((time.perf_counter() - t) / len(c['turns']), 2))); b.close()
    a.close()
    diff = [i for i in range(len(c['turns'])) if runs[0]['state'][i] != runs[1]['state'][i] or runs[0]['shown'][i] != runs[1]['shown'][i]]
    r = dict(stretch=name, gap_turns=len(c['gap']), gap_seconds=round(tg, 1), start_hash=h0, turns=len(c['turns']),
             identical_every_turn=not diff, differing_turns=diff, runs=runs)
    with open(os.path.join(out, name + '.json'), 'w') as f: json.dump(r, f, indent=1)
    print(name, 'gap', len(c['gap']), round(tg), 's identical', not diff, 'diff', diff[:10], flush=True)


if __name__ == '__main__': main(*sys.argv[1:6])
