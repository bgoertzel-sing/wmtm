# Flag-on replays (WMTM_WM_TURNOVER=1), every agent

Config: wm_turnover on, with fixes 1-5 and reserved slots for the newest turns (on7). Replay tool tools/omega_turnover_replay.py, harness at omega 43b0b76 (work/oc-43b). Serial, single process.

## R_s1 (dev6 do3)

- transcript sha256: 5a73724a1b1d1fd4411405a1cf352656b715610b225a32ac838a2a1d71ab0739, records: 688
- result json sha256: 9637c0e0bffd5f3b51ff6349ed67cec0eac3d836da214234b2dff73fb51d8004 (on7_R_s1.json)
- wall 45:17, max RSS 823392 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age |
|---|---|---|---|---|---|---|---|
| 100 | KPTSG | 60 | 32 | 95.1 | True | 883 | 0 |
| 100 | MJFMX | 60 | 29 | 99.0 | True | 883 | 0 |
| 100 | OUBDT | 60 | 27 | 100.4 | True | 882 | 0 |
| 150 | KPTSG | 60 | 28 | 80.7 | True | 1373 | 0 |
| 150 | MJFMX | 60 | 27 | 87.5 | True | 1363 | 0 |
| 150 | OUBDT | 60 | 28 | 84.7 | True | 1372 | 0 |
| 175 | KPTSG | 60 | 35 | 69.7 | True | 1623 | 0 |
| 175 | MJFMX | 60 | 30 | 88.1 | True | 1603 | 0 |
| 175 | OUBDT | 60 | 28 | 85.8 | True | 1602 | 0 |
| 200 | KPTSG | 60 | 28 | 84.6 | True | 1863 | 0 |
| 200 | MJFMX | 60 | 29 | 93.8 | True | 1843 | 0 |
| 200 | OUBDT | 60 | 28 | 88.1 | True | 1842 | 0 |

A-check at r200: recent >= 20 for every agent (28/29/28) PASS; max STI <= 600 and finite (84.6/93.8/88.1) PASS.
Disclosed: the median age of the last 50 forgotten items is still 0. New recalled items that lose the competition are evicted in the same round; that is turnover, not freezing, but it means most admissions are short-lived.

## R_s0 (dev6 do3)

- transcript sha256: ad359a138fd996a0a1a14c7aaf5ca94ebcfcebfb630bcb2af5e50234cf80f421, records: 627
- result json sha256: f76b40ff6a6b465c05483b2ed43ea50a618163190f13c67c773c59f932349ec0 (on7_R_s0.json)
- wall 35:50.01, max RSS 818892 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age |
|---|---|---|---|---|---|---|---|
| 100 | FDDCU | 60 | 29 | 77.6 | True | 794 | 0 |
| 100 | KXBZM | 60 | 29 | 78.0 | True | 794 | 0 |
| 100 | XVZJX | 60 | 33 | 79.2 | True | 804 | 0 |
| 125 | FDDCU | 60 | 28 | 93.9 | True | 1044 | 0 |
| 125 | KXBZM | 60 | 24 | 91.8 | True | 1044 | 0 |
| 125 | XVZJX | 60 | 25 | 85.1 | True | 1054 | 0 |
| 150 | FDDCU | 60 | 30 | 90.7 | True | 1294 | 0 |
| 150 | KXBZM | 60 | 35 | 98.2 | True | 1294 | 0 |
| 150 | XVZJX | 60 | 31 | 84.7 | True | 1304 | 0 |
| 175 | FDDCU | 60 | 29 | 92.1 | True | 1544 | 0 |
| 175 | KXBZM | 60 | 23 | 96.8 | True | 1544 | 0 |
| 175 | XVZJX | 60 | 22 | 85.3 | True | 1554 | 0 |
| 200 | FDDCU | 60 | 24 | 80.5 | True | 1794 | 0 |
| 200 | KXBZM | 60 | 29 | 82.3 | True | 1794 | 0 |
| 200 | XVZJX | 60 | 30 | 77.5 | True | 1804 | 0 |

