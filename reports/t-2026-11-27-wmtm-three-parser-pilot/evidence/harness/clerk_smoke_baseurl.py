"""Pilot-only harness: Clerk's `smoke` builds the child `start` command without --base-url,
so the compatible provider is refused (provider_address). This wraps subprocess.Popen in the
parent to append --base-url <same value> to that one child command. Repo file untouched."""
import sys, subprocess, runpy
BASE = sys.argv[sys.argv.index('--base-url') + 1]
_Popen = subprocess.Popen
def Popen(cmd, *a, **k):
    if isinstance(cmd, list) and 'start' in cmd and '--base-url' not in cmd:
        cmd = cmd + ['--base-url', BASE]
    return _Popen(cmd, *a, **k)
subprocess.Popen = Popen
demo = sys.argv.pop(1)
sys.argv[0] = demo
runpy.run_path(demo, run_name='__main__')
