#!/bin/bash
# 6h post-swap journal watch: logs sha/size/enrich count every 5 min until 07:15Z
R=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos; J=$R/memory/_journal/journal.metta; E=/srv/hive-evidence/t-2026-12-01-wmtm-writeback-live-off
END=$(date -u -d 2026-12-01T07:15:00Z +%s)
while [ $(date -u +%s) -lt $END ]; do
  echo "$(date -u +%FT%TZ) sha=$(sha256sum $J|cut -c1-16) size=$(stat -c%s $J) enrich=$(grep -c 'MemoryCluster wmtm-enrich-' $J) glue=$(sha256sum $R/transformations/wmtm_context.py|cut -c1-16) pin=$(sha256sum $R/_wmtm_pin.py|cut -c1-16) load1=$(cut -d' ' -f1 /proc/loadavg)" >> $E/watch6h.log
  sleep 300
done
echo "$(date -u +%FT%TZ) WATCH_END" >> $E/watch6h.log
