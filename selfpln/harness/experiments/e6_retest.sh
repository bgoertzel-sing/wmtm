#!/bin/sh
# Experiment 6 round 2, all of it, one process at a time.  From selfpln/harness:
#   sh experiments/e6_retest.sh WMTM PETTA OUT
# WMTM: the wmtm code of round 1 (6bebed3); PETTA: PeTTa 76ae601; OUT: a folder without results (results/wp7r2 for the record).
# Needs python3 with numpy and scipy, and swipl, on PATH.
set -eu
WMTM=$(cd "$1" && pwd); PETTA=$(cd "$2" && pwd); mkdir -p "$3/logs"; OUT=$(cd "$3" && pwd); LIB=../library/lib_selfpln.metta
export LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
say() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" | tee -a "$OUT/logs/status"; }
say start; sha256sum $LIB | tee -a "$OUT/logs/status"
echo "a67060efd71f7b1b633b591aa74e63c233e2e017ed69b45583117a3c6f38e55c  $LIB" | sha256sum -c - >/dev/null
# known answer: fork 701 of round 1, made again, is the committed one
T=$(mktemp -d); nice -n 19 python3 experiments/e6_two_lives.py run "$WMTM" --forks 1 --first 701 --jobs 1 --out "$T" >/dev/null
gzip -dc "$T/fork_701.json.gz" > "$T/new"; gzip -dc results/wp7/lives/fork_701.json.gz | cmp - "$T/new"; rm -r "$T"; say "canary: fork 701 as in round 1"
nice -n 19 python3 experiments/e6_two_lives.py run "$WMTM" --forks 24 --first 801 --jobs 1 --out "$OUT/lives" >> "$OUT/logs/run.txt"; say "forks 801-824 done"
for MODE in "" --plain; do for S in in-view no-outdated on-subject some-needed; do
  nice -n 19 python3 experiments/e6_retest.py ask "$OUT/lives" "$PETTA" $LIB "$OUT" --skill $S $MODE >> "$OUT/logs/ask.txt"; say "ask $S $MODE done"
done; done
nice -n 19 python3 experiments/e6_retest.py resample "$OUT/lives" "$OUT" > "$OUT/logs/resample.txt"; say "resample done"
nice -n 19 python3 experiments/e6_retest.py summary "$OUT/lives" "$OUT" > "$OUT/summary.txt"; say "ALL DONE"
