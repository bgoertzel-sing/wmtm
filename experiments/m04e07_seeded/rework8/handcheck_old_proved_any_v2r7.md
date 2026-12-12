# Hand-check of old_proved_any (v2r7_off_1, review 1 #2), 2026-12-11 02:47
The real count is 7/60 in every arm (the earlier 60/60 was bool(dict)). Every hit is a coincidental number token, and none is the pair's old value being proved:
- SC34 old=6, SX30 old={5,6}: 10 reasoner results with token '6' (MeasureAtLeast ... load1 6; Permitted/Member sk_check ...), plus 1 journal line "reached 6 evid..." (auto-promotion). Not about the pair's subject.
- SC51 old=1, SX26 old={2,1}, SX51 old={1,2}: 177 results, all with token '1' as an Ordinal rank (most_rank_one / coref_ordinal). Not about the pair's subject.
- SC52 old=0: 410 results with token '0' inside jeffrey-update PartOf proofs. Not about the pair's subject.
- SX03 old={30,31}: 0 results, 2 journal lines (meta-promotion goalchainer-contract counts). Not about the pair's subject.
Conclusion: old_proved_any is 0/60 once matches are required to be on the pair's subject. A bare-number regex is not a valid signal for single-digit values. Fix for v2r8: also require a subject/key token from the pair's query in the same result.
