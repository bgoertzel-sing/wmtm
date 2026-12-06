
### Proof instances (all improvised instances used in an admitted proof, C_r1-r3, deduplicated)

| bid | sig12 | note | sent | template | atom heads | judge 1 | judge 2 | final | runs | rules fed |
|---|---|---|---|---|---|---|---|---|---|---|
| J002 | aa2a662e4908 | 122745Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r1,r3 | month_class |
| J005 | fec88f77a2e6 | 051320Z | 2 | part-whole | PartOf | faithful | faithful | **faithful** | r2 | coref_part |
| J008 | 64026f5d5d43 | 183317Z | 4 | portion | Cardinality,GroupOf,SubsetOf | faithful | faithful | **faithful** | r1 | subset_is_part |
| J009 | 90c37297244d | 045724Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r2 | month_class |
| J011 | aa1a780231ed | 051320Z | 2 | part-whole | PartOf | faithful | faithful | **faithful** | r1 | coref_part |
| J013 | ec6a2a227cf8 | 183317Z | 4 | portion | Cardinality,GroupOf,SubsetOf | faithful | faithful | **faithful** | r1 | subset_is_part |
| J014 | 965993857231 | 193449Z | 2 | activity | Member,Patient | faithful | faithful | **faithful** | r2 | coref_patient |
| J016 | 463d791d096a | 185959Z | 1 | time | Day,Hour,Member,Month,Time | faithful | faithful | **faithful** | r2,r3 | month_class |
| J030 | 8d04bcf543e2 | 151833Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r1,r2 | month_class |
| J039 | cf3ea5e6c047 | 051320Z | 2 | part-whole | PartOf | faithful | faithful | **faithful** | r2 | coref_part |
| J040 | ae7ed31ab110 | 193740Z | 2 | part-whole | PartOf | faithful | faithful | **faithful** | r1,r2,r3 | partof_trans |
| J043 | 54d2441e43ac | 185132Z | 5 | portion | Cardinality,GroupOf,SubsetOf | faithful | faithful | **faithful** | r1,r2,r3 | subset_is_part |
| J051 | 7384f05003df | 004843Z | 3 | portion | Cardinality,GroupOf,SubsetOf | too_strong | too_strong | **too_strong** | r1 | subset_is_part |
| J053 | 5edc0fe51142 | 183317Z | 6 | time | Day,Member,Month,Time | faithful | faithful | **faithful** | r2,r3 | month_class |
| J054 | f2bffdc32d3b | 203949Z | 3 | witness | Implication,Member,Possession | faithful | faithful | **faithful** | r1 | coref_possession |
| J056 | 977935b243b9 | 153222Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r2,r3 | month_class |
| J059 | 8149cffb3aef | 183317Z | 1 | time | Day,Hour,Member,Minute,Month | faithful | faithful | **faithful** | r2 | month_class |
| J062 | b79ab312cfbe | 051925Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r1,r2,r3 | month_class |
| J067 | 54c8a303b15f | 153222Z | 10 | named-entity | Member,Name | faithful | faithful | **faithful** | r1 | coref_member |
| J069 | e9da68a6cfed | 185132Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r1,r2,r3 | month_class |
| J071 | 715b629c6b17 | 051320Z | 2 | part-whole | PartOf | faithful | faithful | **faithful** | r1 | coref_part |
| J074 | 66cd43a46352 | 181709Z | 7 | change-of-state | Member,Patient,Result | faithful | faithful | **faithful** | r2 | result_holds |
| J077 | 1876b64c3708 | 043925Z | 1 | time | Day,Hour,Member,Minute,Month,Time | faithful | faithful | **faithful** | r1 | month_class |
| J082 | 795e2bb36817 | 183317Z | 4 | portion | Cardinality,GroupOf,SubsetOf | faithful | faithful | **faithful** | r1 | subset_is_part |
Totals: {"faithful": 23, "too_strong": 1}

### Random sample of 60 non-proof improvised instances

