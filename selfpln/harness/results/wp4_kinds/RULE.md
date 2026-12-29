# Declarations scored by kind: the rule and the forecast

Task t-2026-12-29-selfpln-declarations-by-kind. Committed before any code of the option was written.
Changes after this commit are listed at the end, with reasons; the text above that list stays as committed.

**Seen before writing this.** WP4's report and its stored v1.1 output, including declarations right by kind and the
margins step by step. The WP4 histories suggested the change, so their rerun is descriptive, not a confirmation.
No answer of the new rule had been computed on any data.

## 1. The rule

v1.1 enters every declaration with one rate: (Counted right total) over all declarations on record. The option
enters a declaration of kind K with a rate for K. Kinds are WP4's codes (PREREG.md section 5), as they stand; what
counts as right, and when a declaration enters the record, are unchanged.

1. **One kind.** The declarations of kind i on record, grouped by history, are worth (k_i, n_i): rate p_i = right / total,
   n_i the effective number of appendix A.8 with the history as the unit. If they all come from one history, how much
   histories differ can't be estimated, and n_i = 1. A declaration shared by several histories counts once, under the
   first of them by name (as in WP4).
2. **How much kinds differ.** Over the G kinds with a record, K included: q = sum k_i / sum n_i, and
   t2 = max(0, variance of the p_i (divisor G-1) - mean of q(1-q)/n_i). This is A.8 again, with the kind as the unit.
3. **Fallback.** The other kinds, G' of them, have rate p0 = sum k_i / N and N = sum n_i. For K they are worth
   n0 = q(1-q) / (q(1-q)/N + t2/G' + t2), the last t2 because K itself differs from the average kind.
   If q is 0 or 1, n0 = N (A.8's convention).
4. **Together.** K's declarations are entered as (Counted (k_K + p0 n0) (n_K + n0)).
5. **Too little to compare kinds.** With fewer than two kinds on record: v1.1's count over all declarations.
   With no declaration on record: nothing is entered, as in v1.1.

So a kind with no record gets the others' rate with little weight if kinds differ much; a kind with a long record
gets its own rate. If kinds don't differ measurably, the rule comes close to v1.1. There is no constant to choose.
The rules of the library (one-case, verified, still-knows) are untouched. With the option off, v1.1's count is used.

Known limits, before any run: still-knows uses the strength of a link, not its lower end (not changed here: not
approved). The rule has no memory of order, so a kind that turns bad is noticed only as its failures add up. And
"right" for improves or restores means more cases right than before, which says little about untouched groups.

## 2. Forecast of the WP4 rerun

still-knows needs margin + rate > 1 on every group of the pass line, strictly. In the stored v1.1 table (strict),
11 of 130 steps have a margin above 0 on every group. Of these, three carry no declaration, seven carry one that
doesn't call every group untouched, and one (v3both, no_change) is already saved by v1.1. Of the 21 no_change
steps, 20 have a group with no margin; there no rate can be enough, not even 1.

| | v1.1 (stored) | forecast, option on | my probability |
|---|---|---|---|
| replays rightly saved, of 37 steps with margin (28 not needed) | 1 | 1 | 0.95 |
| slips in 130 steps | 0 | 0 | 0.98 |
| pq-stable-order, D_stable_order_images | replay | replay: margin 0 | 0.99 |
| single groups "known" (rows of the table) | | a few change, either way | 0.6 |
| P2 (a third of the replays) | FAIL | FAIL | 0.98 |

In words: I expect the change **not** to solve the replay problem on these histories. What blocks the saving is
pass lines without margin and steps without a declaration, not the rate given to declarations.

## 3. New histories: what would be enough

Counted: histories of WMTM with per-case outcomes for two or more versions, committed after WP4's table (aa31a83,
2026-12-18 10:14Z), not already in it. On and off can differ only at a step whose declaration calls every group
untouched and whose margins are all above 0 ("open" steps). Enough for a test: at least 29 open steps where the
replay is skipped, since no slip in 29 puts the slip rate below 10% at 95% (0.9^29 = 0.047), from at least 6
histories (as many as had margin in WP4). Fewer: counted and reported as too few, no verdict.

## 4. Synthetic runs

Known reliabilities; seed 20261229; 2000 repeats per cell. Records of 0, 1, 2, 5, 10, 20, 50 declarations of the
asked kind, one or several per history. Margins 0, 0.05, 0.1, 0.2, 0.4. A right declaration changes nothing; a wrong
one loses a share of cases drawn evenly from 0 to 1, and it is a slip if the replay was skipped and the loss is
larger than the margin. Settings:
- *differ*: no_change right 0.95, touches_some 0.75, improves 0.35;
- *same*: all kinds 0.7 (the option should gain nothing);
- *histories differ*: as *differ*, with rates that vary between histories (sd 0.15);
- *sparse*: the asked kind has 0 to 2 on record, the others 20 each, and it is worse than they are (0.35) or better (0.95);
- *turns bad*: right 0.98 for its first 20 declarations, then 0.5; followed declaration by declaration.
Reported for on, off, and both rivals: slip rate per step, and replays saved of those not needed, by record size.
If a Python copy of the rule is used for speed, it is first checked against the library on random records.

## 5. What decides the recommendation

On by default only if (a) the new histories are enough and show more replays saved with no more slips than v1.1, and
(b) in the synthetic runs it adds no slips in *same*, *sparse* and *turns bad* beyond chance. Otherwise: leave it off.

## Changes after the first commit

None.
