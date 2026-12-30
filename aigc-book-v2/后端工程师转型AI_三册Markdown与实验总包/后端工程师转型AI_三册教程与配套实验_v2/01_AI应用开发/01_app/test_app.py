import tempfile
import unittest
from app import *
from loop import run, scripted, parse_response
from recover import demo, record, setup

class AppTest(unittest.TestCase):
    def test_history_scope(self):
        for queue, ids in [("Q-17", ["m2", "t8"]), ("Q-18", ["m2", "t9"])]:
            obj = draft({**EVENT, "queue_id": queue}, "north", "history")
            self.assertEqual([f["source"] for f in obj["facts"]], ids)

    def test_unknown(self):
        self.assertEqual(classify("ΩΩ"), "review")

    def test_probabilities(self):
        self.assertAlmostEqual(sum(MODEL.predict("队列").values()), 1)

    def test_counterexample(self):
        q, y = CASES[-1]
        self.assertNotEqual(classify(q), y)
        self.assertEqual(classify(q, 0.98), y)

    def test_tenant(self):
        self.assertEqual(evidence(EVENT, "south"), {})

    def test_version_or_quality(self):
        for changes in ({"schema_version": 2}, {"data_quality": "bad"}, {"code": "unknown"}):
            self.assertEqual(evidence({**EVENT, **changes}, "north"), {})

    def test_no_manual_or_conflict(self):
        self.assertFalse(evidence(EVENT, "north", DOCS[1:]))
        self.assertFalse(evidence(EVENT, "north", DOCS + [("m5", *DOCS[0][1:])]))

    def test_bad_fact(self):
        obj = draft(EVENT, "north", "history")
        self.assertTrue(verify(obj, EVENT, "north", "history"))
        obj["facts"][1]["quote"] = "已修复"
        self.assertFalse(verify(obj, EVENT, "north", "history"))

    def test_steps(self):
        q = CASES[4][0]
        self.assertEqual(run(scripted, q)["trace"], ["manual", "history", "finish"])
        self.assertEqual(run(scripted, q, budget=2)["reason"], "budget")
        self.assertEqual(run(scripted, q, tenant="south")["reason"], "no_evidence")

    def test_bad_steps(self):
        q = CASES[4][0]
        for step, reason in [("manual","forbidden_or_repeated"), ("finish","missing_or_wrong_sources"),
                             ("history","forbidden_or_repeated"), ("write","schema")]:
            self.assertEqual(run(lambda *_: {"step":step, "sources":[]}, q)["reason"], reason)

    def test_protocol(self):
        body = {"status": "completed", "output": [{"type": "message", "content": [
            {"type":"output_text","text":'{"step":"manual","sources":[]}'}]}]}
        self.assertEqual(parse_response(body)["step"], "manual")
        with self.assertRaises(ValueError):
            parse_response({**body, "status": "incomplete"})
        body["output"][0]["content"][0]["type"] = "refusal"
        with self.assertRaises(ValueError):
            parse_response(body)

    def test_recovery(self):
        self.assertEqual(demo(), (1,1,1))

    def test_collision(self):
        with tempfile.TemporaryDirectory() as folder:
            local, remote = setup(folder)
            try:
                record(local, "k", "a")
                with self.assertRaises(ValueError):
                    record(local, "k", "b")
            finally:
                local.close()
                remote.close()

if __name__ == "__main__":
    unittest.main()
