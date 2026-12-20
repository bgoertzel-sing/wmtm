#!/usr/bin/env python3
"""Known-answer checks of watch.py (WP10) that need no swipl and no agent.  python3 tests/test_watch.py"""
import calendar, json, os, subprocess, sys, tempfile, time
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, D)
import watch as w
def ep(s): return calendar.timegm(time.strptime(s, '%Y%m%dT%H%M%S'))
t = ep('20261215T060000')
# 1. _fresh: a note written 1 h before counts, one 25 h before or in the future does not
assert w._fresh(['ep-note-20261215T050000Z'], t)
assert not w._fresh(['ep-note-20261214T050000Z'], t) and not w._fresh(['ep-note-20261215T070000Z'], t) and not w._fresh(['fact-x'], t)
# 2. the skills on known blocks
S = w.SKILLS; b, o = w.Block(['a', 'b'], ''), w.Block(['a', 'b'], '')
assert S['some-shown'](b, o, t) and not S['some-shown'](w.Block([], ''), o, t)
assert S['same-block'](w.Block(['b', 'a'], ''), o, t) and not S['same-block'](w.Block(['a'], ''), o, t)
assert S['top-kept'](w.Block(['b', 'a'], ''), o, t) and not S['top-kept'](w.Block(['b'], ''), o, t) and S['top-kept'](b, w.Block([], ''), t)
# 3. no-outdated: a corrected statement in the shown text is caught, its absence is not
w.OUTDATED[:] = ['the meeting is on tuesday at noon']
w._norm = lambda x: x.lower().strip(' .~')
assert not S['no-outdated'](w.Block(['a'], 'Note: The meeting is on Tuesday at noon.'), o, t)
assert S['no-outdated'](w.Block(['a'], 'Note: the meeting moved to friday'), o, t)
w.OUTDATED[:] = []
# 4. msgs: newest n before the switch, first m after it
with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as f:
    for i in range(5): f.write(json.dumps(dict(ts=f'2026-12-15T0{i}:00:00', text=str(i))) + '\n')
assert [m['text'] for m in w.msgs(f.name, 2, True)] == ['3', '4'] and [m['text'] for m in w.msgs(f.name, 2, False)] == ['0', '1']
# 5. refuse_live: the live folder and a folder without state are refused, a copy is accepted
def refused(p):
    try: w.refuse_live(p); return False
    except SystemExit: return True
d = tempfile.mkdtemp(); assert refused(d)
for x in ('_wmtm_state.json', '_wmtm_flags.json'): open(os.path.join(d, x), 'w').write('{}')
assert not refused(d)
live = tempfile.mkdtemp() + w.LIVE[0]; os.makedirs(live)
for x in ('_wmtm_state.json', '_wmtm_flags.json'): open(os.path.join(live, x), 'w').write('{}')
assert refused(live)
# 6. the CLI refuses a live copy before it opens anything else
r = subprocess.run([sys.executable, os.path.join(D, 'watch.py'), 'settle', '/nonexistent', live, '/nonexistent', '/nonexistent', '/nonexistent', '--name', 'x'], capture_output=True, text=True)
assert r.returncode != 0 and 'refused' in r.stderr, r.stderr
# 7. the order's labelled skills (in-view, some-needed): cases per needed note / per message with needed notes
L = w.LABELLED; b = w.Block(['a', 'b'], '')
assert L['in-view'](b, ['a', 'c']) == [True, False] and L['in-view'](b, []) == []
assert L['some-needed'](b, ['c', 'b']) == [True] and L['some-needed'](b, ['c']) == [False] and L['some-needed'](b, []) == []
g = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'needed': [['x'], [], ['y', 'z']]}, g); g.close()
assert w.needed(g.name, [0, 2]) == [['x'], ['y', 'z']] and w.needed(None, [0]) is None
assert w.msg_idx(f.name, 2, True) == [3, 4] and w.msg_idx(f.name, 2, False) == [0, 1]
print('watch: 7 checks passed')

# labelled skills (order Do 1, rule-A baseline): cases per (message, needed note) and per message with needed notes
L = w.LABELLED
assert L['in-view'](w.Block(['a', 'b'], ''), ['a', 'c']) == [True, False]
assert L['in-view'](w.Block(['a'], ''), []) == []
assert L['some-needed'](w.Block(['a'], ''), ['c', 'a']) == [True] and L['some-needed'](w.Block(['a'], ''), ['c']) == [False]
assert L['some-needed'](w.Block(['a'], ''), []) == []
f2 = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'needed': [['a'], [], ['b', 'c']]}, f2); f2.close()
assert w.needed(f2.name, [0, 2]) == [['a'], ['b', 'c']] and w.needed(None, [0]) is None
f3 = tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False); f3.write('\n'.join(json.dumps({'ts': str(i), 'text': str(i)}) for i in range(5)) + '\n'); f3.close()
assert w.msg_idx(f3.name, 2, True) == [3, 4] and w.msg_idx(f3.name, 2, False) == [0, 1] and w.msg_idx(f3.name, 9, False) == [0, 1, 2, 3, 4]
print('labelled skills OK')
