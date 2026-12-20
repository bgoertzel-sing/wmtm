# WP10 review-1 re-run: settles on cut-journal copies, order's labelled skills via --labels. Exact commands.
WP10=/home/openclaw/research-agent/projects/omegaclaw/wp10; W=$WP10/work; X=$WP10/wt/selfpln/watch/watch.py
python3 $X detach settle $WP10/wt $W/cutsnap_s1 $W/watch_fc_s1/new_s1_effective.json $W/watch_s1/after.jsonl $W/rerun1/ledger_s1.jsonl --name s1 --m 40 --labels $W/labelsA/needed_s1_after.json
python3 $X detach settle $WP10/wt $W/cutsnap_stepB1 $W/watch_fc_stepB1/new_stepB_effective.json $W/watch_in/after_stepB1.jsonl $W/rerun1/ledger_stepB1.jsonl --name stepB1 --m 23 --labels $W/labelsA/needed_stepB1_after.json
python3 $X detach settle $WP10/wt $W/cutsnap_e07v3 $W/watch_fc_e07v3/new_e07v3_effective.json $W/watch_in/after_e07v3.jsonl $W/rerun1/ledger_e07v3.jsonl --name e07v3 --m 60 --labels $W/labelsA/needed_e07v3_after.json
