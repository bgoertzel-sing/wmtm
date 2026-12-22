# Flag-off baseline replays (wmtm eb34fb6 + this branch, wm_turnover off)

Source transcripts: omega-collapse dev6 runs (not copied here; sha256 prefix 'tx' below). Last row per agent. ids = sha256 of WM item ids.

```
off_R_s0.json      FDDCU r200 recent 3/60 maxSTI 491.5 finite True forget None ids b8793a68673f tx ad359a138fd9
off_R_s0.json      KXBZM r200 recent 2/60 maxSTI 239.8 finite True forget None ids d0f27fc68486 tx ad359a138fd9
off_R_s0.json      XVZJX r200 recent 0/60 maxSTI 306.4 finite True forget None ids df9c5bfb1b26 tx ad359a138fd9
off_R_s1.json      KPTSG r200 recent 1/25 maxSTI 68.0 finite True forget 12 ids bc5cc0fd7977 tx 5a73724a1b1d
off_R_s1.json      MJFMX r200 recent 1/25 maxSTI 65.0 finite True forget 9 ids e660428b54e4 tx 5a73724a1b1d
off_R_s1.json      OUBDT r200 recent 1/25 maxSTI 62.9 finite True forget 14 ids 4c7731baba94 tx 5a73724a1b1d
off_D2g_s0.json    FDDCU r200 recent 2/60 maxSTI 352.6 finite True forget 0 ids ebcb682db803 tx 694b6aa879a0
off_D2g_s0.json    KXBZM r200 recent 4/60 maxSTI 332.4 finite True forget 0 ids 387107578d30 tx 694b6aa879a0
off_D2g_s0.json    XVZJX r200 recent 3/60 maxSTI 327.6 finite True forget 0 ids 3068e6b5e8f6 tx 694b6aa879a0
off_D2g_s1.json    KPTSG r200 recent 4/60 maxSTI 461.5 finite True forget 23 ids 2363ad8fcb03 tx d109206dfd29
off_D2g_s1.json    MJFMX r200 recent 4/60 maxSTI 465.4 finite True forget 32 ids 6f262f706a6b tx d109206dfd29
off_D2g_s1.json    OUBDT r200 recent 4/60 maxSTI 432.5 finite True forget 18 ids edda003986e6 tx d109206dfd29
```

## s1_oa transcripts (WMTM-only replay; not counted as F4 reproduction)
results/s1_oa/runs/{A0_s0,A0_s1,canary_A0b} are arm A0 with `memory_provider: None` (omega_run.json), so WMTM did not run in those harness runs and F4 cannot be observed in them directly. All records have `move: null`, so every main turn's query is the previous record's text.
A0_s0 (1671 records, 200 rounds) and A0_s1 (1791 records, 200 rounds) are replayed through WMTM in the same order the harness uses, flag off and flag on, one at a time (t2_scratch/s1oa_chain.sh). The question these replays answer is what WMTM would have done on these dialogues. canary_A0b is excluded because it has only 2 rounds.
### s1oa_off_A0_s0

- transcript sha256: 05f23742cb3fd942f9ce5da14849393d7cb576fbdf80c50df54b0aba35ff402e, records: 1671
- result json sha256: 5ebe22654141cb480255cd7ce32370e7e6373e7da606a3605b40e18e7777a177
- wall 5:01.15, max RSS 656360 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records |
|---|---|---|---|---|---|---|
| 50 | FDDCU | 7 | 0 | 17.3 | True | 0 |
| 50 | KXBZM | 7 | 0 | 17.3 | True | 0 |
| 50 | XVZJX | 7 | 0 | 18.8 | True | 0 |
| 100 | FDDCU | 16 | 0 | 14.5 | True | 1 |
| 100 | KXBZM | 15 | 0 | 14.5 | True | 0 |
| 100 | XVZJX | 10 | 0 | 17.3 | True | 0 |
| 150 | FDDCU | 18 | 0 | 38.3 | True | 3 |
| 150 | KXBZM | 16 | 0 | 10.2 | True | 2 |
| 150 | XVZJX | 12 | 0 | 17.3 | True | 0 |
| 200 | FDDCU | 17 | 0 | 14.5 | True | 7 |
| 200 | KXBZM | 16 | 0 | 15.9 | True | 5 |
| 200 | XVZJX | 14 | 0 | 17.3 | True | 0 |

### s1oa_off_A0_s1

- transcript sha256: 2115798a3bbe8eec6a5bb86a4f4d350a648972ff96ad6df65de310be44aeb802, records: 1791
- result json sha256: 88c555d05a99354ad12b0ab5fab07c255d3952fcee4c3aa6e5d788b248291d74
- wall 5:16.66, max RSS 646396 kB, exit 0

| round | agent | items | recent (last 20 rounds) | max STI | finite | forget records |
|---|---|---|---|---|---|---|
| 50 | KPTSG | 4 | 0 | 255.9 | True | 4 |
| 50 | MJFMX | 2 | 0 | 268.2 | True | 5 |
| 50 | OUBDT | 4 | 0 | 266.3 | True | 3 |
| 100 | KPTSG | 2 | 0 | 268.2 | True | 10 |
| 100 | MJFMX | 2 | 0 | 268.9 | True | 11 |
| 100 | OUBDT | 3 | 0 | 271.6 | True | 9 |
| 150 | KPTSG | 3 | 0 | 265.6 | True | 16 |
| 150 | MJFMX | 4 | 0 | 274.8 | True | 16 |
| 150 | OUBDT | 2 | 0 | 273.0 | True | 17 |
| 200 | KPTSG | 2 | 0 | 258.1 | True | 21 |
| 200 | MJFMX | 4 | 0 | 269.4 | True | 22 |
| 200 | OUBDT | 4 | 0 | 264.2 | True | 21 |

Flag-on replays of A0_s0 and A0_s1 on the final code are in flag_on.md. Earlier flag-on tables from superseded code were removed from this file.
