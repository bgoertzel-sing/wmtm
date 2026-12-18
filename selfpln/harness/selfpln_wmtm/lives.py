"""WP7 (Experiment 6, two lives): what the two copies of a forked agent are asked, and the notes they write.

Synthetic, as the rest of the harness: no language model writes anything.  A copy's own note is made the way the WMTM
team's generator (reports/t-2026-11-13-wmtm-spread-seed-default/tools/gen_journal.py) makes a keyword hub: the topic's
keyword followed by filler words, linked by EvidenceFor to one of the topic's needed notes, in a MemoryCluster block of the
generator's format.  The filler words are taken from the conversation's own background notes, so that the note's text is
made of the generator's vocabulary.  It is opened at the time of the turn after which it is written, so that a merge can put
it in order of time.  Like the generator's hubs, it counts as needed for its topic: it is what the copy has learned.

WMTM also writes notes of its own (write-back of items of high utility).  simulated_journal_clock() gives these the time of
the turn instead of the real time, so that runs can be repeated and merged in order of time.
"""
import datetime, random, re, time, types
from . import agent as ag

FOLLOW = 'consequence then, what follows next'          # the generator's keyword-free follow-up (its Q3)


def keywords(conv):
    """The keyword of each topic that its Q2 question names ('next update regarding <kw> then')."""
    return {k: re.fullmatch(r'next update regarding (\S+) then', q).group(1) for k, q in conv['ask'].items()}


def filler(conv):
    """The words of the background notes (topic None): the generator's filler vocabulary as far as this journal uses it."""
    words = set()
    for cid, block in ag.notes(conv['journal']):
        if conv['topic_of'].get(cid, 'x') is None:
            m = re.search(r'\(EventNote \S+ "([^"]*)"\)', block)
            if m: words.update(m.group(1).split())
    return sorted(words)


def schedule(conv, topics, n, rng):
    """n user turns about the given topics, made as agent.conversation makes its last 90: a topic, its Q2 or Q1 question,
    then 0 to 2 follow-ups.  Here the topic is drawn evenly from `topics`.  Returns a list of (topic, message)."""
    q1 = {t['topic']: t['q'] for t in conv['turns'][:30] if t['kind'] == 'Q1'}; out = []
    while len(out) < n:
        k = rng.choice(sorted(topics)); out.append((k, rng.choice((conv['ask'][k], q1[k]))))
        for _ in range(rng.choice((0, 1, 1, 2))): out.append((k, FOLLOW))
    return out[:n]


def note_block(cid, stamp, text, links=()):
    return (f';;; BEGIN MemoryCluster {cid}\n(MemoryCluster {cid})\n(SchemaVersion {cid} medium-memory-v1)\n(ClusterType {cid} Episode)\n'
            f'(ClusterSource {cid} synthetic)\n(ClusterOpenedAt {cid} {stamp})\n(Contains {cid} ev-{cid})\n(ObservedEvent ev-{cid})\n'
            f'(About {cid} journal)\n(EventNote ev-{cid} "{text}")\n' + ''.join(f'(EvidenceFor {cid} {t})\n' for t in links) +
            f';;; END MemoryCluster {cid}\n')


class Writer:
    """Writes the notes of one copy.  rng decides ids, words and the needed note it is linked to; `taken` holds the ids in
    use (shared between the copies of one fork, so that two copies never make the same id for different notes)."""
    def __init__(self, conv, rng, taken):
        self.conv, self.rng, self.taken, self.kw, self.words = conv, rng, taken, keywords(conv), filler(conv)

    def write(self, agent, turn, topic):
        """A note about `topic`, opened at the time of `turn`, appended to the agent's journal.  Returns its id."""
        while True:
            cid = 'syn-%010x' % self.rng.getrandbits(40)
            if cid not in self.taken: self.taken.add(cid); break
        hubs = sorted(self.conv['needed'].get(topic, [])); links = [self.rng.choice(hubs)] if hubs else []
        stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(self.conv['now'] + 60.0 * turn))
        text = self.kw[topic] + ' ' + ' '.join(self.rng.sample(self.words, 5))
        with open(ag.PettaJournal(agent.folder + '/_journal').path, 'a') as f: f.write(note_block(cid, stamp, text, links))
        return cid


def simulated_journal_clock():
    """WMTM writes notes of its own to the journal (the write-back of items of high utility, journal.append), and takes their
    ids and times from datetime.now(), which agent.setup does not set: with the real time, two runs never give the same ids
    (document, A.9).  After this call they are taken from the harness's clock, the time of the turn.  Call after agent.setup;
    used by Experiment 6 and by the merge test only, so that Ben's collect.py runs as before."""
    import wmtm.journal
    class Now(datetime.datetime):
        @classmethod
        def now(cls, tz=None): return datetime.datetime.fromtimestamp(ag.CLOCK[0], tz)
    wmtm.journal.datetime = types.SimpleNamespace(datetime=Now, timezone=datetime.timezone, timedelta=datetime.timedelta)
