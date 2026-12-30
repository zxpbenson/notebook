"""Fast checks on contracts, without a compiler or model service."""
import unittest
import lab
import stream
import spectrum
import timing
import placement
import attention
import delivery
import overwrite


class EdgeContracts(unittest.TestCase):
    def test_inputs(self):
        for values in ([], [2]*lab.N, [32767]+[1]*(lab.N-1),
                       [-32768]+[1]*(lab.N-1), [1,2]):
            with self.assertRaises(ValueError):
                lab.features(values)

    def test_features(self):
        x = [-90, 90]*(lab.N//2)
        self.assertEqual(lab.features(x), (90,180))
        self.assertEqual(lab.features(x), lab.features([v+1000 for v in x]))
        self.assertEqual(lab.features([-32767,32766]*(lab.N//2)),(32766,65533))

    def test_integer_rounding(self):
        self.assertEqual([lab.round_away(v) for v in (-1.5,-.5,0,.5,1.5)],[-2,-1,0,1,2])
        cfg = dict(C0=100, C1=900, W0=2, W1=-3, QB=1, THRESHOLD_Q=6)
        self.assertEqual(lab.integer(cfg,(104,896)), (104,896,1,-1,6,1))
        self.assertEqual(lab.integer(cfg,(5000,900))[2],127)

    def test_groups(self):
        groups = [set(lab.TRAIN_DEVICES),set(lab.VALIDATION_DEVICES),set(lab.TEST_DEVICES)]
        self.assertEqual(len(set.union(*groups)),sum(map(len,groups)))

    def test_replay_matching(self):
        matches, extra, missed = stream.score([8.125,8.5,20.,37.1,52.125])
        self.assertEqual(list(matches),[0,1,2])
        self.assertEqual(extra,[8.5,52.125])
        self.assertEqual(missed,[52.])

    def test_samples_repeat(self):
        self.assertEqual(lab.window(16,0),lab.window(16,0))
        self.assertNotEqual(lab.window(16,0),lab.window(16,1))


class FollowThrough(unittest.TestCase):
    def test_grid_and_endpoints(self):
        x = [2 + 5*(-1)**i for i in range(lab.N)]
        a = spectrum.amplitudes(x,spectrum.BOX)
        self.assertAlmostEqual(a[0],2)
        self.assertAlmostEqual(a[-1],5)
        self.assertAlmostEqual(spectrum.amplitudes(spectrum.tone(192),spectrum.HANN)[48],1000)
        with self.assertRaises(ValueError):
            spectrum.amplitudes(x[:-1],spectrum.HANN)

    def test_alias_and_rms(self):
        for x,y in zip(spectrum.tone(700),spectrum.tone(324)):
            self.assertAlmostEqual(x,-y)
        self.assertAlmostEqual(spectrum.band_rms(spectrum.tone(192)),1000/2**.5)
        self.assertLess(spectrum.band_rms(spectrum.tone(240)),1e-6)

    def test_dma_ownership(self):
        self.assertEqual(timing.dma(125),(125,0,False))
        self.assertEqual(timing.dma(180),(125,56,False))
        self.assertEqual(timing.dma(180,3),(250,0,True))
        self.assertEqual(timing.response(),[26,35,36,36])

    def test_blocked_worker(self):
        self.assertEqual(timing.inference(1)[1:],([1],1))
        completed,dropped,peak = timing.inference(2)
        self.assertEqual((dropped,peak),([],2))
        self.assertEqual(completed[2],(2,500,594,616))

    def test_placement(self):
        self.assertEqual(min(placement.estimate())[1],"CCN")
        self.assertEqual(min(placement.estimate(rate=1))[1],"CCC")
        self.assertEqual(min(placement.estimate(rate=4096))[1],"NCN")

    def test_attention(self):
        cache = [attention.project(x) for x in [(1,0),(0,1)]]
        weights,out = attention.attend((0,1),cache)
        self.assertAlmostEqual(sum(weights),1)
        self.assertAlmostEqual(out,16.6976,places=4)
        self.assertEqual(attention.kv_bytes(2048),192*2**20)
        with self.assertRaises(ValueError):
            attention.attend((0,0),[])

    def test_block_overwrite(self):
        cfg = dict(C0=474, C1=249, W0=-22, W1=127, QB=374, THRESHOLD_Q=-538)
        late = {4,5,6,12,13,14}
        self.assertEqual(overwrite.replay(cfg,{4},"unsafe")[1],[])
        self.assertEqual(overwrite.replay(cfg,late,"unsafe")[1],[6,14])
        drop,events = overwrite.replay(cfg,late,"drop")
        self.assertEqual((len(drop),events),(11,[]))
        self.assertEqual(overwrite.replay(cfg,late,"copy"),overwrite.replay(cfg,set(),"unsafe"))

    def test_ack_loss(self):
        self.assertEqual(delivery.simulate(),[(0,0,0),(1,1,0),(1,1,1),(1,0,1)])


if __name__=="__main__":
    unittest.main()
