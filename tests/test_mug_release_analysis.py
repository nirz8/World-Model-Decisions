import unittest
from wmd.mug_release_analysis import summarize,PLANS
CFG=dict(minimum_held_origins=2,minimum_attained_moving_decisions=4,motion_position_tolerance_m=.003,motion_rotation_tolerance_deg=3.,minimum_rescues_above_best_fixed=1,minimum_headroom_origins=1)
def panel(origin,successes,*,held=True):
    return [dict(origin=origin,plan=p,valid=True,held=held,success=p in successes,motion_error_m=.001,motion_angle_deg=1.,static_geometry_score=0.,actual416_score=int(p in successes),actual448_score=int(p in successes)) for p in PLANS]
class ReleaseAnalysis(unittest.TestCase):
    def test_perfect_fixed_rule_blocks_learning(self):
        r=summarize(panel(1,['inward30'])+panel(2,['inward30']),[1,2],CFG)
        self.assertFalse(r['learning_gate_pass']);self.assertEqual(r['held_release_origins']['rescues_above_best_fixed'],0)
    def test_future_must_beat_geometry_and_fixed_rule(self):
        r=summarize(panel(1,['lower15'])+panel(2,['inward30']),[1,2],CFG)
        self.assertTrue(r['learning_gate_pass']);self.assertEqual(r['held_release_origins']['actual64_future']['successes'],2)
    def test_missing_measurements_are_not_failures(self):
        r=summarize(panel(1,[])[:-1]+panel(2,['here']),[1,2],CFG)
        self.assertFalse(r['panels'][0]['complete']);self.assertIsNone(r['panels'][0]['outcomes']['inward30']);self.assertEqual(r['all_complete_origins']['states'],1)
    def test_failed_preparation_retained_outside_release_subset(self):
        r=summarize(panel(1,['lower15'],held=False)+panel(2,['here']),[1,2],CFG)
        self.assertEqual(r['all_complete_origins']['states'],2);self.assertEqual(r['held_release_origins']['states'],1);self.assertFalse(r['learning_gate_pass'])
    def test_replays_not_counted_as_new_origins(self):
        with self.assertRaises(ValueError):summarize(panel(1,['here'])*2,[1],CFG)
    def test_finite_numpy_scores_have_full_coverage(self):
        import numpy as np
        rows=panel(1,['here'])+panel(2,['here'])
        for r in rows:r['static_geometry_score']=np.float64(1. if r['plan']=='here' else 0.)
        x=summarize(rows,[1,2],CFG)['all_complete_origins']['privileged_current_geometry']
        self.assertEqual(x['states'],2);self.assertEqual(x['successes'],2)
