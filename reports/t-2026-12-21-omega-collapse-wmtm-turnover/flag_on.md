# Flag-on replays (WMTM_WM_TURNOVER=1), every agent

Config: wm_turnover on, wm_turnover_recent=3 and wm_turnover_grace=30 (defaults), final code (fix 7). Replay tool tools/omega_turnover_replay.py, harness at omega 43b0b76. Serial, single process. A0 runs had no WMTM in their omega run (memory_provider None), so theirs is a WMTM-only replay of the transcript.

Short stays: with the flag on, most evicted items were in working memory for 3 cycles or less (last 500 forget records per agent). See README.md, Limits, before any decision on live use.

## A0_s1

- transcript sha256: 2115798a3bbe8eec6a5bb86a4f4d350a648972ff96ad6df65de310be44aeb802, records: 1791
- result json sha256: 61ae7debb68501f33da9d9042b8fc0b56d2cd7ceea8a1fc7d0351861c83643ab (f3_on_A0_s1.json)
- wall 35:24.00, max RSS 1095208 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age | age0 & STI<=10 forgets |
|---|---|---|---|---|---|---|---|---|
| 100 | KPTSG | 60 | 38 | 236.9 | True | 924 | 2 | 0 |
| 100 | MJFMX | 60 | 38 | 238.0 | True | 924 | 3 | 0 |
| 100 | OUBDT | 60 | 45 | 244.0 | True | 924 | 2 | 0 |
| 150 | KPTSG | 60 | 40 | 238.2 | True | 1424 | 2 | 0 |
| 150 | MJFMX | 60 | 41 | 245.4 | True | 1414 | 5 | 0 |
| 150 | OUBDT | 60 | 41 | 242.8 | True | 1424 | 6 | 0 |
| 175 | KPTSG | 60 | 33 | 235.5 | True | 1674 | 3 | 0 |
| 175 | MJFMX | 60 | 31 | 240.7 | True | 1664 | 3 | 0 |
| 175 | OUBDT | 60 | 41 | 243.2 | True | 1674 | 3 | 0 |
| 200 | KPTSG | 60 | 26 | 232.1 | True | 1924 | 4 | 0 |
| 200 | MJFMX | 60 | 38 | 243.4 | True | 1914 | 2 | 0 |
| 200 | OUBDT | 60 | 36 | 228.2 | True | 1924 | 2 | 0 |

A-check at r200: recent >= 20 every agent (26/38/36) PASS; max STI <= 600 and finite (232.1/243.4/228.2) PASS

## A0_s0

- transcript sha256: 05f23742cb3fd942f9ce5da14849393d7cb576fbdf80c50df54b0aba35ff402e, records: 1671
- result json sha256: 8bcefaacbc1c31abef1916f72f8a9a4985cfc5adc53e100e81406914a62163ab (f4_on_A0_s0.json)
- wall 33:26.48, max RSS 1016088 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age | age0 & STI<=10 forgets |
|---|---|---|---|---|---|---|---|---|
| 100 | FDDCU | 60 | 50 | 203.4 | True | 919 | 4 | 0 |
| 100 | KXBZM | 60 | 52 | 185.4 | True | 919 | 3 | 0 |
| 100 | XVZJX | 60 | 49 | 196.1 | True | 919 | 2 | 0 |
| 150 | FDDCU | 60 | 33 | 203.7 | True | 1419 | 3 | 0 |
| 150 | KXBZM | 60 | 32 | 213.1 | True | 1409 | 2 | 0 |
| 150 | XVZJX | 60 | 31 | 208.0 | True | 1409 | 2 | 0 |
| 175 | FDDCU | 60 | 22 | 205.4 | True | 1669 | 2 | 0 |
| 175 | KXBZM | 60 | 35 | 193.1 | True | 1659 | 2 | 0 |
| 175 | XVZJX | 60 | 25 | 215.5 | True | 1659 | 2 | 0 |
| 200 | FDDCU | 60 | 26 | 220.7 | True | 1919 | 2 | 0 |
| 200 | KXBZM | 60 | 32 | 204.1 | True | 1909 | 3 | 0 |
| 200 | XVZJX | 60 | 31 | 215.5 | True | 1909 | 2 | 0 |

