"""The truth functions of lib_selfpln.metta that the experiments need, in Python, for scoring and for checks.

A truth value is a pair (strength, confidence).  It stands for a Beta law over a rate, with mean c s + (1-c)/2 and as
much weight as 1/(1-c) observations.  tests/test_harness.py compares these functions with the library.
"""
from math import sqrt
from scipy.stats import beta

U0 = sqrt(.5)
count = lambda k, n: (k / n, n / (n + 1)) if n else (.5, 0.)                 # k of n cases; (Counted k n) in the library
weight = lambda T: T[1] / (1 - T[1])
spread = lambda c: sqrt((1 - c) / (2 - c))
conf = lambda u: 0. if u * u >= .5 else (1 - 2 * u * u) / (1 - u * u)
mean = lambda T: T[1] * T[0] + (1 - T[1]) / 2
dev = lambda T: spread(T[1]) * sqrt(mean(T) * (1 - mean(T)))
know = lambda T: max(0., mean(T) - 1.64 * dev(T))                            # the lower end of a 90% interval
cannot_rule_out = lambda T: min(1., mean(T) + 1.64 * dev(T))


def interval(T, level=.9):
    """The interval that should contain the true rate in 90% of cases."""
    if T[1] >= 1: return T[0], T[0]
    m, N, a = mean(T), 1 / (1 - T[1]), (1 - level) / 2
    return float(beta.ppf(a, m * N, (1 - m) * N)), float(beta.ppf(1 - a, m * N, (1 - m) * N))


def law(m, v):
    """The truth value with mean m and variance v."""
    m = min(1., max(0., m)); c = 1. if v <= 0 else 0. if m * (1 - m) <= 0 else conf(sqrt(v / (m * (1 - m))))
    if 1 - c <= 2 * min(m, 1 - m): return (.5, 0.) if c <= 0 else ((m - (1 - c) / 2) / c, c)
    if v >= .125: return .5, 0.
    y = 1.
    for _ in range(24): y = min(1., sqrt(4 * v * (1 + y) / (2 - y)))
    return (0. if m < .5 else 1.), 1 - y


def cases(Q, T1, T2=(.5, 0.)):
    q, m1, m2, d1, d2 = mean(Q), mean(T1), mean(T2), dev(T1), dev(T2)
    return law(q * m1 + (1 - q) * m2, (q * d1 + (1 - q) * d2)**2 + dev(Q)**2 * ((m1 - m2)**2 + (d1 - d2)**2))


def cross(tau, T): a = tau[0] * tau[1]; return T[0], conf(a * spread(T[1]) + (1 - a) * U0)


def retest(tau, T, new, old):
    d, gain, doubt = 1 - mean(tau), mean(new) - mean(old), dev(new) + dev(old)
    return law(mean(T) + d * gain, dev(T)**2 + d**2 * doubt**2 + dev(tau)**2 * (gain**2 + doubt**2))


compose = lambda A, B: (A[0] * B[0], A[1] * B[1])


def pool(A, B):
    x, y = weight(A), weight(B)
    return ((x * A[0] + y * B[0]) / (x + y), (x + y) / (x + y + 1)) if x + y else (.5, 0.)


def effective(n, groups, between, rate):
    """How many independent cases n cases are worth that come from so many conversations, when the rate differs from one
    conversation to the next with standard deviation `between`."""
    noise = rate * (1 - rate)
    return n if noise <= 0 else noise / (noise / n + between**2 / groups)
