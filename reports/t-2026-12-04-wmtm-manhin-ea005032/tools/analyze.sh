#!/bin/bash
# t-2026-12-04-wmtm-manhin-ea005032: after the parse runs -> shadow runs (off settings = today's live flags) -> scores.
# No parse calls.  Engine as S1: PeTTa mh-rules-on-roman + PeTTaChainer ~/scratch/ppv/pc, steps/timeout/budget defaults.
# Arm A: A0 = S1 runs/A0/off (spec byte-identical at this branch, step1/basecheck*.out) + new a2, a3 (24e37182 lowering);
#        A1/r1-r3 at 660127d9 = S1 off runs, reference only.  Arms B, C: ea005032 templates (lowering + 423 seeded rules).
set -u
E=/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032; W=/home/openclaw/research-agent/projects/omegaclaw/mh5/wmtm-wt
S1=/srv/hive-evidence/t-2026-11-24-wmtm-s1-shadow-bundle
TA=$HOME/scratch/pma/sph-24e37182/templates; TB=/home/openclaw/research-agent/projects/omegaclaw/mh5/upstream/sph-ea005032/templates
PETTA=/home/openclaw/scratch/mh-rules-on-roman/PeTTa; VENDOR=/home/openclaw/scratch/ppv/pc
declare -A TPL=([A]=$TA [B]=$TB [C]=$TB)
mkdir -p $E/shadow
for ar in A/a2 A/a3 B/r1 C/r1 B/r2 C/r2 B/r3 C/r3; do
  arm=${ar%%/*}; D=$E/shadow/$ar; P=$E/runs/$ar/parsed.jsonl
  test -e $E/runs/$ar/DONE || { echo "$ar not parsed; skip"; continue; }
  test -e $D/shadow.jsonl && { echo "$ar shadow exists; skip"; continue; }
  mkdir -p $D; md5sum $P > $D/parsed.md5
  python3 $E/tools/build_spec_s1.py $E/note_ids.txt $P ${TPL[$arm]} $D/spec.json off $W > $D/build.json 2> $D/build.err; echo "build $ar rc=$?"
  (cd $W && PYTHONPATH=$W PETTA_PATH=$PETTA timeout 900 python3 -m wmtm.workers.pc_shadow --spec $D/spec.json --out $D/shadow.jsonl --petta $PETTA --vendor $VENDOR --keep-spec > $D/run.out 2>&1; echo "rc=$?" > $D/run.log)
  echo "run $ar $(cat $D/run.log)"; md5sum -c --quiet $D/parsed.md5 || echo "PARSED CHANGED $ar"
done
R="A0=$S1/runs/A0/off"; for x in a2 a3; do test -e $E/shadow/A/$x/shadow.jsonl && R="$R A_$x=$E/shadow/A/$x"; done
for a in B C; do for r in r1 r2 r3; do test -e $E/shadow/$a/$r/shadow.jsonl && R="$R ${a}_$r=$E/shadow/$a/$r"; done; done
R="$R ref660_A1=$S1/runs/A1/off ref660_r1=$S1/runs/r1/off ref660_r2=$S1/runs/r2/off ref660_r3=$S1/runs/r3/off"
python3 $E/tools/score_ab.py $E $W $R > $E/score.json; echo "score rc=$?"
python3 $E/tools/p02.py $(for x in $R; do echo "${x%%=*}=${x#*=}/spec.json"; done) > $E/p02.json; echo "p02 rc=$?"
PS="A0=/srv/hive-evidence/t-2026-11-12-wmtm-parser-master-adopt-v2/sentence_parse/parsed.jsonl"
for ar in A/a2 A/a3 B/r1 B/r2 B/r3 C/r1 C/r2 C/r3; do test -e $E/runs/$ar/parsed.jsonl && PS="$PS ${ar/\//_}=$E/runs/$ar/parsed.jsonl"; done
python3 $E/tools/parse_stats.py $PS > $E/parse_stats.json; echo "parse_stats rc=$?"
