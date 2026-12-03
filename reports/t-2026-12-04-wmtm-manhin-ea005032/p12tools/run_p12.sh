#!/bin/bash
# P-12 re-run: run_cases.py (unchanged from t-2026-11-17-wmtm-variable-implication-test) on this branch, arms off (no extra rules) and diag.
# Usage: run_p12.sh PARSED SPH_TEMPLATES OUTDIR
set -u
H=$(cd "$(dirname "$0")" && pwd); R=/home/openclaw/research-agent/projects/omegaclaw/mh5/wmtm-wt
P=$1; T=$2; E=$3
PETTA=/home/openclaw/research-agent/projects/omegaclaw/p1-engine/petta-3681b9b
VENDOR=/home/openclaw/research-agent/projects/omegaclaw/p1-engine/pettachainer-bdae8d7e
mkdir -p $E; md5sum $P > $E/parsed.md5; git -C $R rev-parse HEAD > $E/repo_head.txt; git -C $(dirname $T) rev-parse HEAD > $E/sph_head.txt
for a in off:0:-:0 diag:0:-:1; do
  IFS=: read n x d g <<<"$a"; mkdir -p $E/$n
  python3 $H/run_cases.py $H/notes.json $P $T $R $E/$n $x $d $g > $E/$n/build.out 2> $E/$n/build.err; echo "== $n build rc=$?"
  (cd $R && WMTM_PC_SHADOW_STEPS=30 timeout 900 python3 -m wmtm.workers.pc_shadow --spec $E/$n/spec.json --out $E/$n/shadow.jsonl       --petta $PETTA --vendor $VENDOR --budget 600 --keep-spec > $E/$n/run.out 2>&1); echo "== $n shadow rc=$?"
  python3 $H/summarize.py $E/$n > $E/$n/summary.md; echo "== $n summary rc=$?"
done
