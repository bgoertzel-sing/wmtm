"""WP6 (Experiment 5, part 2): profiles of the settings, from what the agent can see without copies.

The agent does not read its flags file and runs no copies.  What it has is its own past: the blocks of notes it put before
the language model on every turn, the user's messages, and its journal (the text of each note).  From these, four features
per turn (document 6.5):

    shown   how many notes are shown
    kept    how many of them were shown the turn before
    age     how old they are: the mean, over the notes shown, of the number of turns since the agent first showed the note
            (0 for a note it has never shown before)
    words   how many of the notes shown contain at least one word of the user's message

Each feature is cut into three cells at cut points learned on the learning conversations.  A profile of a setting v is,
for each feature f and cell j, the statement (Implication (Being v) (Sees (Cell f j))) with the count of the learning turns
of v whose feature f fell into cell j (by conversation, A.8, or plain).  Rule 10 of the library (which-copy) then weighs
the settings: the premise (Implication (Being v) (Sees seen-N)) has as strength the probability of what was seen under v,
the product over turns and features of the PLN credence (mean) of the cell that was seen; every strength is divided by
the largest, which leaves Rule 10's answer unchanged (it uses only their ratios).

The rival (document 6.5): the same calculation outside PLN with full likelihoods, i.e. the joint cell of all four features
on a turn, counted plainly per setting with a Dirichlet prior of 1/2 per cell, and Bayes' rule with equal priors.

Nothing here reads a flags file, a copy's output, or the name of the setting in force; the functions take the agent's own
blocks, the messages and the journal only.

Round 2 (t-2026-12-18-selfpln-wp6-round2): evidence that hangs together is discounted (class Discount).  Round 1's mode is
the default everywhere (Profiles.log_likelihood and log_likelihood_full without a discount are unchanged); the discount is
applied only when a Discount is passed.  Both parts of the discount are learned on the learning half and fixed before any
test conversation is looked at:

    turns     The t turns seen come from one conversation.  A.8: n cases from G conversations are worth
              n_eff = p(1-p) / (p(1-p)/n + tau^2/G); here G = 1, so with rho = tau^2 / (p(1-p)), n_eff = t / (1 + t rho).
              tau^2 of the indicator "feature f fell into cell j" is estimated on the learning conversations of each
              setting exactly as A.8 says (variance of the conversations' rates minus the mean of p(1-p)/n_j, 0 if negative),
              and rho_f = sum over settings and cells of tau^2 / sum of p(1-p).  One rho per feature, the same for every
              candidate setting, so that the candidates are compared under the same discount.  The log likelihood of
              feature f over the t turns is multiplied by n_eff_f(t) / t.  For the joint cell of the rival, rho is computed
              the same way over the joint cells.
    features  Features that move together.  r_fg: the correlation of the cell indices of features f and g over the
              learning turns, within setting (each setting's mean removed, then pooled).  Feature f gets the weight
              w_f = 1 / sum_g r_fg^2 (r_ff = 1): a feature uncorrelated with the others keeps weight 1; k features that are
              copies of each other share weight 1 between them.
"""
import re
from math import exp, log
import numpy as np
from . import truth as tv
from .counting import counted

FEATURES = ('shown', 'kept', 'age', 'words')
CELLS = 3
WORD = re.compile(r'[a-z0-9]+')
NOTE = re.compile(r'^\(EventNote ev-(\S+) "(.*)"\)\s*$', re.M)


def words(text):
    return set(WORD.findall(text.lower()))


def note_words(journal):
    """The words of each note of a journal, by the note's id (the id that Agent.turn returns)."""
    return {cid: words(text) for cid, text in NOTE.findall(journal)}


def turn_features(blocks, messages, notes, first=0):
    """Features of turns first, first+1, ... of one agent.  blocks[i]: the ids it showed on turn i (from turn 0 on, so that
    'kept' and 'age' can look back); messages[i]: the user's message of turn i; notes: note_words of its journal."""
    seen, out = {}, []
    for i, block in enumerate(blocks):
        before = set(blocks[i - 1]) if i else set(); q = words(messages[i])
        ages = [i - seen[x] if x in seen else 0 for x in block]
        f = (len(block), len(set(block) & before), sum(ages) / len(ages) if ages else 0.0, sum(1 for x in block if notes.get(x, set()) & q))
        for x in block: seen.setdefault(x, i)
        if i >= first: out.append(f)
    return out


def cut_points(values):
    """The 1/3 and 2/3 quantiles of the values of one feature, pooled over every setting and turn of the learning half."""
    return [float(np.quantile(values, (j + 1) / CELLS)) for j in range(CELLS - 1)]


def cell(x, cuts):
    """0, 1 or 2: the number of cut points that x exceeds (a value equal to a cut point goes below it)."""
    return int(sum(x > c for c in cuts))


def cells(features, cuts):
    """The cell of every feature on every turn: a list of tuples of integers 0..CELLS-1."""
    return [tuple(cell(x, cuts[k]) for k, x in enumerate(f)) for f in features]


