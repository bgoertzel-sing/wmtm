#!/bin/bash
# rerun.sh MODE RUNDIR OUTDIR: one offline replay of a practice run. $0, no network. RUNDIR holds transcript.jsonl and plants.json.
#   ref    plain D10 replay (WMTM_TREE at 6458a6b)
#   oracle the same with the planted item put first in recall at the callback; needs `ref` in OUTDIR first
#   stay   counts recalled items that leave early (WMTM_TREE at D14)
# Settings: OC_TREE (omega-collapse checkout with tools/memgen), WMTM_TREE, PY (python), HF_HOME (bge-small cache), CACHE (encodings).
set -u
M=$1; D=$(realpath "$2"); mkdir -p "$3"; O=$(realpath "$3"); R=$(basename "$D"); H=$(dirname "$(realpath "$0")")
: "${OC_TREE:?}" "${WMTM_TREE:?}" "${PY:?}" "${HF_HOME:?}"; CACHE=${CACHE:-$O/enc_cache}; TAG=D10; [ "$M" = stay ] && TAG=D14
for f in transcript.jsonl plants.json; do [ -s "$D/$f" ] || { echo "FAIL no $D/$f"; exit 1; }; done
for t in "$OC_TREE" "$WMTM_TREE"; do [ -z "$(git -C "$t" status --porcelain --untracked-files=no)" ] || { echo "REFUSED: $t has local changes"; exit 1; }; done
mkdir -p "$O/$M"; F=$O/$M/$R.$TAG.0.json
case $M in ref) S="$H/fast_replay.py $CACHE";; oracle) S="$H/oracle_replay.py $O/ref/$R.D10.0.json $CACHE";; stay) S="$H/stay_ids.py $CACHE";; *) echo "unknown mode $M"; exit 1;; esac
export PYTHONPATH=. PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
export OMEGA_ALLOW_WMTM_DRIFT=1 WMTM_PATH="$WMTM_TREE" WMTM_WM_TURNOVER=1
export -n WMTM_TREE   # the replay records every exported WMTM_* setting in its log
cd "$OC_TREE" || exit 1
echo "START $M $R $(date -u +%T)"
$PY $S --transcript "$D/transcript.jsonl" --plants "$D/plants.json" --generated --max-records 0 --out "$F.part" || { echo "FAIL replay"; exit 1; }
$PY "$H/unitcheck.py" "$F.part" || { echo "FAIL check"; exit 1; }
mv "$F.part.sti.json" "$F.sti.json" && mv "$F.part" "$F"
[ "$M" = oracle ] && { $PY "$H/oraclecheck.py" "$R" "$O/ref" "$O/oracle" || exit 1; }
$PY tools/memgen/score.py "$F" > "$F.score.json" && $PY - "$F.score.json" "$M $R" <<'P'
import json,sys
m=next(iter(json.load(open(sys.argv[1])).values()))["memory"]; k=m["callbacks"]
print("SCORE",sys.argv[2],"used %d/%d"%(round(m["used_rate"]*k),k),"recency_min",m["recency_min"])
P
echo "END $M $R $(date -u +%T)"
