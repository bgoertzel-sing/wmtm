#!/bin/sh
# t-2026-12-01-wmtm-writeback-once replay: m03_replay.py (be2a272) on R1-R3, 40 turns x (1 user + 3 auto), switch off.
# base = wmtm 9ae53b4 (m03/base, detached), br = this branch.  Frozen inputs: m03/private (read-only copies; note text).
set -u
cd /home/openclaw/research-agent/projects/omegaclaw/wbo
E=/srv/hive-evidence/t-2026-12-01-wmtm-writeback-once
O=$E/out; P=private/out; mkdir -p $O $P; chmod 700 private $P
M=../m03/private
J=$M/journal-20261130T2022Z.metta
T=tool/m03_replay.py
R1=$M/live-copy-20261127T0140Z-1143609573ae.json
R2=$M/backup-wmtm-switch-20261114T1616Z.json
R3=$M/live-copy-20261130T2022Z.json
job() { name=$1; shift; python3 $T "$@" --out $O/$name.json --private-out $P/$name.priv.json > $O/$name.log 2>&1; echo "$name exit $? $(date -u +%H:%M:%SZ)" >> $E/run_all.out; }
: > $E/run_all.out
for n in R1 R2 R3; do eval f=\$$n
  job $n.base.off $f $J --repo ../m03/base --turns 40 &
  job $n.br.off $f $J --repo wmtm-wt --turns 40 &
done
wait
echo DONE >> $E/run_all.out
