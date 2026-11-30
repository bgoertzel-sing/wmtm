"""Pilot-only harness v2: as clerk_smoke_baseurl.py (append --base-url to the child `start`),
plus run that child through clerk_child_anthropic_version.py so the provider check sends
`anthropic-version`. Repo files untouched."""
import sys, subprocess, runpy, os
BASE = sys.argv[sys.argv.index('--base-url') + 1]
CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clerk_child_anthropic_version.py')
_Popen = subprocess.Popen
def Popen(cmd, *a, **k):
    if isinstance(cmd, list) and 'start' in cmd:
        if '--base-url' not in cmd:
            cmd = cmd + ['--base-url', BASE]
        i = next(j for j, c in enumerate(cmd) if str(c).endswith('demo.py'))
        cmd = cmd[:i] + [CHILD] + cmd[i:]
    return _Popen(cmd, *a, **k)
subprocess.Popen = Popen
demo = sys.argv.pop(1)
sys.argv[0] = demo
runpy.run_path(demo, run_name='__main__')
