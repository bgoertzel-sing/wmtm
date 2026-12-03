#!/bin/bash
# t-2026-12-04-wmtm-manhin-ea005032 orchestrator v2 (replaces run_all.sh after B r1 had started; adds 2 arm-A runs at
# 24e37182 = wmtm's sentence pin, so arm A has 3 runs at the exact pin with A0).  Sequential, one task share (20/h).
# Order after B r1: C r1, A a2, B r2, C r2, A a3, B r3, C r3 (arms interleaved so time of day is balanced).
# Any driver exit != 0 or STOP file -> hard stop of everything (429 rule).
set -uo pipefail
E=/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032; T=$E/tools
F3=/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab/result3/a1varfull/sel.jsonl      # frozen f3-ab, 20 notes, 124 sentences (sha b76cd0d405f6)
echo $$ > $E/runs/ORCH.pid
while pgrep -f "tools/drive_ea.py" > /dev/null; do sleep 60; done     # B r1 (started by run_all.sh) finishes first
step() { local name=$1 dir=$2 mode=$3 pin=$4
  test -e $dir/DONE && { echo "$(date -Is) $name done; skip"; return 0; }
  if test -e $dir/STOP; then echo "$(date -Is) HARD STOP: $name has STOP: $(cat $dir/STOP)"; echo "HARD STOP $name" > $E/runs/ORCH.STOPPED; exit 2; fi
  mkdir -p $(dirname $dir); echo "$(date -Is) $name start"
  EA_PIN=$pin EA_MAX_CALLS=260 python3 $T/drive_ea.py $F3 $dir $mode > $dir.stdout 2>&1; local rc=$?
  echo "$(date -Is) $name exit=$rc"
  if [ $rc -ne 0 ] || test -e $dir/STOP; then echo "$(date -Is) HARD STOP after $name: $(cat $dir/STOP 2>/dev/null)"; echo "HARD STOP $name" > $E/runs/ORCH.STOPPED; exit 2; fi; }
step "B r1" $E/runs/B/r1 default ea005032
step "C r1" $E/runs/C/r1 improvise ea005032
step "A a2" $E/runs/A/a2 default 24e37182
step "B r2" $E/runs/B/r2 default ea005032
step "C r2" $E/runs/C/r2 improvise ea005032
step "A a3" $E/runs/A/a3 default 24e37182
step "B r3" $E/runs/B/r3 default ea005032
step "C r3" $E/runs/C/r3 improvise ea005032
echo "$(date -Is) ALL DONE"; touch $E/runs/ORCH.DONE
