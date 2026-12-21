# Chained replay from s-20261124: one pass over the gap; at each switch time snapshot the
# state folder and swap to the flags in force until the next switch. Prints counts/timings only.
import sys, time, json, os, shutil
H='/home/openclaw/research-agent/projects/omegaclaw/wp10/wt/selfpln/harness'; sys.path.insert(0,H)
from selfpln_wmtm import real
R='/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port'
repo, stretch, out = sys.argv[1], sys.argv[2], sys.argv[3]
limit = int(sys.argv[4]) if len(sys.argv) > 4 else None
# (name, switch time UTC, flags in force from this switch until the next one)
SW = [('s1','2026-12-01T03:12:06', R+'/repos/memory/_wmtm_flags.json.pre-mh-ea005032-20261206T034713Z'),
      ('mh','2026-12-06T03:47:13', R+'/repos/memory/_wmtm_flags.json.pre-stepb-20261206T100205Z'),
      ('stepB1','2026-12-06T10:02:05', R+'/repos/memory/_wmtm_flags.json.pre-stepb-20261206T204149Z'),
      ('stepB2','2026-12-06T20:41:49', '/home/openclaw/research-agent/projects/omegaclaw/e07v3-live/livecopy/memory/_wmtm_flags.json'),
      ('e07v3','2026-12-15T06:08:27', None)]
if os.environ.get('TEST_SWITCH'):   # pilot: fake one boundary at gap index k
    k = int(os.environ['TEST_SWITCH'])
real.setup(repo); c = real.conversation_real(stretch); a = real.RealAgent(c)
gap = c['gap'][:limit]
sw = [(n, real._epoch(t), f) for n, t, f in SW]
if os.environ.get('TEST_SWITCH'): sw = [('test', gap[k]['t'], SW[0][2])]
os.makedirs(out, exist_ok=True); prog = open(out + '/progress.log', 'a')
def snap(name, flagsrc):
    a.mem.save(); d = out + '/snap_' + name
    shutil.copytree(a.folder, d, dirs_exist_ok=True)
    print(json.dumps({'snap': name, 'i': i, 'store': len(a.store()), 'at': time.strftime('%H:%M:%S')}), file=prog, flush=True)
    if flagsrc:
        a.base_flags = dict(json.load(open(flagsrc)), **real.OVERRIDES, parse_budget_dir=a.folder + '/_parse_budget')
        a.set_flags({})
t0 = time.perf_counter(); j = 0; i = 0
for i, g in enumerate(gap):
    while j < len(sw) and g['t'] >= sw[j][1]: snap(sw[j][0], sw[j][2]); j += 1
    s = time.perf_counter(); a._step(g['q'], g['t'])
    if i % 25 == 0: print(json.dumps({'i': i, 'n': len(gap), 'step_s': round(time.perf_counter()-s, 2), 'elapsed_s': round(time.perf_counter()-t0), 'store': len(a.store())}), file=prog, flush=True)
i = len(gap)
while j < len(sw): snap(sw[j][0], sw[j][2]); j += 1
print(json.dumps({'done': len(gap), 'total_s': round(time.perf_counter()-t0, 1)}), file=prog, flush=True)
a.close()