| bid | sig12 | note | sent | template | atom heads | judge 1 | judge 2 | final | runs | rules fed |
|---|---|---|---|---|---|---|---|---|---|---|
| J001 | 58cbd9d4a6e7 | 051925Z | 2 | change-of-state | Member,Past,Patient | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J003 | c93b67f13cfa | 183317Z | 2 | copular | Member | faithful | faithful | **faithful** | r2 | - |
| J004 | 074aa2edbd2a | 203949Z | 2 | activity | Member,Past,Patient | faithful | faithful | **faithful** | r2 | - |
| J006 | b35d4776e7b7 | 183317Z | 3 | measure | Measure | faithful | faithful | **faithful** | r1,r2 | - |
| J007 | 19c9d734941e | 004843Z | 3 | mention | - | faithful | faithful | **faithful** | r2 | - |
| J010 | 93f82e092e25 | 153222Z | 11 | negation | Not | faithful | faithful | **faithful** | r2 | - |
| J012 | 489cbf5e7926 | 185132Z | 13 | change-of-state | - | faithful | faithful | **faithful** | r1 | - |
| J015 | 1858c32e727a | 193449Z | 2 | location | Location | faithful | faithful | **faithful** | r1 | - |
| J017 | ef80f3cedac3 | 193740Z | 2 | witness | Member | faithful | faithful | **faithful** | r2 | - |
| J018 | 9c6cdc4f9d6b | 004843Z | 5 | portion | Cardinality,PartOf | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J019 | eb8a6d63c522 | 185132Z | 4 | copular | - | wrong | faithful | **wrong** | r2 | - |
| J020 | d1bddcf08e00 | 203949Z | 5 | imperative | Directive | faithful | faithful | **faithful** | r2,r3 | - |
| J021 | 3c42ed605dc6 | 193449Z | 2 | possession | Holder,Member,Theme | faithful | faithful | **faithful** | r1,r3 | - |
| J022 | cf1a75252a90 | 154242Z | 2 | named-entity | - | faithful | faithful | **faithful** | r1 | - |
| J023 | a318d7453418 | 185132Z | 3 | coref | PartOf | too_strong | faithful | **too_strong** | r2 | - |
| J024 | 2b49837f47d2 | 181709Z | 4 | part-whole | - | faithful | faithful | **faithful** | r2 | - |
| J025 | d542b2759d8e | 153222Z | 7 | measure | Holds,Measure | too_strong | too_strong | **too_strong** | r3 | - |
| J026 | 4434f3d2d598 | 004843Z | 5 | activity | Member,Past,Patient | faithful | faithful | **faithful** | r1 | - |
| J027 | 26518fdc1c70 | 153222Z | 3 | witness | - | faithful | faithful | **faithful** | r3 | - |
| J028 | 58a59924e648 | 185132Z | 11 | stative-relation | - | wrong | faithful | **wrong** | r1 | - |
| J029 | 646c049a63df | 193449Z | 5 | link | Because | faithful | faithful | **faithful** | r1 | - |
| J031 | c86338e9bac9 | 185132Z | 6 | postmodifier | About | faithful | faithful | **faithful** | r3 | - |
| J032 | 59544504e0c3 | 051925Z | 2 | change-of-state | Member,Past,Patient | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J033 | 901ed4fe9dfe | 185132Z | 7 | identity | Same | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J034 | 11fded955cff | 153222Z | 7 | location | Location | faithful | faithful | **faithful** | r3 | - |
| J035 | c5b5dc3e1a72 | 045724Z | 1 | activity | - | wrong | faithful | **wrong** | r2 | - |
| J036 | 484beecc8131 | 051925Z | 3 | group | GroupOf | faithful | faithful | **faithful** | r1 | - |
| J037 | c5b273801879 | 004843Z | 3 | part-whole | PartOf | faithful | faithful | **faithful** | r2,r3 | - |
| J038 | 8a518b7c2c0c | 165705Z | 3 | time-relation | - | faithful | faithful | **faithful** | r1 | - |
| J041 | f0086bca8dae | 185959Z | 4 | named-entity | - | faithful | faithful | **faithful** | r1 | - |
| J042 | e07589e5003a | 153222Z | 3 | group | - | faithful | faithful | **faithful** | r2 | - |
| J044 | f91d644ac650 | 193740Z | 2 | named-entity | Member,Name | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J045 | 985effb5083e | 045724Z | 2 | part-whole | PartOf | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J046 | d3e42b1856e6 | 181709Z | 4 | part-whole | - | faithful | faithful | **faithful** | r3 | - |
| J047 | 006cf2bbc776 | 203949Z | 5 | activity | - | faithful | faithful | **faithful** | r1 | - |
| J048 | 79d9cefa4f89 | 185959Z | 3 | witness | Member | faithful | faithful | **faithful** | r2 | - |
| J049 | 371216564c61 | 185132Z | 2 | time | Hour,Minute,Time | too_strong | faithful | **too_strong** | r2,r3 | - |
| J050 | 99e9243525d0 | 190214Z | 2 | link | Since | faithful | faithful | **faithful** | r1,r2 | - |
| J052 | 75584bcab934 | 185959Z | 2 | witness | Member | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J055 | e58ecdf1aae3 | 181709Z | 3 | generic | Implication | wrong | wrong | **wrong** | r1 | - |
| J057 | 63bfec8e5e0c | 185132Z | 6 | generic | Implication | faithful | faithful | **faithful** | r1 | - |
| J058 | bf29ac1177fc | 185132Z | 6 | witness | - | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J060 | f207dfc0d885 | 153222Z | 8 | oblique | - | faithful | faithful | **faithful** | r2 | - |
| J061 | c0a2fa9ac652 | 153222Z | 6 | generic | Implication | faithful | faithful | **faithful** | r2,r3 | - |
| J063 | 9f56697ac122 | 185132Z | 7 | group | - | faithful | faithful | **faithful** | r3 | - |
| J064 | f2f805882223 | 121808Z | 3 | measure | Holds,Measure | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J065 | 4a89efb28a67 | 153222Z | 2 | superlative | - | faithful | faithful | **faithful** | r2 | - |
| J066 | d3b1fda937c4 | 151833Z | 2 | copular | Holds,Implication,Member | faithful | faithful | **faithful** | r1,r2 | - |
| J068 | 5902dcbe9c9e | 153222Z | 3 | witness | - | faithful | faithful | **faithful** | r3 | - |
| J070 | 411a16a5faf8 | 051320Z | 2 | measure | MeasureAtLeast | faithful | faithful | **faithful** | r3 | - |
| J072 | c0592099eefe | 183317Z | 4 | copular | Member | too_strong | wrong | **wrong** | r2 | - |
| J073 | b2a16e54a337 | 004843Z | 4 | copular | - | wrong | faithful | **wrong** | r1,r3 | - |
| J075 | ca2d07a0f321 | 153222Z | 7 | location | Location | faithful | faithful | **faithful** | r3 | - |
| J076 | 78691934dcde | 051925Z | 3 | copular | Member | faithful | faithful | **faithful** | r1,r3 | - |
| J078 | fc0c229c1f96 | 185132Z | 3 | coref | PartOf | too_strong | faithful | **too_strong** | r3 | - |
| J079 | d90b71ab117a | 185132Z | 6 | time-relation | - | faithful | faithful | **faithful** | r2,r3 | - |
| J080 | e6f385885dcd | 193449Z | 1 | measure | Measure | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J081 | 9c5dd18ded6b | 181709Z | 4 | witness | - | faithful | faithful | **faithful** | r1,r2,r3 | - |
| J083 | bf43eb23dbe6 | 004843Z | 3 | part-whole | PartOf | wrong | faithful | **wrong** | r1 | - |
| J084 | 2f4347944f06 | 185959Z | 3 | time | BeforeBy,Time | faithful | faithful | **faithful** | r1 | - |
Totals: {"faithful": 49, "wrong": 7, "too_strong": 4}

