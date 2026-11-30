"""Pilot-only child wrapper: Anthropic's OpenAI-compatible /v1/models needs an
`anthropic-version` header that Clerk's connection check does not send (HTTP 400).
Adds that one header to httpx clients for api.anthropic.com only. Repo files untouched."""
import sys, runpy, site
try:
    import httpx
except ModuleNotFoundError:  # child runs with -I: user site is off; add it explicitly (same packages the parent uses)
    site.addsitedir(site.getusersitepackages())
    import httpx
_init = httpx.Client.__init__
def __init__(self, *a, **k):
    _init(self, *a, **k)
    self.event_hooks.setdefault('request', []).append(_hook)
def _hook(request):
    if request.url.host == 'api.anthropic.com' and 'anthropic-version' not in request.headers:
        request.headers['anthropic-version'] = '2023-06-01'
httpx.Client.__init__ = __init__
demo = sys.argv.pop(1)
sys.argv[0] = demo
runpy.run_path(demo, run_name='__main__')
