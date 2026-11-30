"""Pilot-only Clerk runner: start demo.py through clerk_child_metered.py, post each selected item's
sentences as testimony (wait for glance) then its questions (wait for answer_given), item by item.
Stops at the first failure / cap-guard refusal. Repo files untouched."""
import sys, os, json, time, re, subprocess, threading, urllib.request
from http.client import HTTPConnection
from pathlib import Path
P = Path('/srv/hive-evidence/t-2026-11-25-wmtm-three-parser-comparison/pilot')
W = Path('/home/openclaw/work/t-2026-11-25-wmtm-three-parser-comparison/clerk')
OUT = Path(sys.argv[1]); HOME = OUT / 'home'; HOME.mkdir(parents=True)
TIMEOUT = 400
sel = [i['id'] for i in json.load(open(P / 'selection.json'))['items']]
corpus = {json.loads(l)['id']: json.loads(l) for l in open(P.parent / 'corpus/corpus_v1_2.jsonl')}
cmd = [sys.executable, '-B', str(P / 'harness/clerk_child_metered.py'), str(W / 'parser_clerk_host/demo.py'), 'start',
       '--provider', 'compatible', '--model', 'claude-opus-5-5', '--base-url', 'https://api.anthropic.com/v1',
       '--home', str(HOME), '--settings', str(P / 'clerk_settings/startup-settings.pilot.json'),
       '--key-file', '/home/openclaw/.config/wmtm/clerk_compatible.key', '--port', '0']
res = {'items': [], 'stopped': None}
events, changed = [], threading.Condition()
child = subprocess.Popen(cmd, stdout=open(OUT / 'start.log', 'w'), stderr=subprocess.STDOUT, cwd=str(W))
def save(): json.dump(res | {'events': events}, open(OUT / 'clerk_pilot_result.json', 'w'), indent=1)
try:
    dl = time.monotonic() + TIMEOUT; rec = None
    while time.monotonic() < dl and child.poll() is None:
        try:
            rec = json.loads((HOME / 'state/demo-service.json').read_text())
            if rec.get('phase') == 'serving' and rec.get('port'): break
        except (OSError, ValueError): pass
        time.sleep(.2)
    if not rec or rec.get('phase') != 'serving': raise RuntimeError('start_failed')
    base = 'http://127.0.0.1:%d' % rec['port']
    conn = HTTPConnection('127.0.0.1', rec['port'], timeout=TIMEOUT); conn.request('GET', '/events'); resp = conn.getresponse()
    def receive():
        block = {}
        while True:
            raw = resp.fp.readline(2_000_001)
            if not raw: break
            line = raw.decode().rstrip('\r\n')
            if not line:
                if block.get('data'):
                    with changed: events.append({'name': block.get('event'), 'data': json.loads(block['data'])}); changed.notify_all()
                block = {}
            elif not line.startswith(':'):
                k, _, v = line.partition(':'); block[k] = v.lstrip()
    threading.Thread(target=receive, daemon=True).start()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def post(text, question):
        page = op.open(base + '/messages', timeout=10).read().decode()
        tok = re.search(r'name="token" value="([0-9a-f]+)"', page).group(1)
        body = {'text': text, 'token': tok}
        if question: body['as'] = 'question'
        rq = urllib.request.Request(base + '/messages', data=json.dumps(body).encode(), method='POST',
             headers={'Content-Type': 'application/json', 'Accept': 'application/json', 'Origin': base})
        aid = json.loads(op.open(rq, timeout=10).read())['arrival_id']
        want = 'answer_given' if question else 'glance'; dl = time.monotonic() + TIMEOUT
        while time.monotonic() < dl:
            with changed:
                mine = [e for e in events if e['data'].get('arrival_id') == aid]
                if any(e['name'] in (want, 'dependency_failed', 'job_failed') for e in mine): break
                changed.wait(.2)
        mine = [e for e in events if e['data'].get('arrival_id') == aid]
        got = next((e['data'] for e in mine if e['name'] == want), None)
        fails = [e['data'] for e in mine if e['name'] in ('dependency_failed', 'job_failed')]
        return {'arrival_id': aid, 'text': text, 'as': 'question' if question else 'testimony', want: got, 'failures': fails,
                'ok': got is not None and not fails}
    for iid in sel:
        it = corpus[iid]; r = {'id': iid, 'sentences': [], 'questions': []}; res['items'].append(r)
        for s in it['sentences']:
            a = post(s, False); r['sentences'].append(a); save()
            if not a['ok']: res['stopped'] = 'failure on %s sentence' % iid; raise StopIteration
        for q in it['questions']:
            a = post(q['q'], True); a['expected'] = q['expected']; a['kind'] = q['kind']; r['questions'].append(a); save()
            if not a['ok']: res['stopped'] = 'failure on %s question' % iid; raise StopIteration
except StopIteration: pass
except Exception as e: res['stopped'] = 'error ' + type(e).__name__
finally:
    if child.poll() is None:
        child.terminate()
        try: child.wait(timeout=20)
        except subprocess.TimeoutExpired: child.kill()
    save(); print('done', res['stopped'])