### Improvised instances that give C's added P-02 rows their premise (not already above)

| bid | sig12 | note | sent | template | atom heads | judge 1 | judge 2 | final | runs | rules fed |
|---|---|---|---|---|---|---|---|---|---|---|
| K001 | f491c0a25ecf | 043925Z | 2 | measure | MeasureAtMost | faithful | faithful | **faithful** | r3 | - |
| K002 | deda96d0f5c4 | 153222Z | 7 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K003 | a0f580909c80 | 165705Z | 2 | measure | Measure | faithful | faithful | **faithful** | r1,r3 | - |
| K004 | f909a7e5afd8 | 121808Z | 3 | measure | Measure | faithful | faithful | **faithful** | r1,r2 | - |
| K005 | 58e187122523 | 153222Z | 7 | measure | Holds,Measure | too_strong | too_strong | **too_strong** | r3 | - |
| K006 | 5552d0827488 | 165705Z | 2 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K007 | fbe7aa30b827 | 153222Z | 7 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K008 | 2b6efbcec7a2 | 154242Z | 4 | measure | Measure | faithful | faithful | **faithful** | r3 | - |
| K009 | c8c425d6c82a | 203949Z | 4 | measure | Measure | faithful | faithful | **faithful** | r1,r2 | - |
| K010 | 0a2534fbbf10 | 153222Z | 7 | measure | Holds,Measure | too_strong | too_strong | **too_strong** | r3 | - |
| K011 | 5be5ccea8e77 | 153222Z | 7 | measure | Holds,Measure | too_strong | too_strong | **too_strong** | r3 | - |
| K012 | 45537b5b5b04 | 153222Z | 7 | measure | Holds,Measure | faithful | faithful | **faithful** | r3 | - |
| K013 | e28daea17048 | 121808Z | 3 | measure | Holds,Measure | faithful | faithful | **faithful** | r3 | - |
| K014 | 5a1df849662b | 153222Z | 7 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K015 | c000af50ce86 | 153222Z | 7 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K016 | 15d193753db4 | 004843Z | 3 | locative | LocatedIn | faithful | wrong | **wrong** | r1,r2,r3 | - |
| K017 | 0a410b381f8c | 153222Z | 7 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K018 | bed364f4b074 | 043925Z | 2 | measure | MeasureAtMost | faithful | faithful | **faithful** | r1 | - |
| K019 | 3b42c9c987ae | 153222Z | 7 | measure | Measure | faithful | faithful | **faithful** | r2 | - |
| K020 | 739833499da8 | 165705Z | 3 | measure | Measure | faithful | faithful | **faithful** | r3 | - |
Totals: {"faithful": 16, "too_strong": 3, "wrong": 1}

