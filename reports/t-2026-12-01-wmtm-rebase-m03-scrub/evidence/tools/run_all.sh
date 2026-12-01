#!/bin/sh
# t-2026-12-01-wmtm-rebase-m03-scrub replay: tools/m03_replay.py (be2a272, sha256 048a5f4a...0f55), run from outside the repos.
# main = wmtm 7c53db1 (detached /tmp/rebase-m03/main-7c53db1); rb = rebased branch (rebase-m03/wmtm-wt);
# m03 = PR 69 head be2a272 (detached /tmp/rebase-m03/m03-be2a272), switch-on reference only.
# Frozen read-only inputs: m03/private (note text; never copied into evidence).  Reasoner off, no parse calls.
set -u
cd /home/openclaw/research-agent/projects/omegaclaw/rebase-m03
E=/srv/hive-evidence/t-2026-12-01-wmtm-rebase-m03-scrub
O=$E/out; P=private/out; mkdir -p $O $P; chmod 700 private $P
M=../m03/private
J=$M/journal-20261130T2022Z.metta
T=/tmp/rebase-m03/tool/m03_replay.py
S=/srv/hive-evidence/t-2026-11-24-wmtm-s1-shadow-bundle/runs
R1=$M/live-copy-20261127T0140Z-1143609573ae.json
R2=$M/backup-wmtm-switch-20261114T1616Z.json
R3=$M/live-copy-20261130T2022Z.json
MAIN=/tmp/rebase-m03/main-7c53db1; RB=wmtm-wt; M03=/tmp/rebase-m03/m03-be2a272
job() { name=$1; shift; nice -n 19 python3 $T "$@" --out $O/$name.json --private-out $P/$name.priv.json > $O/$name.log 2>&1; echo "$name exit $? $(date -u +%H:%M:%SZ)" >> $E/run_all.out; }
pc() { echo "--pc-run 0:$S/r1/all/admit.json --pc-run 12:$S/r2/all/admit.json --pc-run 24:$S/r3/all/admit.json --pc-run 36:$S/A0/all/admit.json --pc-run 48:$S/A1/all/admit.json"; }
ON="--set eviction_writeback=true"
: > $E/run_all.out
# 1. switch off: main vs rebased, 40 user turns x 3 automated (as writeback-once / M-03)
for n in R1 R2 R3; do eval f=\$$n
  job $n.main.off $f $J --repo $MAIN --turns 40 &
  job $n.rb.off $f $J --repo $RB --turns 40 &
done
wait
# 2. switch on: rebased vs PR 69 head, 60 x 3 with the frozen S1 runs injected (M-03's live-like shadow arm)
for n in R1 R2 R3; do eval f=\$$n
  job $n.rb.on $f $J --repo $RB --turns 60 $ON $(pc) &
  job $n.m03.on $f $J --repo $M03 --turns 60 $ON $(pc) &
done
wait
echo DONE >> $E/run_all.out