A-check at r200: recent >= 20 every agent (26/32/31) PASS; max STI <= 600 and finite (220.7/204.1/215.5) PASS

## R_s1

- transcript sha256: 5a73724a1b1d1fd4411405a1cf352656b715610b225a32ac838a2a1d71ab0739, records: 688
- result json sha256: cb7542dfd05af4f0f206dc5f8d9970d525e346b59180b8aac9eb1813c3859a6c (f4_on_R_s1.json)
- wall 19:49.82, max RSS 861244 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age | age0 & STI<=10 forgets |
|---|---|---|---|---|---|---|---|---|
| 100 | KPTSG | 60 | 36 | 82.7 | True | 883 | 3 | 0 |
| 100 | MJFMX | 60 | 39 | 92.0 | True | 883 | 2 | 0 |
| 100 | OUBDT | 60 | 28 | 91.1 | True | 882 | 2 | 0 |
| 150 | KPTSG | 60 | 35 | 74.7 | True | 1383 | 4 | 0 |
| 150 | MJFMX | 60 | 34 | 80.9 | True | 1383 | 3 | 0 |
| 150 | OUBDT | 60 | 29 | 81.2 | True | 1382 | 3 | 0 |
| 175 | KPTSG | 60 | 32 | 81.2 | True | 1633 | 3 | 0 |
| 175 | MJFMX | 60 | 32 | 74.5 | True | 1633 | 3 | 0 |
| 175 | OUBDT | 60 | 34 | 74.1 | True | 1632 | 3 | 0 |
| 200 | KPTSG | 60 | 29 | 83.5 | True | 1883 | 3 | 0 |
| 200 | MJFMX | 60 | 33 | 83.1 | True | 1883 | 3 | 0 |
| 200 | OUBDT | 60 | 34 | 73.4 | True | 1882 | 2 | 0 |

A-check at r200: recent >= 20 every agent (29/33/34) PASS; max STI <= 600 and finite (83.5/83.1/73.4) PASS

## R_s0

- transcript sha256: ad359a138fd996a0a1a14c7aaf5ca94ebcfcebfb630bcb2af5e50234cf80f421, records: 627
- result json sha256: f264031ec7381bbca7fca724b3630c7965ad25c09a01b24fa8b6be5ff695c5dd (f4_on_R_s0.json)
- wall 17:14.70, max RSS 984444 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age | age0 & STI<=10 forgets |
|---|---|---|---|---|---|---|---|---|
| 100 | FDDCU | 60 | 34 | 77.8 | True | 803 | 3 | 0 |
| 100 | KXBZM | 60 | 30 | 80.6 | True | 804 | 3 | 0 |
| 100 | XVZJX | 60 | 38 | 71.4 | True | 804 | 3 | 0 |
| 150 | FDDCU | 60 | 36 | 84.6 | True | 1303 | 2 | 0 |
| 150 | KXBZM | 60 | 36 | 90.0 | True | 1304 | 3 | 0 |
| 150 | XVZJX | 60 | 42 | 78.0 | True | 1304 | 2 | 0 |
| 175 | FDDCU | 60 | 37 | 83.4 | True | 1553 | 3 | 0 |
| 175 | KXBZM | 60 | 34 | 83.9 | True | 1554 | 3 | 0 |
| 175 | XVZJX | 60 | 33 | 75.5 | True | 1554 | 3 | 0 |
| 200 | FDDCU | 60 | 37 | 76.6 | True | 1803 | 3 | 0 |
| 200 | KXBZM | 60 | 37 | 75.3 | True | 1804 | 4 | 0 |
| 200 | XVZJX | 60 | 35 | 74.6 | True | 1804 | 2 | 0 |