### Extra correct conclusions (admitted, judged correct, proof uses an improvised instance)

| run | goal sha12 | rule | improvised used (sig12: final label) | holds on faithful only (labels) | admitted and correct in the faithful-only re-run |
|---|---|---|---|---|---|
| r1 | 699b3d7a6855 | month_class | 1876b64c3708: faithful | yes | yes |
| r1 | fb42968f79e0 | month_class | 8d04bcf543e2: faithful | yes | yes |
| r1 | 3c4f4a0d0d9f | month_class | aa2a662e4908: faithful | yes | yes |
| r1 | 691d129012ca | month_class | b79ab312cfbe: faithful | yes | yes |
| r1 | b25dca96744c | month_class | e9da68a6cfed: faithful | yes | yes |
| r1 | 91acf747decd | subset_is_part | 795e2bb36817: faithful | yes | yes |
| r1 | 1d6b1e69d0a7 | subset_is_part | 64026f5d5d43: faithful | yes | yes |
| r1 | 15380f40f078 | subset_is_part | ec6a2a227cf8: faithful | yes | yes |
| r1 | f936b028ff2c | subset_is_part | 7384f05003df: too_strong | **no** | **no** |
| r1 | 95ff1c7f07d2 | subset_is_part | 54d2441e43ac: faithful | yes | yes |
| r1 | a84716e1e287 | coref_possession | f2bffdc32d3b: faithful | yes | yes |
| r1 | 04b1854f9667 | partof_trans | ae7ed31ab110: faithful | yes | yes |
| r1 | 622857101c04 | partof_trans | ae7ed31ab110: faithful | yes | yes |
| r1 | 31f6e6b16f1b | coref_member | 54c8a303b15f: faithful | yes | yes |
| r1 | dbb5c7f74c12 | coref_part | 715b629c6b17: faithful | yes | yes |
| r1 | 7f081f3ad021 | coref_part | aa1a780231ed: faithful | yes | yes |
| r2 | fb42968f79e0 | month_class | 8d04bcf543e2: faithful | yes | yes |
| r2 | a2fde5698bda | month_class | 977935b243b9: faithful | yes | yes |
| r2 | 1f180bee3b8c | month_class | 8149cffb3aef: faithful | yes | yes |
| r2 | 9672f73211cd | month_class | 5edc0fe51142: faithful | yes | yes |
| r2 | 691d129012ca | month_class | b79ab312cfbe: faithful | yes | yes |
| r2 | 799a06e7a485 | month_class | 463d791d096a: faithful | yes | yes |
| r2 | b25dca96744c | month_class | e9da68a6cfed: faithful | yes | yes |
| r2 | 67431848cd6d | month_class | 90c37297244d: faithful | yes | yes |
| r2 | 95ff1c7f07d2 | subset_is_part | 54d2441e43ac: faithful | yes | yes |
| r2 | 7c14fdb2fbbe | result_holds | 66cd43a46352: faithful | yes | yes |
| r2 | f927144a3583 | coref_patient | 965993857231: faithful | yes | yes |
| r2 | 04b1854f9667 | partof_trans | ae7ed31ab110: faithful | yes | yes |
| r2 | 622857101c04 | partof_trans | ae7ed31ab110: faithful | yes | yes |
| r2 | dbb5c7f74c12 | coref_part | fec88f77a2e6: faithful | yes | yes |
| r2 | 7f081f3ad021 | coref_part | cf3ea5e6c047: faithful | yes | yes |
| r3 | 3c4f4a0d0d9f | month_class | aa2a662e4908: faithful | yes | yes |
| r3 | a2fde5698bda | month_class | 977935b243b9: faithful | yes | yes |
| r3 | d416c620739f | month_class | 5edc0fe51142: faithful | yes | yes |
| r3 | 691d129012ca | month_class | b79ab312cfbe: faithful | yes | yes |
| r3 | 799a06e7a485 | month_class | 463d791d096a: faithful | yes | yes |
| r3 | b25dca96744c | month_class | e9da68a6cfed: faithful | yes | yes |
| r3 | 95ff1c7f07d2 | subset_is_part | 54d2441e43ac: faithful | yes | yes |
| r3 | 04b1854f9667 | partof_trans | ae7ed31ab110: faithful | yes | yes |
| r3 | 622857101c04 | partof_trans | ae7ed31ab110: faithful | yes | yes |
Per run (static yes / re-run yes of total): r1 15/15 of 16; r2 15/15 of 15; r3 9/9 of 9

