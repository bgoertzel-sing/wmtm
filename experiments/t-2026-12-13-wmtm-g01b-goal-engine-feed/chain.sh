#!/bin/bash
# g01b chain: r1 then r2, arms off/feed/fsug concurrently (off rerun: replay now passes source= speaker like live)
cd /srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed
for r in r1 r2; do ./run.sh off $r & ./run.sh feed $r & ./run.sh fsug $r & wait; done
date +%T > chain_done.txt
