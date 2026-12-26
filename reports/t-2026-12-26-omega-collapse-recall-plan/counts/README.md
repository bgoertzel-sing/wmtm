# Counting scripts behind RECALL_PLAN.md

Kept as a record of how each figure was counted. Unlike scripts/, they are not packaged for a rerun: paths are fixed to this machine, and they read kept replay stores and candidate lists that are not in the repository.

- i29_nolabel_A.py, i30_d2g_A.py: recall lists with the speaker label removed; mode `asis` is the known answer
- final_A.py, i18_onescore_A.py, i27_fill_A.py, own10_A.py, i16_neutral_A.py, tables_A.py: the label-free tables
- reject_neutral_A.py, neutral_A.py, i15_neutral_A.py, i1_compete.py, i2_*.py, i3_score.py: ideas counted earlier, label still embedded
- i12, i24, i25: excerpt, turn-order and scorer-line checks
- time_enc_A.py, quant_pc_A.py, cost_A.py: cost
- i33_enc_A.py: i29_nolabel_A.py plus the two licensed int8 encoders; rule2_lic.py applies the encoder rule to its counts; time_lic_A.py times them
