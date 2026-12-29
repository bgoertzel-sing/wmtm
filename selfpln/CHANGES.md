# Changes since the version of 16 December 2026

All of these came out of trying the library on the working memory of an Omega agent (WMTM). The details are in
Section 1.4 of the paper and Section 5 of the WMTM document.

## Library: `lib_selfpln.metta`, version 1.2 (29 December 2026)

**Option `declarations-by-kind`, off by default.** `Truth_Declared` gives the truth of a declaration from the record of
earlier ones. With the option off it counts all declarations together, as before. With it on, each kind of declaration
has its own rate and borrows from the other kinds as far as kinds are alike. Nothing else in the library changed. The
rule is in `harness/results/wp4_kinds/RULE.md`, the tests of it in `REPORT.md` there. 12 library tests added (124).

## Library: `lib_selfpln.metta`, version 1.1

**Rule `retest` corrected.** It assumed that the old version did as well on the cases a rewrite changed as on all
cases, and so kept the old rate for the unchanged cases. Changed cases are not typical: in the trial the agent had a
needed note in view in 18 percent of all cases, but in 29 to 78 percent of those a change touched. With the old rule
the 90 percent intervals held 67 percent of the time instead of 89. The rule now has a fourth premise, the old
version's results on the changed cases,

    (Implication (Being v) (Implication (Not (As w S)) S))

and computes r' = r + d (q_new - q_old), where d is the changed share (truth function `Truth_Retest`). A knowledge
base that has only the new version's results on the changed cases gets no Retest answer any more; it gets Crossing.

**`FromLaw` near 0 and 1.** If a mean is closer to 0 or 1 than PLN's prior of one half allows at the given variance,
the strength is now 0 or 1, with the confidence at which the variance is right. One test value changed.

**Of several proofs, `SelfPLN.Ask` believes the narrowest, not the most confident.** Confidence measures spread
against the spread a mean allows, so of two equally precise beliefs the one nearer to one half is the more
confident. Choosing by confidence made the chainer pass over bad news: after a change, Crossing (which ignores the
judged changed cases) was believed over Retest whenever Retest moved the rate towards 0. Over a season of thirty
versions this let 90 percent intervals hold 85 percent of the time, and 66 percent for the worst version; with the
narrowest proof, 89 and 81. `SelfPLN.Query` chooses the same way. Strengths above 1, which PLN's inversion can
produce, never win. PLN's own reasoner (`PLN.Query`) still keeps the most confident result.

**The search no longer doubles its effort with every version.** An answer found on the way is reused whenever it
rests on nothing used since and everything that was out of bounds then still is. A history of thirty versions now
takes about 300 questions and under a second; before, four versions took more than a thousand. On the 2000 random
systems of the paper the answers are the same as with a fresh search for every question. Measure it with
`library/selfpln_effort.py`.

**Chains may be 40 rules deep** unless another depth is given (was 12, which silently cut long histories short).

**Smaller fixes.** What holds of a version where it differs from another, `(Implication (Not (As x S)) S)`, is no
longer carried over to other versions as if it were a law. A version is never asked whether it does what it does
itself. Links that have been measured are not looked for by way of detours. PLN is imported at a fixed revision
(`ab458c96c8c5500175545cca4960216bf4bbe43c`) everywhere.

**Tests.** 112 (were 94), among them new ones for Retest with both premises, for the choice between proofs
(`badnews`), and for a history of thirty versions (`life`). `library/run_tests.py` runs them.

## Paper

Revised 17 December. New: Section 1.4 (changes), Section 6.2 (systems that remember: a self-state has to include the
memory, and going back does not restore the old self), a warning against Crossing for single facts, Proposition 7.9
and Example 7.10 for the corrected Retest, Table 11 (Retest in simulation), Section 8.6 (first trial on an agent's
memory), a note on counting cases by conversation, and in Section 10 the reasons for choosing the narrowest proof and
how the search reuses answers. The numbers on long chains were computed again with the final library.

## New

The WMTM document, with nine experiments and guidance for coding agents, and the harness in `harness/`.
