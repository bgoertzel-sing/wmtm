"""v3 made-up examples. No real message text."""
import unittest, people_rule as R
SRC = {(-1, 10): {"user_id": 111}, (111, 20): {"user_id": None}, (222, 30): {"user_id": None},
       (-1, 40): {"user_id": 999, "sender_is_bot": True}}
A = R.attribute_sources(SRC, frozenset({999}))
IDX = R.request_index([(111, 20, "ctx ... please rerun the small benchmark tonight"), (222, 30, "ctx ... unknown direct chat body here"),
                       (-1, 40, "ctx ... bot says status of the queue is fine")], A, frozenset({999}))
def wrap(line): return "[Chat messages since your last reply - for context]\n" + line + "\n\n" + R.CUR + "\nUser: [WMTM Active Working Memory (1 items)]"
class T(unittest.TestCase):
    def c(self, t, s=None): return R.classify_v3(t, A, frozenset({999}), set() if s is None else s, IDX)
    def test_direct_attributed(self): self.assertEqual(A[(111, 20)]["user_id"], 111)
    def test_unknown_direct_not_attributed(self): self.assertIsNone(A[(222, 30)]["user_id"])
    def test_uncited_person(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] please rerun the small benchmark tonight")), "person")
    def test_uncited_repeat(self):
        s = set(); t = wrap("User: Step 2026-01-01 10:00:00: [agent] please rerun the small benchmark tonight")
        self.assertEqual(self.c(t, s), "person"); self.assertEqual(self.c(t, s), "person_repeat")
    def test_uncited_unknown_chat(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] unknown direct chat body here")), "wmtm")
    def test_uncited_bot(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] bot says status of the queue is fine")), "wmtm")
    def test_uncited_nomatch(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] something never requested anywhere")), "wmtm")
    def test_hive_line_ignored(self): self.assertEqual(self.c("User: Step 2026-01-01 10:00:00: [hive] please rerun the small benchmark tonight"), "hive")
    def test_short_body_ignored(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] ok")), "wmtm")
    def test_bracket_body_ignored(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] [PROGRESS CHECKPOINT: please rerun the small benchmark tonight]")), "wmtm")
    def test_cited_still_works(self): self.assertEqual(self.c(wrap("User: Step 2026-01-01 10:00:00: [agent] (cite as telegram:-1/10) hello there")), "person")
    def test_other_threads_excluded(self): self.assertEqual(self.c(wrap("") .replace("User: [WMTM", "User: [OTHER THREADS (visibility only)]\n- bg: Step 2026-01-01 10:00:00: [agent] please rerun the small benchmark tonight\nUser: [WMTM")), "threads")  # the line inside OTHER THREADS is not counted; machine class of the turn is threads
    def test_canary_probe_ignored(self):
        idx = R.request_index([(111, 22, "ctx XYZ canary: what did we conclude about the made-up widget test")], A, frozenset({999}))
        self.assertNotEqual(R.classify_v3(wrap("User: Step 2026-01-01 10:00:00: [agent] XYZ canary: what did we conclude about the made-up widget test"), A, frozenset({999}), set(), idx), "person")
    def test_parser_untouched(self): self.assertEqual(self.c("TEXT: please rerun the small benchmark tonight"), "parser")
    def test_markup_body_ignored(self):
        idx = R.request_index([(111, 21, "ctx <wrapper_block_tag> please rerun the small benchmark tonight")], A, frozenset({999}))
        self.assertEqual(R.classify_v3(wrap("User: Step 2026-01-01 10:00:00: [agent] <wrapper_block_tag> please rerun"), A, frozenset({999}), set(), idx), "wmtm")
if __name__ == "__main__": unittest.main()
