# WP10 review-1 re-run: forecasts on cut-journal copies, order's labelled skills via --labels. Exact commands.
WP10=/home/openclaw/research-agent/projects/omegaclaw/wp10; W=$WP10/work; P=/home/openclaw/scratch/selfpln-wp0/PeTTa; L=$WP10/wt/selfpln/library/lib_selfpln.metta; X=$WP10/wt/selfpln/watch/watch.py
python3 $X detach forecast $WP10/wt $P $L $W/cutsnap_s1 $W/watch_fc_s1/new_s1_effective.json $W/watch_s1/before.jsonl $W/rerun1/ledger_s1.jsonl --name s1 --n 20 --labels $W/labelsA/needed_s1_before.json
python3 $X detach forecast $WP10/wt $P $L $W/cutsnap_stepB1 $W/watch_fc_stepB1/new_stepB_effective.json $W/watch_in/before_stepB1.jsonl $W/rerun1/ledger_stepB1.jsonl --name stepB1 --n 20 --labels $W/labelsA/needed_stepB1_before.json
python3 $X detach forecast $WP10/wt $P $L $W/cutsnap_e07v3 $W/watch_fc_e07v3/new_e07v3_effective.json $W/watch_in/before_e07v3.jsonl $W/rerun1/ledger_e07v3.jsonl --name e07v3 --n 20 --labels $W/labelsA/needed_e07v3_before.json
