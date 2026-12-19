#!/bin/sh
# Waits for the WMTM run, then runs decide twice (by conversation = primary, plain). ProtomegaTron, WP5.
S=/hive/protomega/work/selfpln-scratch; H=/hive/protomega/work/repos/wmtm-wp5/selfpln/harness
export TMPDIR=$S/tmp PATH=$S/bin:$S/env/bin:$PATH
while [ -e /proc/2707028 ]; do sleep 30; done
grep -q 'all checked' $S/run.log || { echo "RUN NOT CHECKED" > $S/after_run.status; exit 1; }
cd $H; mkdir -p $S/wp5_out
env -u PYTHONPATH $S/env/bin/python3 experiments/wp5/e4_decisions.py decide $S/wp5_runs $S/PeTTa ../library/lib_selfpln.metta --out $S/wp5_out > $S/decide_byconv.log 2>&1; echo "byconv $?" > $S/after_run.status
env -u PYTHONPATH $S/env/bin/python3 experiments/wp5/e4_decisions.py decide $S/wp5_runs $S/PeTTa ../library/lib_selfpln.metta --out $S/wp5_out --plain > $S/decide_plain.log 2>&1; echo "plain $?" >> $S/after_run.status