A-check at r200: recent >= 20 every agent (37/37/35) PASS; max STI <= 600 and finite (76.6/75.3/74.6) PASS

## D2g_s0

- transcript sha256: 694b6aa879a0b872f79725728fb0979dc8e8adad217fa319a25bb588e9f7e6af, records: 691
- result json sha256: ae8531aa3f59ef5afdc250ba0babc29f69c8514f6b51008764107c5ab22e4276 (f4_on_D2g_s0.json)
- wall 28:29.88, max RSS 924560 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age | age0 & STI<=10 forgets |
|---|---|---|---|---|---|---|---|---|
| 100 | FDDCU | 60 | 34 | 88.8 | True | 855 | 1 | 0 |
| 100 | KXBZM | 60 | 36 | 86.9 | True | 854 | 3 | 0 |
| 100 | XVZJX | 60 | 41 | 94.4 | True | 855 | 2 | 0 |
| 150 | FDDCU | 60 | 31 | 77.9 | True | 1355 | 3 | 0 |
| 150 | KXBZM | 60 | 36 | 93.5 | True | 1354 | 2 | 0 |
| 150 | XVZJX | 60 | 43 | 91.5 | True | 1355 | 2 | 0 |
| 175 | FDDCU | 60 | 31 | 81.8 | True | 1605 | 2 | 0 |
| 175 | KXBZM | 60 | 26 | 88.3 | True | 1604 | 2 | 0 |
| 175 | XVZJX | 60 | 37 | 90.3 | True | 1605 | 2 | 0 |
| 200 | FDDCU | 60 | 41 | 84.1 | True | 1855 | 3 | 0 |
| 200 | KXBZM | 60 | 34 | 87.8 | True | 1854 | 3 | 0 |
| 200 | XVZJX | 60 | 33 | 86.0 | True | 1855 | 2 | 0 |

A-check at r200: recent >= 20 every agent (41/34/33) PASS; max STI <= 600 and finite (84.1/87.8/86.0) PASS

## D2g_s1

- transcript sha256: d109206dfd296cbabb4a8ad167a9745f97b4549d1dc0d8e535c384a7672c2f26, records: 934
- result json sha256: 8dff762514957c3fe046ba57a613d413fd391c10c76983de0ab7b4e7d7201065 (f4_on_D2g_s1.json)
- wall 39:41.28, max RSS 942572 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records | forget last50 median age | age0 & STI<=10 forgets |
|---|---|---|---|---|---|---|---|---|
| 100 | KPTSG | 60 | 37 | 111.2 | True | 865 | 3 | 0 |
| 100 | MJFMX | 60 | 28 | 88.6 | True | 885 | 3 | 0 |
| 100 | OUBDT | 60 | 34 | 100.6 | True | 885 | 2 | 0 |
| 150 | KPTSG | 60 | 25 | 117.8 | True | 1365 | 3 | 0 |
| 150 | MJFMX | 60 | 35 | 116.4 | True | 1385 | 3 | 0 |
| 150 | OUBDT | 60 | 31 | 103.7 | True | 1385 | 3 | 0 |
| 175 | KPTSG | 60 | 35 | 96.1 | True | 1615 | 2 | 0 |
| 175 | MJFMX | 60 | 34 | 103.2 | True | 1635 | 3 | 0 |
| 175 | OUBDT | 60 | 32 | 89.1 | True | 1635 | 2 | 0 |
| 200 | KPTSG | 60 | 33 | 84.8 | True | 1865 | 3 | 0 |
| 200 | MJFMX | 60 | 34 | 95.7 | True | 1885 | 2 | 0 |
| 200 | OUBDT | 60 | 31 | 81.2 | True | 1885 | 4 | 0 |

A-check at r200: recent >= 20 every agent (33/34/31) PASS; max STI <= 600 and finite (84.8/95.7/81.2) PASS