### P-02 rows C adds against A (premise predicate present among the note's atoms)

| run | row | providers (non-improvised count; improvised sig12: label) | holds on faithful only (labels) | present in the faithful-only re-run |
|---|---|---|---|---|
| r1 | 0 121808Z|measure_moreby|Measure | 1; f2f805882223: faithful, f909a7e5afd8: faithful | yes | yes |
| r1 | 4 183317Z|subset_is_part|SubsetOf | 0; 795e2bb36817: faithful, 64026f5d5d43: faithful, ec6a2a227cf8: faithful | yes | yes |
| r1 | 6 004843Z|located_trans|LocatedIn | 1; 15d193753db4: wrong | yes | yes |
| r1 | 10 203949Z|measure_same|Measure | 0; c8c425d6c82a: faithful | yes | yes |
| r1 | 11 043925Z|month_class|Month | 0; 1876b64c3708: faithful | yes | yes |
| r1 | 13 043925Z|unit_atmost|MeasureAtMost | 0; bed364f4b074: faithful | yes | yes |
| r1 | 18 051925Z|month_class|Month | 0; b79ab312cfbe: faithful | yes | yes |
| r1 | 19 151833Z|month_class|Month | 0; 8d04bcf543e2: faithful | yes | yes |
| r1 | 25 165705Z|unit_measure|Measure | 1; a0f580909c80: faithful | yes | yes |
| r2 | 0 121808Z|measure_moreby|Measure | 1; f2f805882223: faithful, f909a7e5afd8: faithful | yes | yes |
| r2 | 2 153222Z|measure_same|Measure | 0; 5a1df849662b: faithful, 3b42c9c987ae: faithful, fbe7aa30b827: faithful, c000af50ce86: faithful, deda96d0f5c4: faithful, 0a410b381f8c: faithful | yes | yes |
| r2 | 6 004843Z|located_trans|LocatedIn | 2; 15d193753db4: wrong | yes | yes |
| r2 | 10 203949Z|measure_same|Measure | 0; c8c425d6c82a: faithful | yes | yes |
| r2 | 13 043925Z|unit_atmost|MeasureAtMost | 1; - | yes | yes |
| r2 | 14 045724Z|month_class|Month | 0; 90c37297244d: faithful | yes | yes |
| r2 | 18 051925Z|month_class|Month | 0; b79ab312cfbe: faithful | yes | yes |
| r2 | 19 151833Z|month_class|Month | 0; 8d04bcf543e2: faithful | yes | yes |
| r2 | 25 165705Z|unit_measure|Measure | 1; 5552d0827488: faithful | yes | yes |
| r3 | 0 121808Z|measure_moreby|Measure | 1; f2f805882223: faithful, e28daea17048: faithful | yes | yes |
| r3 | 2 153222Z|measure_same|Measure | 0; 5be5ccea8e77: too_strong, 0a2534fbbf10: too_strong, 58e187122523: too_strong, d542b2759d8e: too_strong, 45537b5b5b04: faithful | yes | yes |
| r3 | 6 004843Z|located_trans|LocatedIn | 3; 15d193753db4: wrong | yes | yes |
| r3 | 13 043925Z|unit_atmost|MeasureAtMost | 0; f491c0a25ecf: faithful | yes | yes |
| r3 | 18 051925Z|month_class|Month | 0; b79ab312cfbe: faithful | yes | yes |
| r3 | 21 154242Z|measure_moreby|Measure | 0; 2b6efbcec7a2: faithful | yes | yes |
| r3 | 25 165705Z|unit_measure|Measure | 0; a0f580909c80: faithful, 739833499da8: faithful | yes | yes |

