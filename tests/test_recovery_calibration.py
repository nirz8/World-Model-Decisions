import tempfile
import unittest
from pathlib import Path
import numpy as np
from wmd.recovery_calibration import phase_target, recovery_command, read_commands


class RecoveryCalibrationTests(unittest.TestCase):
    def test_frozen_phases_and_no_object_input(self):
        self.assertEqual([phase_target(i, 'recover_plus')[0] for i in (0,4,16,28,44,52)],
                         ['open','retreat','realign','reapproach','close','lift'])
        self.assertEqual(phase_target(16,'recover_minus'), ('realign',[0.,-.04,.04],-1.))
        self.assertEqual(phase_target(44,'recover_plus')[2],1.)

    def test_robot_frame_feedback_and_clipping(self):
        rotation=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        anchor=np.array([1.,2.,3.]);current=anchor+rotation@np.array([0.,.02,.04])
        a,phase,target=recovery_command(16,'recover_plus',anchor,current,rotation)
        np.testing.assert_allclose(a,[0.,.4,0.,0.,0.,0.,-1.],atol=1e-13)
        np.testing.assert_allclose(target,anchor+[-.04,0.,.04])
        changed,_,same_target=recovery_command(16,'recover_plus',anchor,current,rotation,np.eye(3))
        np.testing.assert_allclose(same_target,target)
        np.testing.assert_allclose(changed[:3],[-.4,0.,0.],atol=1e-13)
        b,_,_=recovery_command(4,'recover_plus',anchor,anchor-[0.,0.,1.],rotation)
        self.assertEqual(b[2],.8)
        with self.assertRaises(ValueError):recovery_command(4,'recover_plus',[float('nan')]*3,current,rotation)

    def test_recorded_array_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'commands.npz';a=np.arange(448,dtype=np.float64).reshape(64,7)
            np.savez_compressed(p,actions=a)
            self.assertEqual(read_commands(p,64),a.tolist())
            with self.assertRaises(AssertionError):read_commands(p,32)
