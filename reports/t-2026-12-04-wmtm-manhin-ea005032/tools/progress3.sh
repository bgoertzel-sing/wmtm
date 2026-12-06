#!/bin/bash
# Progress to the hive every 30 min while the parse runs go (ids/counts only); a checkpoint every 4th post (2 h).
E=/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032; TK=t-2026-12-04-wmtm-manhin-ea005032; HT=/opt/hive/agent-adapter/openclaw/hive-task
n=0
while true; do
  sleep 1800; n=$((n+1))
  s=$(python3 - <<'EOF'
import json, os, glob
E="/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032/runs"
parts=[]; calls=0; bad=0; impro=0
for name, d, want in [("P12 B", "p12/B", 16)] + [("%s %s" % (a, r), "%s/%s" % (a, r), 124) for r in ("r1","r2","r3") for a in ("B","C")] + [("A " + r, "A/" + r, 124) for r in ("a2", "a3")]:
    p = os.path.join(E, d)
    rows = [json.loads(l) for l in open(p + "/calls.jsonl")] if os.path.exists(p + "/calls.jsonl") else []
    calls += len(rows); bad += sum(1 for c in rows if not c["ok"]); impro += sum(c.get("n_improvised", 0) for c in rows)
    parsed = sum(1 for l in open(p + "/parsed.jsonl")) if os.path.exists(p + "/parsed.jsonl") else 0
    st = "done" if os.path.exists(p + "/DONE") else ("STOP" if os.path.exists(p + "/STOP") else ("running" if rows else "queued"))
    parts.append("%s %d/%d %s" % (name, parsed, want, st))
print("; ".join(parts) + ". Calls %d (not ok %d), improvised notes so far %d." % (calls, bad, impro))
EOF
)
  if test -e $E/runs/ORCH.STOPPED; then $HT progress $TK "Parse runs HARD-STOPPED ($(cat $E/runs/ORCH.STOPPED)); no further calls. $s Next: I read the stop cause and report." ; exit 0; fi
  if test -e $E/runs/ORCH.DONE; then $HT progress $TK "All parse runs finished. $s Next: build specs, run the shadow worker on all arms, score, P-12 table." ; exit 0; fi
  if [ $((n % 4)) -eq 0 ]; then tag="Checkpoint (2 h)"; else tag="Progress"; fi
  $HT progress $TK "$tag: step 1 committed (e3467a6 + 91890df specializing heads; local branch, push pending GitHub credentials); P-12 on B done (table in the result). Parsing under the task share 20/h, 0 x 429 so far. $s Next: continue the queue, then score." >> $E/runs/progress.log 2>&1
done
