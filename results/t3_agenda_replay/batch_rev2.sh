export TMPDIR=/hive/protomega/work/repos/t3_pt/tmp
for s in 0 1; do
 for k in a b; do env -u PYTHONPATH /hive/protomega/work/omega-collapse/repo/.venv/bin/python wmtm-t3/tools/t3_agenda_replay.py t3_pt/runs43/results/s1_oa_arms/runs/Dthin_s$s 0 --scratch t3_pt/sc2_offb$s$k --out t3_pt/out2/offbr_s$s$k.json; done
 env -u PYTHONPATH /hive/protomega/work/omega-collapse/repo/.venv/bin/python t3_pt/main_tools/tools/t3_agenda_replay.py t3_pt/runs43/results/s1_oa_arms/runs/Dthin_s$s 0 --scratch t3_pt/sc2_offm$s --out t3_pt/out2/offmain_s$s.json
 env -u PYTHONPATH /hive/protomega/work/omega-collapse/repo/.venv/bin/python wmtm-t3/tools/t3_agenda_replay.py t3_pt/runs43/results/s1_oa_arms/runs/Dthin_s$s 1 --scratch t3_pt/sc2_on$s --out t3_pt/out2/on_s$s.json
done
echo DONE
