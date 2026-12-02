# Evidence bundle: t-2026-12-01-wmtm-rebase-m03-scrub

Added after review 1 (reviewer.sol, needs_information): the reviewer could not open
`/srv/hive-evidence/t-2026-12-01-wmtm-rebase-m03-scrub` on pop-os. This directory is a byte copy of that
whole evidence directory (all 72 files in its `SHA256SUMS`, plus REPORT.md and tools/), so it travels
with the branch and can be checked without access to pop-os.

- `SHA256SUMS`: the original manifest, byte-identical to `../EVIDENCE_SHA256SUMS` committed in c496a75.
- `out/`: the final frozen R1-R3 runs (switch off: main 7c53db1 = `*.main.off`, rebased = `*.rb.off`;
  switch on: rebased = `*.rb.on`, PR 69 head be2a272 = `*.m03.on`). `rev1/`: the first round (first
  resolution a23f51a), kept because it shows the repeated writes that 62b806b fixed.
- `compare.out`, `tools/compare.py`: the comparison; `VERIFY.sh` recomputes it from `out/` and checks the
  manifest and the byte identities.
- Contents are ids, counts and sha256 only. The no-note-text check (tools/notext_check.py, 40-char windows of
  every touched journal note and conclusion) was re-run over every file of this bundle: 73 files, 0 with text.

## Frozen inputs (private, not copied; identified by sha256)

The states and journal contain note text, so they stay in the private M-03 directory on pop-os. A rerun of
`tools/run_all.sh` needs them; the outputs above are what it produced.

| input | sha256 |
|---|---|
| R1 live-copy-20261127T0140Z | 1143609573ae0788efd9a44e0b7f00c509745c7619cc514be5626ee7c69bf4a1 |
| R2 backup-wmtm-switch-20261114T1616Z | 5e4ad7b25ef3edc4b46ae733e49a5d79170bc3434089e74b2ea7649a0a17c3db |
| R3 live-copy-20261130T2022Z | a37e3f59beaafe4a5796451e91bc8f03fef7fb93a09a83bb9b71483489bfeb39 |
| journal-20261130T2022Z.metta | 59e179eb236ec60a174e53b074f94206cfcb9260e9ca7e46d073b693031b219c |
| S1 runs r1/all/admit.json | fda3fb1c3ee7cf1a9ac1b491c218826f3758d643f420a7f95788afaba8a3e443 |
| S1 runs r2/all/admit.json | cbdf1a2958547320f428770385c9e2851667823e046e1293e2f90dc3f6a0816b |
| S1 runs r3/all/admit.json | e07d40c5170f389ef7605c4afc0cefa4fff88b131a9e858b7d6e762301f90222 |
| S1 runs A0/all/admit.json | 102c3142b9bef2986db415a338f44d1c7c5bcbe2aa2371aa9a42f36eb2f6dd7f |
| S1 runs A1/all/admit.json | ab5a8c6ae151856c7ceb09e3732c829c777a63ecdcd780c966e8c30b0a0c2bec |
| tools/m03_replay.py (be2a272) | 048a5f4a86737c0aa57caef310f6cc907041c81af1b9bf1f97fbe5f2d01f0f55 |

Trees: main 7c53db1c725c8ec86a8aa9326ec5f9aa8e125104, PR 69 be2a2724fb33f35d311094e64bb3b37fbc7c1cd3,
rebased 62b806b (report commit c496a759d1ee).
