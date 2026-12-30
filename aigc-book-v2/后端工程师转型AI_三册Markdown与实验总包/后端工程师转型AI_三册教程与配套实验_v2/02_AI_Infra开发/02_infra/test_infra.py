import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import serve_lab as sl
import attention_lab as al
import train_lab as tl
import tensor_lab as tx
import ring_lab as rl
import prefix_lab as px
import page_lab as pg
import recovery_lab as rc


class Attention(unittest.TestCase):
    def test_causal(self):
        xs = [(1., 0.), (0., 1.), (1., 1.), (-1., 2.)]
        outs, err, online, full, kv = al.compare(xs)
        self.assertEqual(outs[:-1], al.full(xs[:-1]))
        self.assertEqual((full, kv), (20, 10))
        self.assertLess(max(err, online), 1e-12)

    def test_large_scores(self):
        outs, err, online, _, _ = al.compare([(1000., 0.), (-1000., 0.)])
        self.assertEqual(outs[1], (0., -1000.))
        self.assertLess(max(err, online), 1e-12)


class Serving(unittest.TestCase):
    def test_one(self):
        q = sl.Request(0, 100, 256, 1)
        done, rejected, elapsed, _, steps = sl.run([q])
        self.assertFalse(rejected)
        self.assertAlmostEqual(elapsed, 25.48)
        self.assertEqual(steps, 1)
        self.assertIsNone(done[0].tpot)
        self.assertEqual(done[0].peak_gap, 0)
        self.assertEqual(sl.p95(list(range(1, 41))), 38)

    def test_split(self):
        done = sl.run([sl.Request(0, 0, 256, 3)], chunk=128)[0]
        self.assertAlmostEqual(done[0].ttft, 30.48)
        self.assertAlmostEqual(done[0].tpot, 5.4)

    def test_conservation(self):
        for cap in (1, 320, 4096, 8192, 65536):
            for chunk in (1, 64, 256, 512, 4096):
                requests = sl.workload(10, 0)
                result = sl.run(requests, chunk=chunk, capacity=cap)
                done, rejected, _, peak, _ = result
                self.assertCountEqual(requests, [j.request for j in done]+rejected)
                self.assertLessEqual(peak, cap)
                for j in done:
                    self.assertEqual(len(j.times), j.request.output)
                    self.assertEqual(j.prefetched, j.request.prompt)
                    self.assertEqual(j.times, sorted(set(j.times)))
                self.assertLessEqual(sl.report(result)['good'], len(done))

    def test_all_rejected(self):
        r = sl.report(sl.run(sl.workload(5, 0), capacity=1))
        self.assertEqual(r['rejected'], 5)
        self.assertIsNone(r['p95_ttft'])
        self.assertEqual(r['goodput'], 0)

    def test_exercise(self):
        for chunk, good in [(64, 3), (256, 11), (512, 17), (4096, 3)]:
            r = sl.report(sl.run(sl.workload(), chunk))
            self.assertEqual(r['good'], good)
        r = sl.report(sl.run(sl.workload(), capacity=4096))
        self.assertEqual(r['rejected'], 8)
        self.assertEqual(r['pass_rate'], 0.8)

    def test_invalid(self):
        for x in (0, -1):
            with self.assertRaises(ValueError):
                sl.run(sl.workload(), chunk=x)


class Training(unittest.TestCase):
    def test_sigmoid(self):
        self.assertEqual(tl.sigmoid(0.), 0.5)
        self.assertEqual(tl.sigmoid(1000.), 1.)
        self.assertEqual(tl.sigmoid(-1000.), 0.)
        self.assertAlmostEqual(tl.sigmoid(-0.2) + tl.sigmoid(0.2), 1.)

    def test_recover(self):
        baseline = tl.State()
        ids = tl.advance(baseline, 40)
        self.assertLess(tl.loss(baseline), tl.loss(tl.State()))
        with TemporaryDirectory() as d:
            path = Path(d) / 's.json'
            for split in (0, 1, 5, 17, 39, 40):
                state = tl.State()
                first = tl.advance(state, split)
                tl.save(state, path)
                resumed = tl.load(path)
                self.assertEqual(first + tl.advance(resumed, 40), ids)
                self.assertEqual(baseline, resumed)

    def test_config(self):
        with TemporaryDirectory() as d:
            path = Path(d) / 's.json'
            tl.save(tl.State(), path)
            doc = json.loads(path.read_text(encoding='utf-8'))
            doc['config']['lr'] = 0.9
            path.write_text(json.dumps(doc), encoding='utf-8')
            with self.assertRaises(ValueError):
                tl.load(path)


