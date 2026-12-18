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