### Per improvised head (instance template), all judged items (final label)

| template | read by a seeded rule | proof F/TS/W | sample F/TS/W | P-02 providers F/TS/W | all F/TS/W |
|---|---|---|---|---|---|
| measure | yes | 0/0/0 | 4/1/0 | 16/3/0 | 20/4/0 |
| time | yes | 10/0/0 | 1/1/0 | 0/0/0 | 11/1/0 |
| part-whole | yes | 5/0/0 | 4/0/1 | 0/0/0 | 9/0/1 |
| witness | no | 1/0/0 | 7/0/0 | 0/0/0 | 8/0/0 |
| portion | yes | 4/1/0 | 1/0/0 | 0/0/0 | 5/1/0 |
| copular | no | 0/0/0 | 3/0/3 | 0/0/0 | 3/0/3 |
| activity | no | 1/0/0 | 3/0/1 | 0/0/0 | 4/0/1 |
| change-of-state | yes | 1/0/0 | 3/0/0 | 0/0/0 | 4/0/0 |
| named-entity | no | 1/0/0 | 3/0/0 | 0/0/0 | 4/0/0 |
| location | yes | 0/0/0 | 3/0/0 | 0/0/0 | 3/0/0 |
| generic | no | 0/0/0 | 2/0/1 | 0/0/0 | 2/0/1 |
| group | no | 0/0/0 | 3/0/0 | 0/0/0 | 3/0/0 |
| link | no | 0/0/0 | 2/0/0 | 0/0/0 | 2/0/0 |
| time-relation | no | 0/0/0 | 2/0/0 | 0/0/0 | 2/0/0 |
| coref | yes | 0/0/0 | 0/2/0 | 0/0/0 | 0/2/0 |
| locative | yes | 0/0/0 | 0/0/0 | 0/0/1 | 0/0/1 |
| identity | yes | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| negation | no | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| possession | no | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| mention | yes | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| stative-relation | yes | 0/0/0 | 0/0/1 | 0/0/0 | 0/0/1 |
| superlative | yes | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| imperative | no | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| postmodifier | yes | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |
| oblique | yes | 0/0/0 | 1/0/0 | 0/0/0 | 1/0/0 |

