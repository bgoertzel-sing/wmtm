"""v2 made-up examples. No real message text."""
import unittest, people_rule as R
S = {(-1, 10): {"user_id": 111, "sender_is_bot": False}, (-1, 11): {"user_id": 999, "sender_is_bot": True},
     (-1, 12): {"user_id": 888}, (-1, 13): {"user_id": None}}
B = frozenset({888})
def wrap(lines, cur="User: [WMTM Active Working Memory (3 items)]"):
    return "[Chat messages since your last reply - for context]\n" + "\n".join(lines) + "\n\n" + R.CUR + "\n" + cur
class T(unittest.TestCase):
    def test_person_in_chat_block(self):
        self.assertEqual(R.classify_v2(wrap(["User: Step 2026-01-01 10:00:00: [agent] (cite as telegram:-1/10) <external_untrusted_g>x</external_untrusted_g>\n\nplease check"]), S, B, set()), "person")
    def test_repeat(self):
        s = set(); t = wrap(["User: Step 2026-01-01 10:00:00: [agent] (cite as telegram:-1/10) hi there"])
        self.assertEqual(R.classify_v2(t, S, B, s), "person"); self.assertEqual(R.classify_v2(t, S, B, s), "person_repeat")
    def test_bot_line(self): self.assertEqual(R.classify_v2(wrap(["User: Step 2026-01-01 10:00:00: [agent] (cite as telegram:-1/11) ok"]), S, B, set()), "wmtm")
    def test_bot_id_line(self): self.assertEqual(R.classify_v2(wrap(["User: (cite as telegram:-1/12) ok"]), S, B, set()), "wmtm")
    def test_no_sender(self): self.assertEqual(R.classify_v2(wrap(["User: (cite as telegram:-1/13) ok"]), S, B, set()), "wmtm")
    def test_hive_only(self): self.assertEqual(R.classify_v2(wrap(["User: Step 2026-01-01 10:00:00: [hive] New task t-x"], "User: Step 2026-01-01 10:00:00: [hive] OK"), S, B, set()), "hive")
    def test_other_threads_excluded(self):
        t = wrap([], "User: [OTHER THREADS (visibility only)]\n- running bg-1: (cite as telegram:-1/10) old")
        self.assertEqual(R.classify_v2(t, S, B, set()), "threads")
    def test_mid_line_cite_not_counted(self): self.assertEqual(R.classify_v2("TEXT: see (cite as telegram:-1/10) here", S, B, set()), "parser")
    def test_parser_ingress_tool(self):
        for t, k in (("Item id: 4", "parser"), ("===YOUR LIVE MIND: x", "ingress"), (wrap([], "Tool:ab: Step 2026-01-01 10:00:00: SUCCESS, RETURN: 1"), "tool")):
            self.assertEqual(R.classify_v2(t, S, B, set()), k)
    def test_free_text_never_person(self):
        for t in ("hey can you look at this", "Write the JSON object for this item."): self.assertEqual(R.classify_v2(t, S, B, set()), "unresolved")
if __name__ == "__main__": unittest.main()
