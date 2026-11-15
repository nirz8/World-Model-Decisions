import json
from pathlib import Path
import unittest
import numpy as np
from wmd.action_encoding import make_equivalent_frames, action_effect_error, require_protocol


class EncodingScreenTests(unittest.TestCase):
    def test_preserves_executed_commands_and_removes_residual(self):
        rng=np.random.default_rng(2301)
        raw=rng.normal(0,.3,(16,28,28)).astype('float32')
        decode=lambda x: x.reshape(56,32,7).mean(0, dtype=np.float64).astype('float32')
        frames, admissions=make_equivalent_frames(raw,decode)
        for frame in frames.values():
            np.testing.assert_array_equal(decode(frame),decode(raw))
        np.testing.assert_array_equal(frames['raw'],raw)
        self.assertLess(admissions['command_only']['residual_rms'],1e-6)
        self.assertGreater(admissions['permuted']['residual_rms'],.1)
        np.testing.assert_array_equal(np.sort(frames['permuted'].reshape(56,32,7),axis=0),np.sort(raw.reshape(56,32,7),axis=0))
        self.assertGreater(admissions['permuted']['permuted_coordinates'],0)

    def test_command_changing_decoder_does_not_pass(self):
        class DriftingDecoder:
            n=0
            def __call__(self, frame):
                self.n+=1
                return np.full((32,7),self.n*.01,np.float32)
        with self.assertRaises(ValueError):
            make_equivalent_frames(np.zeros((16,28,28),np.float32),DriftingDecoder())

    def test_effect_metric_ignores_shared_position_error(self):
        t5=np.arange(9,dtype=float);t20=t5.copy();t20[2]+=.02
        p5=t5+.03;p20=t20+.03
        self.assertLess(action_effect_error(p5,p20,t5,t20)['eef_effect_error_m'],1e-12)
        self.assertAlmostEqual(action_effect_error(t5,t5,t5,t20)['eef_effect_error_m'],.02)

    def test_scope_cannot_silently_expand(self):
        p=json.loads((Path(__file__).resolve().parents[1]/'configs/action-encoding-2026-11-15.json').read_text())
        require_protocol(p)
        p['new_simulator_trials']=1
        with self.assertRaises(ValueError):require_protocol(p)