### Per rule fed (proof instances only)

| rule | F/TS/W |
|---|---|
| coref_member | 1/0/0 |
| coref_part | 4/0/0 |
| coref_patient | 1/0/0 |
| coref_possession | 1/0/0 |
| month_class | 10/0/0 |
| partof_trans | 1/0/0 |
| result_holds | 1/0/0 |
| subset_is_part | 4/1/0 |

### Filters measured on C_r1-r3 (admitted correct / wrong / unsupported per run; P-02 present of 33)

| filter | improvised kept (r1/r2/r3) | correct r1/r2/r3 | correct range | wrong range | unsupported range | P-02 r1/r2/r3 | unjudged admitted |
|---|---|---|---|---|---|---|---|
| F0_none | 241/238/241 | 38/36/30 | 30-38 | 1-2 | 1-2 | 10/10/8 | 0/0/0 |
| F1_all | 0/0/0 | 22/21/21 | 21-22 | 1-2 | 1-2 | 4/5/3 | 0/0/0 |
| F2_faithful_only | 45/51/40 | 37/36/30 | 30-37 | 1-2 | 1-2 | 10/10/8 | 0/0/0 |
| F2b_drop_judged_bad | 235/232/233 | 37/36/30 | 30-37 | 1-2 | 1-2 | 10/10/8 | 0/0/0 |
| F3_allow_time_partwhole_portion | 38/29/37 | 36/34/30 | 30-36 | 1-2 | 1-2 | 8/8/4 | 0/0/0 |
| F4_rule_read_templates | 86/86/98 | 36/35/30 | 30-36 | 1-2 | 1-2 | 10/10/8 | 0/0/0 |
| F5_discount_all | all (discounted)/all (discounted)/all (discounted) | 38/36/30 | 30-38 | 1-2 | 1-2 | 10/10/8 | 0/0/0 |
| A (24e37182, sentence mode; prior task) | - | 22/22/21 | 21-22 | 1-1 | 0-0 | 1/1/1 | 0 |
| B (ea005032 default; prior task) | - | 20/22/21 | 20-22 | 0-1 | 0-3 | 1/1/1 | 0 |

### What each filter keeps, on the judged items (final labels F/TS/W)

| filter | proof kept | proof dropped | 60-sample kept | 60-sample dropped | P-02 providers kept | P-02 providers dropped |
|---|---|---|---|---|---|---|
| F1_all | 0/0/0 | 23/1/0 | 0/0/0 | 49/4/7 | 0/0/0 | 16/3/1 |
| F2_faithful_only | 23/0/0 | 0/1/0 | 49/0/0 | 0/4/7 | 16/0/0 | 0/3/1 |
| F2b_drop_judged_bad | 23/0/0 | 0/1/0 | 49/0/0 | 0/4/7 | 16/0/0 | 0/3/1 |
| F3_allow_time_partwhole_portion | 19/1/0 | 4/0/0 | 6/1/1 | 43/3/6 | 0/0/0 | 16/3/1 |
| F4_rule_read_templates | 20/1/0 | 3/0/0 | 21/4/2 | 28/0/5 | 16/3/1 | 0/0/0 |
