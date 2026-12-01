#!/bin/sh
# t-2026-12-01-wmtm-rebase-m03-scrub, review 1 follow-up: verify the evidence bundle from the repository alone.
# Run from this directory:  sh VERIFY.sh      (needs sha256sum, cmp, python3; no wmtm import, no private inputs)
set -u
cd "$(dirname "$0")"
rc=0
echo "== 1. SHA256SUMS (the /srv/hive-evidence manifest, byte-identical to ../EVIDENCE_SHA256SUMS)"
cmp SHA256SUMS ../EVIDENCE_SHA256SUMS && echo "manifest = ../EVIDENCE_SHA256SUMS" || rc=1
sha256sum -c --quiet SHA256SUMS && echo "all $(wc -l < SHA256SUMS) files OK" || rc=1
echo "== 2. frozen R1-R3 comparisons recomputed from out/ (tools/compare.py)"
python3 tools/compare.py out > /tmp/verify-m03-compare.out 2>&1 || rc=1
cat /tmp/verify-m03-compare.out
grep -v '^rc=' compare.out | head -n "$(wc -l < /tmp/verify-m03-compare.out)" | cmp - /tmp/verify-m03-compare.out \
  && echo "recomputed = recorded compare.out" || { echo "recomputed differs from compare.out"; rc=1; }
echo "== 3. byte-identity checks (cmp)"
for n in R1 R2 R3; do
  cmp out/$n.main.off.json out/$n.rb.off.json && echo "$n off: rebased = main 7c53db1" || rc=1
  cmp out/$n.rb.on.json out/$n.m03.on.json && echo "$n on: rebased = PR 69 be2a272" || rc=1
  cmp out/$n.m03.on.json rev1/out/$n.m03.on.json && echo "$n on: be2a272 reproduces its rev1 run" || rc=1
  cmp out/$n.main.off.json rev1/out/$n.main.off.json && echo "$n off: main reproduces its rev1 run" || rc=1
done
echo "VERIFY rc=$rc"; exit $rc