class Tensors(unittest.TestCase):
    def test_backward(self):
        x, w, b, y = tx.case()
        self.assertEqual(tx.forward(x, w, b, y)[-1], 1.75)
        dx, dw, db = tx.backward(x, w, b, y)
        self.assertEqual(dw, [[0.5, 0.0], [-1., 2.]])
        self.assertEqual(dx, [[1.5, 1.5], [-0.5, -1.]])
        self.assertEqual(db, [[0., 0.5]])
        self.assertLess(tx.check(tx.case()), 1e-8)

    def test_rectangular(self):
        data = ([[1., 2., 3.], [4., 5., 6.]], [[2.], [-1.], [1.]], [[-2.]], [[1.], [4.]])
        self.assertLess(tx.check(data), 1e-8)
        with self.assertRaises(ValueError):
            tx.mm([[1., 2.]], [[3.]])

    def test_tiles(self):
        from math import ceil
        for m, k, n in [(1, 1, 1), (2, 5, 3), (8, 8, 8), (5, 5, 5)]:
            x = [[r+c for c in range(k)] for r in range(m)]
            w = [[r-2*c for c in range(n)] for r in range(k)]
            for t in (1, 2, 4, 8):
                out, reads = tx.tiled(x, w, t)
                self.assertEqual(out, tx.mm(x, w))
                self.assertEqual(reads, m*k*ceil(n/t) + k*n*ceil(m/t))
        self.assertEqual([tx.sectors(1), tx.sectors(1, 1), tx.sectors(8)], [4, 5, 32])

    def test_causal_offset(self):
        xs = [(1., 0.), (0., 1.), (1., 1.), (-1., 2.)]
        for n in range(5):
            self.assertEqual(px.append(xs[:n], xs[n:]), al.full(xs)[n:])
        self.assertNotEqual(px.append(xs[:2], xs[2:], use_offset=False), al.full(xs)[2:])

    def test_merge(self):
        scores = [-3000., 700., 701., 702.]
        values = [(1., 0.), (0., 1.), (1., 1.), (-1., 2.)]
        m, z, u = px.summary(scores, values)
        for n in (1, 2, 3):
            a = px.summary(scores[:n], values[:n])
            b = px.summary(scores[n:], values[n:])
            for first, second in ((a, b), (b, a)):
                mx, zx, ux = px.merge(first, second)
                self.assertEqual(mx, m)
                self.assertAlmostEqual(zx, z)
                for s, t in zip(ux, u, strict=True):
                    self.assertAlmostEqual(s, t)
        with self.assertRaises(ValueError):
            px.summary([], [])


class Pages(unittest.TestCase):
    def test_fork(self):
        p = pg.Pool(3, 4)
        p.start('A')
        for i in range(6):
            p.append('A', i)
        p.start('B', 'A')
        p.append('B', 9)
        p.append('A', 7)
        p.audit()
        self.assertEqual((p.read('A', 6), p.read('B', 6)), (7, 9))
        self.assertEqual(p.refs, [2, 1, 1])
        p.finish('A')
        p.finish('A')
        p.audit()
        self.assertEqual(p.refs, [1, 0, 1])
        p.finish('B')
        p.audit()
        self.assertEqual(len(p.free), 3)

    def test_out_of_space(self):
        p = pg.Pool(1, 2)
        p.start('A')
        p.append('A', 8)
        p.start('B', 'A')
        with self.assertRaises(MemoryError):
            p.append('B', 1)
        p.audit()
        self.assertEqual(p.refs, [2])
        p.finish('A')
        p.append('B', 1)
        self.assertEqual(p.read('B', 1), 1)
        p.audit()

    def test_full_tail(self):
        p = pg.Pool(2, 1)
        p.start('A')
        p.append('A', 2)
        p.start('B', 'A')
        p.append('B', 3)
        p.audit()
        self.assertEqual(p.refs, [2, 1])
        with self.assertRaises(IndexError):
            p.read('A', 1)
        with self.assertRaises(IndexError):
            p.read('A', -1)


class Replay(unittest.TestCase):
    def test_round(self):
        trace = []
        result = sl.run(sl.workload(), 4096, trace=trace)
        self.assertEqual(sl.report(result)['good'], 3)
        self.assertEqual(trace[32], dict(step=33, start=624., end=958.28, reserved=5408,
                                        decode=[1, 2, 3, 4], prefill=[(5, 4096)], swap=None))

    def test_bypass(self):
        for cap in (320, 4096, 4800, 8192):
            trace = []
            reqs = sl.workload()
            result = sl.run(reqs, 512, capacity=cap, trace=trace, bypass=True)
            done, rejected, _, peak, _ = result
            self.assertCountEqual(reqs, [j.request for j in done] + rejected)
            self.assertLessEqual(peak, cap)
            self.assertTrue(all(j.admitted >= j.request.arrival for j in done))
            moved = [r['swap'][0] for r in trace if r['swap']]
            self.assertEqual(len(moved), len(set(moved)))
            if cap == 8192:
                self.assertEqual(sl.report(result)['good'], 21)
                self.assertEqual(len(moved), 6)

    def test_trace_boundaries(self):
        with self.assertRaises(ValueError):
            sl.run([sl.Request(1, 0, 1, 1)]*2)
        with self.assertRaises(ValueError):
            sl.run([sl.Request(1, float('nan'), 1, 1)])
        reqs = [sl.Request(0, 0, 2, 2), sl.Request(1, 0, 4, 1), sl.Request(2, 50, 1, 1)]
        trace = []
        sl.run(reqs, capacity=6, bypass=True, trace=trace)
        self.assertFalse(any(r['swap'] for r in trace))

    def test_recovery(self):
        for mode in ('clean', 'missing', 'uncommitted', 'corrupt'):
            start, _, same_ids, same_state = rc.trial(mode)
            self.assertEqual(start, 17 if mode == 'clean' else 15)
            self.assertTrue(same_ids and same_state)
        with TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                rc.restore(Path(d))

    def test_ring(self):
        for d in (2, 3, 4):
            for row, events in rl.run(d):
                self.assertEqual(row, [(i+1)*sum(10**r for r in range(d)) for i in range(d)])
                self.assertEqual(len(events), 2*(d-1))


if __name__ == '__main__':
    unittest.main()
