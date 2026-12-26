# unitcheck.py LOG: refuses a read log with no reads, more than 60 items held, or any non-finite number (log and sti file).
import json, math, sys
def nums(v):
    if isinstance(v, dict): v = v.values()
    if isinstance(v, (list, type({}.values()))):
        for x in v: yield from nums(x)
    elif isinstance(v, float): yield v
f = sys.argv[1]; d = json.load(open(f)); s = json.load(open(f + '.sti.json'))
assert d['reads'], 'no reads'
m = max(x['n_items'] for x in d['reads']); assert m <= 60, f'{m} items held'
assert all(math.isfinite(v) for z in (d, s) for v in nums(z)), 'non-finite value'
print('check ok: reads', len(d['reads']), 'max items', m, 'max sti', s.get('max_sti'))
