# Rerunning the upper bound and the early-leaver counts

Offline replays on CPU, no paid calls, no network once the model is cached.

Inputs:
- omega-collapse at 6a14086: tools/memgen, and runs D2s_1, D3s_1, D5s_1 under results/memgen/practice
- omega-collapse at 87f0c20: runs D2s_2, D2l_1, D2l_2, D3s_2, D3l_2, D5l_1
- wmtm at 6458a6b (D10) for `ref` and `oracle`; for `stay`, D14 = 6458a6b plus evidence/D14.patch of the M3 report, committed (rerun.sh refuses a tree with local changes)
- BAAI/bge-small-en-v1.5 cached under HF_HOME
- used here: python 3.10.12, sentence-transformers 6.3.0, torch 2.14.1+cpu, numpy 2.2.6

    export OC_TREE=<omega-collapse at 6a14086> WMTM_TREE=<wmtm at 6458a6b> PY=<python> HF_HOME=<cache>
    ./rerun.sh ref    <run dir> <out dir>
    ./rerun.sh oracle <run dir> <out dir>    # needs ref first
    WMTM_TREE=<wmtm at D14> ./rerun.sh stay <run dir> <out dir>

`oracle` is a measuring aid, not a design: at the first read that has heard the callback it puts the planted item first in the recall result, with the same 60 held items and the same recall budget.

Expected facts used in the `SCORE oracle` line: D2s_1 11/12, D2s_2 11/12, D2l_1 12/12, D2l_2 10/12, D3s_1 24/24, D3s_2 24/24, D3l_2 24/24, D5s_1 48/48, D5l_1 48/48; 212/216 in all.

Expected `stay` counts (`STAYIDS` line and `<out>/stay/<run>.D14.0.json.part.stay.json`). An item recalled fewer than 3 reads ago is "due" to be held; "lost" means it had left. The control counts items recalled 3 to 19 reads ago, which may leave.

| Run | due at end of read | lost | control due | control lost |
|---|---|---|---|---|
| D2s_2 | 6611 | 0 | 3357 | 2286 |
| D3s_1 | 10383 | 3 | 5099 | 3819 |
