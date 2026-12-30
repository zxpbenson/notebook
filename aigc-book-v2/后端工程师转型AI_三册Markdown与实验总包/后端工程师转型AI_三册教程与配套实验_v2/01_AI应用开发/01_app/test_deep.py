"""Checks for the extended offline exercises. No network or persistent state."""
import math
from random import Random
import unittest

import casebook as cb
import compare
import dual
import lease
import tiny_decoder as dec
import tiny_learn as tl
import wire


class MathTests(unittest.TestCase):
    def test_hidden_and_linear_gradient(self):
        rng = Random(5)
        for size in (3, 9):
            for _ in range(20):
                tl.check_gradient([rng.uniform(-1, 1) for _ in range(size)])

    def test_causal_mask(self):
        for a in dec.VOCAB:
            for b in dec.VOCAB:
                row = dec.block([a, b])[0]
                self.assertEqual(row, dec.block([a])[0])
                self.assertAlmostEqual(sum(row["p"]), 1)
        self.assertNotEqual(dec.block(["t8", "未知"], False)[0],
                            dec.block(["t8", "归档日"], False)[0])

    def test_contrastive_gradient(self):
        # Share a repeated word on the query side and a document word across docs.
        for which, word in [(0, "钱"), (1, "进度")]:
            q, d = dual.init()
            v = (q, d)[which][word]
            for j in range(dual.D):
                before = v[j]
                h = 1e-5
                def loss():
                    return dual.step(q, d, "钱 钱 到了", "p", 0)
                v[j] = before + h
                plus = loss()
                v[j] = before - h
                minus = loss()
                v[j] = before
                qq, dd = dual.init()
                dual.step(qq, dd, "钱 钱 到了", "p", .1)
                grad = (before - (qq, dd)[which][word][j]) / .1
                self.assertAlmostEqual((plus-minus)/(2*h), grad, places=7)

    def test_geometry(self):
        q, d, _ = dual.fit()
        def flip(table):
            return {k: [-x for x in v] for k, v in table.items()}
        def ranks(qs, ds):
            return [dual.ranked(qs, dual.index(ds), x) for x, _ in dual.DEV]
        self.assertEqual(ranks(q, d), ranks(flip(q), flip(d)))
        def hits(rows):
            return sum(bool(r) and r[0][0] == y for r, (_, y) in zip(rows, dual.DEV)
                       if y is not None)
        self.assertEqual((hits(ranks(q,d)), hits(ranks(flip(q),d))), (4,0))
        self.assertIsNone(dual.encode(q, "余额 何时 返还"))
        self.assertEqual(dual.encode(q,"货 到了"),dual.encode(q,"到了 货"))


class StateTests(unittest.TestCase):
    allowed = {"T-17", "T-19"}
    def test_complete_order(self):
        self.assertEqual(wire.collect(wire.events()),[("call_0","T-17"),("call_1","T-19")])
        self.assertEqual(wire.preview(wire.events(), {"T-17"}), ("review","denied"))

    def test_every_incomplete_prefix(self):
        es = wire.events()
        for n in range(len(es)):
            self.assertEqual(wire.preview(es[:n],self.allowed)[0],"review")

    def test_wrong_fragment_or_final(self):
        for index, field, value in [(2,"item_id","fc_1"),(0,"output_index",False),
                                     (6,"arguments","{}"),(4,"delta","x"*257)]:
            es = wire.events()
            es[index][field] = value
            self.assertEqual(wire.preview(es, self.allowed)[0],"review")
        es=wire.events()
        es[-1]["response"]["output"].reverse()
        self.assertEqual(wire.preview(es,self.allowed)[0],"review")
        es=wire.events()
        es[0]["item"]["call_id"]=1
        self.assertEqual(wire.preview(es,self.allowed),("review","bad_identity"))

    def test_duplicate_json(self):
        self.assertRaises(ValueError,wire.distinct_keys,[("ticket","T-17"),("ticket","T-19")])

    def test_lease(self):
        self.assertEqual(lease.trial(False)[2],("done",2,"A"))
        self.assertEqual(lease.trial(),((1,None,2),(1,0),("done",2,"B")))
        self.assertEqual(lease.trial(cancel=True)[1:],((0,0),("cancelled",2,None)))

    def test_all_scenes(self):
        self.assertEqual([sum(compare.results(mode)) for mode in ("replica","missing_time","bounded")],
                         [5,9,10])
        for scene in cb.SCENES:
            self.assertEqual(cb.grade(scene,cb.answer(scene,"missing_time")),scene.key!="late_early")

    def test_recorded_cutoff(self):
        for minute in [11,12,13]:
            out=cb.answer(cb.Scene("test","",(cb.OTHER,cb.PRIOR,cb.LATE),minute))
            self.assertEqual(out["state"],"unknown" if minute==11 else "committed")
            self.assertEqual([k for k in out["sources"] if k.startswith("receipt:")],
                             [] if minute==11 else ["receipt:3"])

    def test_revocation(self):
        scene=cb.Scene("revoked","",(cb.COMMIT,),allowed=False)
        out=cb.answer(scene)
        self.assertEqual(out,dict(state="denied",sources=[],trace=[],claims=[]))
        out["claims"].append("unexpected")
        self.assertFalse(cb.grade(scene,out))

    def test_grader_boundary(self):
        scene=cb.Scene("gap","")
        out=cb.answer(scene)
        out["claims"][-1]="已提交"
        self.assertTrue(cb.grade(scene,out), "intentional semantic blind spot")
        out["sources"].append("receipt:4")
        self.assertFalse(cb.grade(scene,out))

    def test_paired_exact(self):
        self.assertEqual(compare.pairs([True],[True]),(0,0,0,1))
        self.assertEqual(compare.pairs([False]*4,[True]*4),(4,0,1,.125))
        self.assertEqual(compare.pairs([False]*8+[True]*12,[True]*16+[False]*4),
                         (8,4,.2,.3876953125))
        self.assertRaises(ValueError,compare.pairs,[],[])
        self.assertRaises(ValueError,compare.pairs,[True],[1])

if __name__=="__main__":
    unittest.main()
