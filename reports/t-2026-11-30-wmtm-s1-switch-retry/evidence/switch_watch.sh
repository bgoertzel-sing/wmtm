#!/bin/bash
# Guarded step-1 switch watcher: polls every 3 s for up to 25 min; switches only when no wmtm worker runs AND load1<4.
R=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos; cd $R || exit 1
E=/srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry; B1=../backups/wmtm-s1-switch-20261126T1709Z
END=$(( $(date +%s) + 1500 ))
while [ $(date +%s) -lt $END ]; do
  [ -f $E/step1_switch_time.txt ] && { echo "already switched"; exit 0; }
  W=$(pgrep -af "wmtm\.workers\.|pc_shadow" | grep -v -e pgrep -e switch_watch)
  L1=$(cut -d' ' -f1 /proc/loadavg)
  if [ -z "$W" ] && awk "BEGIN{exit !($L1<4)}"; then
    sed -e 's/^WMTM_VENDOR = "wmtm-d506783"/WMTM_VENDOR = "wmtm-fd48815"/' -e 's/^EXPECTED_COMMIT = "d5067832a3627c42d26fd936d968e47d036785ba"/EXPECTED_COMMIT = "fd48815e7db2ee1c69434292faae5fce4c7701ab"/' _wmtm_pin.py > _wmtm_pin.py.tmp
    if cmp -s _wmtm_pin.py.tmp $B1/_wmtm_pin.py.fd48815-20261127T021148Z; then
      { echo "precheck6_at_switch workers=none load1=$L1 (watcher)"; sha256sum _wmtm_pin.py memory/_wmtm_flags.json; } > $E/step1_before.sha256
      mv -f _wmtm_pin.py.tmp _wmtm_pin.py
      date -u +switched_at=%FT%TZ > $E/step1_switch_time.txt
      sha256sum _wmtm_pin.py memory/_wmtm_flags.json > $E/step1_after.sha256
      echo "$(date -u +%FT%TZ) SWITCHED load1=$L1"; exit 0
    else echo "$(date -u +%FT%TZ) TMP_MISMATCH"; rm -f _wmtm_pin.py.tmp; exit 2; fi
  fi
  sleep 3
done
echo "$(date -u +%FT%TZ) WINDOW_END_NOT_SWITCHED"
