import math,tempfile,unittest
from pathlib import Path
from wmd.release_comparison import desired_actions,tail_actions,write_actions,choose,candidate_order,slots
from wmd.recovery_calibration import read_commands

class ReleaseComparisonTests(unittest.TestCase):
    def test_only_choice_is_gripper_sign(self):
        a,b=desired_actions('open'),desired_actions('hold')
        self.assertEqual(len(a),32)
        self.assertTrue(all(x[:6]==y[:6]==[0.]*6 and x[6]==-1 and y[6]==1 for x,y in zip(a,b)))
    def test_tail_has_identical_neutral_gripper_and_physical_displacements(self):
        r=[[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]];out=[.6,-.8,0.];a=tail_actions(out,r)
        self.assertEqual(len(a),600-416);self.assertTrue(all(x[3:]==[0.]*4 for x in a))
        world=[sum(r[i][j]*.05*sum(x[j] for x in a) for j in range(3)) for i in range(3)]
        for actual,expected in zip(world,[.32*.6,-.32*.8,.048]):self.assertAlmostEqual(actual,expected)
        self.assertEqual(a[-72:],[[0.]*7 for _ in range(72)])
    def test_bad_frame_rejected(self):
        with self.assertRaises(ValueError):tail_actions([1.,0.,0.],[[2.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
    def test_portable_numpy_payload_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.npz';a=desired_actions('open');write_actions(p,a);self.assertEqual(read_commands(p,32),a)
            with self.assertRaises(FileExistsError):write_actions(p,a)
    def test_predeclared_controls_not_new_independent_origins(self):
        a=slots();self.assertEqual(len(a),18);self.assertEqual(sum(x['repeat']==0 for x in a),16);self.assertEqual(len({x['origin'] for x in a}),4)
    def test_ties_use_frozen_order_not_outcomes(self):
        order=candidate_order('e218-body_target');self.assertEqual(choose({'open':.5,'hold':.5},order),order[0]);self.assertEqual(choose({'open':.51,'hold':.5},order),'open')
        with self.assertRaises(ValueError):choose({'open':float('nan'),'hold':.5},order)
