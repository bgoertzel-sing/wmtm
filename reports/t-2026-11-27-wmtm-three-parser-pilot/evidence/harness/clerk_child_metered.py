"""Pilot-only child wrapper v2 (+cap guard CLERK_CAP_REMAINING_USD, refuses any call whose 0.15 ceiling would pass it): as clerk_child_anthropic_version.py (adds anthropic-version for
api.anthropic.com) plus logs each provider response's token usage to $CLERK_USAGE_LOG (one JSON line
per call), so Clerk spend can be measured, not only booked at the 0.15/call ceiling. Repo files untouched."""
import sys, runpy, site, os, json, time
try:
    import httpx
except ModuleNotFoundError:
    site.addsitedir(site.getusersitepackages())
    import httpx
LOG = os.environ.get('CLERK_USAGE_LOG')
_init = httpx.Client.__init__
def __init__(self, *a, **k):
    _init(self, *a, **k)
    self.event_hooks.setdefault('request', []).append(_req)
    self.event_hooks.setdefault('response', []).append(_resp)
_N = [0]  # calls this process (single child); usage goes to stderr lines 'CLERK_USAGE {...}' because Clerk's guard refuses library file writes
CAP = float(os.environ.get('CLERK_CAP_REMAINING_USD', '0'))
def _req(request):
    if request.url.host == 'api.anthropic.com' and 'anthropic-version' not in request.headers:
        request.headers['anthropic-version'] = '2023-06-01'
    if request.url.host == 'api.anthropic.com' and 'models' not in request.url.path and LOG:
        n = _N[0]
        if (n + 1) * 0.15 > CAP:  # hard stop at the 0.15/call ceiling
            sys.stderr.write('CLERK_USAGE ' + json.dumps({'t': time.time(), 'cap_stop': True, 'calls': n, 'cap': CAP}) + '\n'); sys.stderr.flush()
            raise httpx.ConnectError('pilot cap guard: next call could pass the USD 22 hard cap')
def _resp(response):
    if response.request.url.host == 'api.anthropic.com' and 'models' not in response.request.url.path: _N[0] += 1
    if not LOG or response.request.url.host != 'api.anthropic.com' or 'models' in response.request.url.path:
        return
    rec = {'t': time.time(), 'path': response.request.url.path, 'status': response.status_code}
    try:
        response.read(); u = response.json().get('usage') or {}
        rec.update(prompt_tokens=u.get('prompt_tokens', u.get('input_tokens')),
                   completion_tokens=u.get('completion_tokens', u.get('output_tokens')))
    except Exception as e:
        rec['usage_error'] = type(e).__name__
    sys.stderr.write('CLERK_USAGE ' + json.dumps(rec) + '\n'); sys.stderr.flush()
httpx.Client.__init__ = __init__
demo = sys.argv.pop(1)
sys.argv[0] = demo
runpy.run_path(demo, run_name='__main__')
