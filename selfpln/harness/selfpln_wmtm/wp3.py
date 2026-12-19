"""WP3 (document 6.2): the rivals and extra tasks of Experiment 2 that Ben's e2_time.py does not have.

Plain functions on boolean / float arrays, so that each can be tested alone.  Everything that is fitted takes the
learning conversations only; the caller passes test arrays separately.  See results/wp3/PREREG.md.
"""
import numpy as np
from . import truth as tv

EPS = 1e-4
clip = lambda p: np.clip(np.asarray(p, float), EPS, 1 - EPS)


def log_score(p, y):
    """Mean log probability given to what happened (nats)."""
    p, y = clip(p), np.asarray(y, bool)
    return float(np.log(np.where(y, p, 1 - p)).mean()) if y.size else float('nan')


def per_case_log(p, y):
    p, y = clip(p), np.asarray(y, bool); return np.log(np.where(y, p, 1 - p))


# ---------------------------------------------------------------------------------------------- (a) short-term importance
def logistic_fit(x, y, iters=50, ridge=1e-6):
    """Maximum likelihood logistic regression of y on log(1+x), by Newton steps.  -> (b0, b1)."""
    f = np.log1p(np.maximum(np.asarray(x, float), 0.)); y = np.asarray(y, float)
    X = np.column_stack([np.ones_like(f), f]); b = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); g = X.T @ (y - p) - ridge * b
        H = (X * (p * (1 - p))[:, None]).T @ X + ridge * np.eye(2)
        step = np.linalg.solve(H, g); b = b + step
        if np.abs(step).max() < 1e-10: break
    return float(b[0]), float(b[1])


def logistic_predict(b, x):
    f = np.log1p(np.maximum(np.asarray(x, float), 0.)); return 1 / (1 + np.exp(-(b[0] + b[1] * f)))


# ---------------------------------------------------------------------------------------------- (b) after a change of flags
def change_forecast(now, law_yes, law_no):
    """Forecast under the changed flags from whether the note came up now on the default agent."""
    return np.where(np.asarray(now, bool), law_yes, law_no)


# ---------------------------------------------------------------------------------------------- (c) forecasts of forecasts
def sure(T):
    """Being sure: the lower end of the 90% interval of the truth value is above 0.8."""
    return tv.know(T) > .8


def sure_forecast(now, yes60_sure, p15_yes):
    """q = P(sure at i+15): the note must come up at i+15 (forecast by the 15-turn yes-law if it comes up now, 0 if
    not, since the no-law's 'came up' rate is the only way back and is far below sure) and the 60-turn yes-law must be
    sure; if the yes-law is not sure, nothing is ever sure: q = 0."""
    now = np.asarray(now, bool)
    return np.where(now, p15_yes, 0.) if yes60_sure else np.zeros(now.size)


def calibration(q, outcome, groups, claim=.5):
    """Of the claims q >= claim: mean q, observed share, by conversation (mean of per-conversation shares, conversations
    with claims only) and plain.  -> dict."""
    q, outcome, groups = np.asarray(q, float), np.asarray(outcome, bool), np.asarray(groups)
    c = q >= claim
    if not c.any(): return dict(claims=0, said=None, plain=None, by_conversation=None, conversations=0)
    G = sorted(set(groups[c].tolist()))
    byc = float(np.mean([outcome[c & (groups == g)].mean() for g in G])); saidc = float(np.mean([q[c & (groups == g)].mean() for g in G]))
    return dict(claims=int(c.sum()), said=float(q[c].mean()), said_by_conversation=saidc, plain=float(outcome[c].mean()),
                by_conversation=byc, conversations=len(G))


# ---------------------------------------------------------------------------------------------- (d) journal look-up
def lookup(policy, came, need_count):
    """policy, came: per (turn, topic) row; came[r] = number of needed notes of the topic that came up; need_count[r] =
    needed notes of the topic.  A look-up finds the needed notes that did not come up.  -> (lookups, found, missed)."""
    policy, came, need_count = np.asarray(policy, bool), np.asarray(came, int), np.asarray(need_count, int)
    missed = need_count - came
    return int(policy.sum()), int(missed[policy].sum()), int(missed.sum())


def not_known(T_rows):
    """Policy (d): look up when the agent does not know (truth.know <= 0.8) that some needed note would come up.
    T_rows: per (turn, topic) row, a list of truth values, one per needed note.  -> bool array."""
    return np.array([any(tv.know(T) <= .8 for T in Ts) for Ts in T_rows], bool)


# ---------------------------------------------------------------------------------------------- comparing, A.8
def margin_table(scores, law, rivals, rng, B=2000):
    """scores: {method: {conversation: [per-case log scores, all splits pooled]}}.  Margin law - rival, by conversation
    (every conversation equal, primary) and plain (every case equal), with 95% intervals from resampling conversations."""
    G = sorted(scores[law]); idx = rng.integers(0, len(G), (B, len(G))); out = {}
    for r in rivals:
        d = [np.asarray(scores[law][g]) - np.asarray(scores[r][g]) for g in G]
        m, s, n = np.array([x.mean() for x in d]), np.array([x.sum() for x in d]), np.array([x.size for x in d], float)
        bc, pl = m[idx].mean(1), s[idx].sum(1) / n[idx].sum(1)
        out[r] = dict(by_conversation=float(m.mean()), by_conversation_ci=[float(np.percentile(bc, 2.5)), float(np.percentile(bc, 97.5))],
                      plain=float(s.sum() / n.sum()), plain_ci=[float(np.percentile(pl, 2.5)), float(np.percentile(pl, 97.5))])
    return out