A-check at r200: recent >= 20 for every agent (24/29/30) PASS; max STI <= 600 and finite in every row (max 98.2) PASS. Median age of the last 50 forgotten items is still 0 (same disclosure as R_s1).


## D2g_s0 (dev6 do3)

- transcript sha256: 694b6aa879a0b872f79725728fb0979dc8e8adad217fa319a25bb588e9f7e6af, records: 691
- result json sha256: a78e3c01ae157ce302295b133856808b4beaad8636dce086bd445da2164c8b76 (on7_D2g_s0.json)
- wall 23:38.65, max RSS 946008 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age |
|---|---|---|---|---|---|---|---|
| 100 | FDDCU | 60 | 34 | 82.9 | True | 855 | 0 |
| 100 | KXBZM | 60 | 29 | 81.7 | True | 853 | 0 |
| 100 | XVZJX | 60 | 32 | 94.8 | True | 855 | 0 |
| 125 | FDDCU | 60 | 29 | 81.4 | True | 1105 | 0 |
| 125 | KXBZM | 60 | 30 | 74.5 | True | 1103 | 0 |
| 125 | XVZJX | 60 | 28 | 81.3 | True | 1105 | 0 |
| 150 | FDDCU | 60 | 31 | 81.5 | True | 1355 | 0 |
| 150 | KXBZM | 60 | 29 | 86.6 | True | 1353 | 0 |
| 150 | XVZJX | 60 | 30 | 93.5 | True | 1355 | 0 |
| 175 | FDDCU | 60 | 26 | 88.0 | True | 1605 | 0 |
| 175 | KXBZM | 60 | 23 | 88.8 | True | 1603 | 0 |
| 175 | XVZJX | 60 | 20 | 88.5 | True | 1605 | 0 |
| 200 | FDDCU | 60 | 28 | 85.1 | True | 1855 | 0 |
| 200 | KXBZM | 60 | 28 | 86.1 | True | 1853 | 0 |
| 200 | XVZJX | 60 | 26 | 90.5 | True | 1855 | 0 |

A-check at r200: recent >= 20 for every agent (28/28/26) PASS; max STI <= 600 and finite in every row (max 103.4) PASS. Median age of the last 50 forgotten items is still 0.

## D2g_s1 (dev6 do3)

- transcript sha256: d109206dfd296cbabb4a8ad167a9745f97b4549d1dc0d8e535c384a7672c2f26, records: 934
- result json sha256: 027cb1bf1e175874fa2f5eb17726b52e15b47d45139d39f564fe79e906936207 (on7_D2g_s1.json)
- wall 24:32.83, max RSS 1031912 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age |
|---|---|---|---|---|---|---|---|
| 100 | KPTSG | 60 | 25 | 110.6 | True | 885 | 0 |
| 100 | MJFMX | 60 | 30 | 98.8 | True | 885 | 0 |
| 100 | OUBDT | 60 | 28 | 90.3 | True | 885 | 0 |
| 125 | KPTSG | 60 | 29 | 131.3 | True | 1135 | 0 |
| 125 | MJFMX | 60 | 34 | 116.6 | True | 1135 | 0 |
| 125 | OUBDT | 60 | 27 | 97.7 | True | 1135 | 0 |
| 150 | KPTSG | 60 | 20 | 122.1 | True | 1385 | 0 |
| 150 | MJFMX | 60 | 24 | 115.5 | True | 1385 | 0 |
| 150 | OUBDT | 60 | 30 | 103.0 | True | 1385 | 0 |
| 175 | KPTSG | 60 | 22 | 98.8 | True | 1635 | 0 |
| 175 | MJFMX | 60 | 27 | 106.1 | True | 1635 | 0 |
| 175 | OUBDT | 60 | 26 | 85.9 | True | 1635 | 0 |
| 200 | KPTSG | 60 | 23 | 86.9 | True | 1885 | 0 |
| 200 | MJFMX | 60 | 23 | 102.2 | True | 1885 | 0 |
| 200 | OUBDT | 60 | 22 | 84.2 | True | 1885 | 0 |

A-check at r200: recent >= 20 for every agent (23/23/22) PASS; max STI <= 600 and finite in every row (max 133.1) PASS. Median age of the last 50 forgotten items is still 0.

