"""Skills (WP2): functions that decide, for a turn and the block shown on it, whether a skill holds.

A block is the list of note ids that the agent put before the language model on that turn (Agent.turn).  Each skill also
has a SKILLS entry for Experiment 1: which cases there are in a conversation, and whether the skill holds for a case and a
block.  'in-view' is the skill of the pilot (one case per turn and needed note); the others have one case per turn.
"""


def in_view(block, note):
    """A note that the message needs is in the block."""
    return note in block


def no_outdated(block, outdated):
    """No note whose value a later note has corrected is shown.  outdated: the ids of corrected notes (probe pairs)."""
    return not any(x in outdated for x in block)


def on_subject(block, topic, topic_of):
    """At least half of the block is about the subject of the message.  An empty block is about nothing: it fails."""
    return len(block) > 0 and 2 * sum(topic_of.get(x) == topic for x in block) >= len(block)


def some_needed(block, needed):
    """At least one of the notes that the subject of the message needs is in the block (one case per turn, not per note)."""
    return any(x in needed for x in block)


class Skill:
    """cases(r, turns): the cases of one conversation; holds(r, block, case): does the skill hold.  r is a conversation
    as loaded by collect.load, with 'topic_of' added for on-subject (from agent.conversation) and 'probes' for no-outdated."""
    def __init__(self, cases, holds, what): self.cases, self.holds, self.what = cases, holds, what


SKILLS = {
    'in-view': Skill(lambda r, turns: [(i, n) for i in turns for n in r['needed'].get(r['topics'][i], [])],
                     lambda r, block, c: in_view(block, c[1]), 'a note the message needs is in view'),
    'no-outdated': Skill(lambda r, turns: [(i, None) for i in turns],
                         lambda r, block, c: no_outdated(block, {old for old, _, _ in r['probes']}), 'no corrected note is shown'),
    'on-subject': Skill(lambda r, turns: [(i, None) for i in turns],
                        lambda r, block, c: on_subject(block, r['topics'][c[0]], r['topic_of']), 'at least half of the block is about the subject'),
    'some-needed': Skill(lambda r, turns: [(i, None) for i in turns if r['needed'].get(r['topics'][i])],
                         lambda r, block, c: some_needed(block, set(r['needed'][r['topics'][c[0]]])), 'a needed note is in the block'),
}
