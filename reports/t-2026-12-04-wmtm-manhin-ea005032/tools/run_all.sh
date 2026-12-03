#!/bin/bash
# t-2026-12-04-wmtm-manhin-ea005032: all parse runs, sequential, one shared task share (20/h).
# Order: P-12 cases on B (default mode), then B/C interleaved (B r1, C r1, B r2, C r2, B r3, C r3) so time of day is
# balanced between the arms.  Any driver exit != 0 or STOP file -> hard stop of everything (429 rule).
set -uo pipefail
E=/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032; T=$E/tools
F3=/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab/result3/a1varfull/sel.jsonl      # frozen f3-ab, 20 notes, 124 sentences (sha b76cd0d405f6)
P12=/srv/hive-evidence/t-2026-11-17-wmtm-variable-implication-test/sel.jsonl     # P-12 invented cases C1-C8
ps -C python3 -o args= | grep -qE "drive_ea|a1_drive|arm_driver" && { echo "another parse driver running; refuse"; exit 1; }
echo $$ > $E/runs/ORCH.pid
step() { local name=$1 sel=$2 dir=$3 mode=$4
  test -e $dir/DONE && { echo "$(date -Is) $name done; skip"; return 0; }
  echo "$(date -Is) $name start"; EA_MAX_CALLS=${5:-260} python3 $T/drive_ea.py $sel $dir $mode > $dir.stdout 2>&1; local rc=$?
  echo "$(date -Is) $name exit=$rc"
  if [ $rc -ne 0 ] || test -e $dir/STOP; then echo "$(date -Is) HARD STOP after $name: $(cat $dir/STOP 2>/dev/null)"; echo "HARD STOP $name" > $E/runs/ORCH.STOPPED; exit 2; fi; }
step p12B $P12 $E/runs/p12/B default 40
for r in r1 r2 r3; do step "B $r" $F3 $E/runs/B/$r default; step "C $r" $F3 $E/runs/C/$r improvise; done
echo "$(date -Is) ALL DONE"; touch $E/runs/ORCH.DONE
