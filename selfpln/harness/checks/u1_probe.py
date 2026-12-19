#!/usr/bin/env python3
"""U1: 8-word probes of every frozen message/reply and every note string against all lines added in BASE..HEAD.
Prints counts only (never the text).   python3 checks/u1_probe.py FREEZE_DIR BASE"""
import glob, json, re, subprocess, sys
F, base = sys.argv[1], sys.argv[2]
W = lambda s: re.findall(r"\w+", s.lower())
add = ' '.join(' '.join(W(l[1:])) for l in subprocess.run(['git', 'diff', base + '..HEAD', '--', '.'], capture_output=True, text=True).stdout.splitlines() if l.startswith('+') and not l.startswith('+++'))
texts = []
def walk(o):
    if isinstance(o, str): texts.append(o)
    elif isinstance(o, dict): [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
for p in glob.glob(F + '/s-*/messages.jsonl') + glob.glob(F + '/s-*/replies.jsonl'):
    for l in open(p, errors='replace'):
        try: walk(json.loads(l))
        except Exception: pass
probes = set()
for t in texts:
    w = W(t)
    for i in range(0, max(len(w) - 7, 0), 8): probes.add(' '.join(w[i:i + 8]))
hits = sum(1 for p in probes if p in add)
print(f'texts {len(texts)} probes {len(probes)} added_words {len(add.split())} hits {hits}')
