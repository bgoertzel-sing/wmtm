# Write gap_turns.jsonl (ts, text) for turns in [lo, T) from the merged index. Text goes only into the work copy; prints counts/hashes only.
import sys, json, sqlite3, subprocess, hashlib
sys.path.insert(0, '/srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze'); import filter_copy as F
S = '/home/openclaw/.openclaw/agents/protocosmo2/sessions'; D = '/home/openclaw/.openclaw/agents/protocosmo2/agent/openclaw-agent.sqlite'
idx, lo, T, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
def text_of(c):
    if isinstance(c, str): return c
    if isinstance(c, list): return "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
    return ""
rows = [x for x in json.load(open(idx)) if lo <= x['ts'] < T]
c = sqlite3.connect(f'file:{D}?mode=ro', uri=True, timeout=5); cache = {}; mism = 0; n = 0
with open(out, 'w') as g:
    for x in rows:
        if x['src'] == 'zst':
            if x['file'] not in cache:
                if len(cache) > 40: cache.clear()
                cache[x['file']] = subprocess.run(['zstd', '-dc', S + '/' + x['file']], capture_output=True).stdout.decode('utf-8', 'replace').splitlines()
            d = json.loads(cache[x['file']][x['line']])
        else:
            ej, ez = c.execute('select event_json,event_zstd from transcript_events where session_id=? and seq=?', (x['session_id'], x['seq'])).fetchone()
            d = json.loads(ej if ej is not None else subprocess.run(['zstd', '-dc'], input=ez, capture_output=True).stdout.decode('utf-8', 'replace'))
        q = F._classify_user_content(text_of((d.get('message') or {}).get('content')))
        if hashlib.sha256(q.encode()).hexdigest() != x['sha']: mism += 1
        g.write(json.dumps({'ts': x['ts'], 'text': q}) + '\n'); n += 1
print(json.dumps({'T': T, 'n': n, 'hash_mismatches': mism, 'sha': hashlib.sha256(open(out, 'rb').read()).hexdigest()}))