class Profiles:
    """Learned on the learning half only.  turns[v]: a list of (conversation, cell tuple) for every learning turn of v."""
    def __init__(self, turns, by_conversation=True):
        self.settings, self.counts, self.joint = sorted(turns), {}, {}
        for v, T in turns.items():
            conv = np.array([g for g, _ in T]); C = np.array([c for _, c in T])
            for k, f in enumerate(FEATURES):
                for j in range(CELLS):
                    self.counts[v, f, j] = counted(C[:, k] == j, conv, by_conversation)
            J = {}
            for _, c in T: J[c] = J.get(c, 0) + 1
            self.joint[v] = (len(T), J)

    def truth(self, v, f, j):
        """(strength, confidence) of (Implication (Being v) (Sees (Cell f j)))."""
        return tv.count(*self.counts[v, f, j])

    def confidence(self, v):
        """The confidence of the profile of v: that of its least supported cell (counted by conversation, every cell of a
        feature has a number of independent cases of its own)."""
        return min(self.truth(v, f, j)[1] for f in FEATURES for j in range(CELLS))

    def log_likelihood(self, v, seen):
        """PLN: the log of the product over turns and features of the credence (mean of the truth value) of the cell seen."""
        return sum(log(tv.mean(self.truth(v, f, c[k]))) for c in seen for k, f in enumerate(FEATURES))

    def log_likelihood_full(self, v, seen, prior=0.5):
        """Rival: the joint cell of all features on a turn, plain counts, Dirichlet prior 'prior' per cell."""
        n, J = self.joint[v]; total = n + prior * CELLS ** len(FEATURES)
        return sum(log((J.get(c, 0) + prior) / total) for c in seen)


def a8_rho(indicators):
    """rho = sum tau^2 / sum p(1-p) over a list of (values, conversations) pairs of 0/1 indicators (A.8's tau^2 per pair;
    pairs with p(1-p) = 0 or fewer than two conversations add nothing)."""
    num = den = 0.0
    for x, g in indicators:
        x, g = np.asarray(x, float), np.asarray(g); labels = np.unique(g)
        if len(x) == 0 or len(labels) < 2: continue
        p = x.mean(); q = p * (1 - p)
        if q <= 0: continue
        sizes = np.array([(g == c).sum() for c in labels]); rates = np.array([x[g == c].mean() for c in labels])
        num += max(0., rates.var(ddof=1) - np.mean(q / sizes)); den += q
    return num / den if den else 0.0


def n_eff(t, rho):
    """A.8 with G = 1: t turns of one conversation are worth t / (1 + t rho) independent ones."""
    return t / (1 + t * rho)


class Discount:
    """Learned on the learning half only (the same input as Profiles).  rho[f] per feature, rho_joint for the joint cell,
    weight[f] for features that move together, corr the within-setting correlation matrix of the cell indices."""
    def __init__(self, turns):
        self.rho = {}
        for k, f in enumerate(FEATURES):
            ind = []
            for v, T in sorted(turns.items()):
                g = [c for c, _ in T]
                for j in range(CELLS): ind.append(([x[k] == j for _, x in T], g))
            self.rho[f] = a8_rho(ind)
        ind = []
        for v, T in sorted(turns.items()):
            g = [c for c, _ in T]
            for cell_ in sorted({x for _, x in T}): ind.append(([x == cell_ for _, x in T], g))
        self.rho_joint = a8_rho(ind)
        X = []
        for v, T in sorted(turns.items()):
            A = np.array([x for _, x in T], float); X.append(A - A.mean(0))
        X = np.concatenate(X); sd = X.std(0)
        R = np.eye(len(FEATURES))
        for a in range(len(FEATURES)):
            for b in range(len(FEATURES)):
                if a != b and sd[a] > 0 and sd[b] > 0: R[a, b] = float((X[:, a] * X[:, b]).mean() / (sd[a] * sd[b]))
        self.corr = R
        self.weight = {f: 1.0 / float((R[k] ** 2).sum()) for k, f in enumerate(FEATURES)}

    def factor(self, f, t, turns=True, features=True):
        """The multiplier of feature f's log likelihood over t turns."""
        return (n_eff(t, self.rho[f]) / t if turns and t else 1.0) * (self.weight[f] if features else 1.0)


def log_likelihood_discounted(P, D, v, seen, turns=True, features=True):
    """Round 2: PLN profile, the log credence of each feature's cell summed over turns, times D.factor (Discount)."""
    t = len(seen)
    return sum(D.factor(f, t, turns, features) * sum(log(tv.mean(P.truth(v, f, c[k]))) for c in seen) for k, f in enumerate(FEATURES))


def log_likelihood_full_discounted(P, D, v, seen, prior=0.5):
    """Round 2 rival: the joint cell (features need no discount), turns discounted by rho_joint."""
    t = len(seen); return (n_eff(t, D.rho_joint) / t if t else 1.0) * P.log_likelihood_full(v, seen, prior)


def normalise(logs):
    """Bayes' rule with equal priors from log likelihoods: {setting: credence}."""
    top = max(logs.values()); w = {v: exp(x - top) for v, x in logs.items()}; s = sum(w.values())
    return {v: x / s for v, x in w.items()}


def strengths(logs, floor=1e-15):
    """The likelihoods divided by the largest, as strengths for Rule 10 (which uses only their ratios); below 'floor', 0."""
    top = max(logs.values()); out = {}
    for v, x in logs.items():
        s = exp(x - top); out[v] = s if s >= floor else 0.0
    return out


def rule10_kb(strength, confidence, seen_id, evidence='seen'):
    """Rule 10's knowledge base: every setting is a member of the family, with the probability of what was seen under it."""
    kb = [f'(Member {v} settings)' for v in sorted(strength)]
    for n, v in enumerate(sorted(strength)):
        kb.append(f'(Sentence ((Implication (Being {v}) (Sees {seen_id})) (stv {strength[v]:.15f} {confidence[v]:.6f})) ({evidence}-{n}))')
    return kb


def rule10_question(v, seen_id): return f'(Implication (Sees {seen_id}) (Being {v}))'
