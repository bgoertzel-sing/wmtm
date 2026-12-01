#!/bin/sh
set -u
cd /home/openclaw/research-agent/projects/omegaclaw/wbo
E=/srv/hive-evidence/t-2026-12-01-wmtm-writeback-once
O=$E/lifetimes; P=private/lifetimes; mkdir -p $O $P; chmod 700 $P
M=../m03/private; J=$M/journal-20261130T2022Z.metta; T=tool/m03_replay_lifetimes.py
R1=$M/live-copy-20261127T0140Z-1143609573ae.json; R2=$M/backup-wmtm-switch-20261114T1616Z.json; R3=$M/live-copy-20261130T2022Z.json
job() { name=$1; shift; python3 $T "$@" --out $O/$name.json --private-out $P/$name.priv.json > $O/$name.log 2>&1; echo "$name exit $? $(date -u +%H:%M:%SZ)" >> $E/run_lifetimes.out; }
: > $E/run_lifetimes.out
for n in R1 R2 R3; do eval f=\$$n; job $n.br.off $f $J --repo wmtm-wt --turns 40 & done
wait; echo DONE >> $E/run_lifetimes.out
