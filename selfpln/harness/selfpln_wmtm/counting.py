"""Counting evidence by conversation (document, Appendix A.8), for Experiment 1.

Cases that come from G conversations are not independent.  A.8: if the rate is p overall and differs from one conversation
to the next with standard deviation tau beyond what chance explains, n cases are worth

    n_eff = p(1-p) / (p(1-p)/n + tau^2/G)

independent ones, and (Counted p*n_eff n_eff) goes into the knowledge base.  tau^2 is the variance of the rates of the
single conversations minus the mean of p(1-p)/n_j, and 0 if that is negative.  `by_conversation` is Ben Goertzel's function
of that name in experiments/e2_time.py, copied unchanged so that Experiment 1 can use it without importing Experiment 2
(tests/test_harness.py checks that the two agree).  Nothing here is chosen by this module: no parameter beyond A.8's.
"""
import numpy as np
from . import truth as tv


def by_conversation(groups):
    """k of n, with n the number of independent cases that cases from so many conversations are worth."""
    p = np.concatenate(groups).mean(); sizes = np.array([g.size for g in groups]); rates = np.array([g.mean() for g in groups])
    between = max(0., rates.var(ddof=1) - np.mean(p * (1 - p) / sizes))**.5; n = tv.effective(sizes.sum(), len(groups), between, p)
    return round(p * n, 3), round(n, 3)


def counted(values, conversations, on):
    """k of n for the cases `values` (true or false), which come from `conversations` (one label per case).

    on=False: k is the number of true cases and n the number of cases, as in Ben's Experiment 1.
    on=True: counted by conversation (A.8).  With fewer than two conversations tau cannot be estimated (the variance of one
    rate is undefined); tau is then 0, so n_eff = n, which is what by_conversation would give (max(0, nan) is 0)."""
    values, conversations = np.asarray(values), np.asarray(conversations); n = len(values)
    if not on or n == 0: return int(values.sum()), n
    labels = np.unique(conversations)
    if len(labels) < 2: return int(values.sum()), n
    return by_conversation([values[conversations == g].astype(float) for g in labels])


def outcome(values, conversations, on):
    """The outcome of a forecast as whole numbers k of n for ledger.settle and ledger.holds (a beta-binomial needs a whole n):
    counted by conversation and rounded, as e2_time.py does with its outcomes (round(kb), round(nb)), when `on`."""
    k, n = counted(values, conversations, on)
    return (int(round(k)), max(1, int(round(n)))) if on else (k, n)
