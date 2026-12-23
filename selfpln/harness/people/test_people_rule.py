"""Made-up examples, one or more per class. No real message text."""
import unittest, people_rule as R
S = {(-1, 10): {"user_id": 111, "sender_is_bot": False},
     (-1, 11): {"user_id": 999, "sender_is_bot": True},
     (-1, 12): {"user_id": 888, "sender_is_bot": None},
     (-1, 13): {"user_id": None}}
B = frozenset({888})
W = "[Chat messages since your last reply - for context]\nUser: (cite as telegram:-1/10) quoted old line\n" + R.CUR + "\n"
class T(unittest.TestCase):
    def c(self, t, **k): return R.classify(t, S, B, **k)
    def test_person_plain(self): self.assertEqual(self.c("(cite as telegram:-1/10) please check the plot"), "person")
    def test_person_wrapped(self): self.assertEqual(self.c(W + "(cite as telegram:-1/10) please check the plot"), "person")
    def test_person_reply_step(self): self.assertEqual(self.c("[reply to your message 5] Step 2026-01-01 10:00:00: [agent] (cite as telegram:-1/10) yes go"), "person")
    def test_quoted_person_not_current(self): self.assertEqual(self.c(W + "User: [WMTM Active Working Memory (3 items)]"), "wmtm")
    def test_person_wrapped_user_prefix(self): self.assertEqual(self.c(W + "User: Step 2026-01-01 10:00:00: [agent] (cite as telegram:-1/10) <external_untrusted_g>old</external_untrusted_g>\n\nplease check the plot"), "person")
    def test_bot_flag(self): self.assertEqual(self.c("(cite as telegram:-1/11) status ok"), "bot")
    def test_bot_id(self): self.assertEqual(self.c("(cite as telegram:-1/12) status ok"), "bot")
    def test_no_sender(self): self.assertEqual(self.c("(cite as telegram:-1/13) hello there"), "unresolved")
    def test_unknown_cite(self): self.assertEqual(self.c("(cite as telegram:-1/77) hello there"), "unresolved")
    def test_empty(self): self.assertEqual(self.c("(cite as telegram:-1/10) <external_untrusted_x>ctx</external_untrusted_x> ."), "empty")
    def test_parser(self):
        for p in ("TEXT: a b c", "Item id: 3", "CONTEXT \u2014 the earlier sentences of this text"): self.assertEqual(self.c(p), "parser")
    def test_ingress(self): self.assertEqual(self.c("===YOUR LIVE MIND: one ingress request"), "ingress")
    def test_hive(self): self.assertEqual(self.c(W + "User: Step 2026-01-01 10:00:00: [hive] New task t-x"), "hive")
    def test_checkpoint(self): self.assertEqual(self.c(W + "User: Step 2026-01-01 10:00:00: [PROGRESS CHECKPOINT: step 3]"), "checkpoint")
    def test_noinput(self): self.assertEqual(self.c(W + "User: Step 2026-01-01 10:00:00: [NO ADDITIONAL USER INPUT. CONTINUE]"), "checkpoint")
    def test_tool(self): self.assertEqual(self.c(W + "Tool:abc: Step 2026-01-01 10:00:00: SUCCESS, RETURN: 1"), "tool")
    def test_threads(self): self.assertEqual(self.c(W + "User: [OTHER THREADS (visibility only)]"), "threads")
    def test_canary(self): self.assertEqual(self.c("CANARY probe 7: reply with the token"), "canary")
    def test_copy(self):
        s = set(); self.assertEqual(R.classify("(cite as telegram:-1/10) same note", S, B, s, "h1"), "person")
        self.assertEqual(R.classify("(cite as telegram:-1/10) same note", S, B, s, "h1"), "copy")
    def test_other_machine_text_not_person(self):
        # free text without provenance (e.g. a note, an unknown machine prompt) is never a person
        for t in ("Please summarise the following document.", "Write the JSON object for this item.", "hey can you look"):
            self.assertEqual(self.c(t), "unresolved")
if __name__ == "__main__": unittest.main()
