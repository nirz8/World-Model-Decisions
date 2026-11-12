import unittest
import numpy as np
from wmd.grasp_approaches import PLANS,ORIGINS,STREAMS,edit_actions,action_normalization,slots,summarize
class GraspApproachTests(unittest.TestCase):
    def test_timing_and_spatial_interventions(self):
        a=np.arange(224,dtype=float).reshape(32,7)/224-.5;before=a.copy()
        np.testing.assert_array_equal(edit_actions(a,'base'),a)
        late=edit_actions(a,'late4');np.testing.assert_array_equal(late[:4,6],[-1]*4);np.testing.assert_array_equal(late[4:,6],a[:-4,6]);np.testing.assert_array_equal(late[:,:6],a[:,:6])
        minus,plus=edit_actions(a,'side_minus'),edit_actions(a,'side_plus')
        np.testing.assert_array_equal(minus[:,6],late[:,6]);np.testing.assert_allclose(plus[:8,1]-minus[:8,1],.16)
        np.testing.assert_array_equal(plus[8:],late[8:]);np.testing.assert_array_equal(a,before)
    def test_action_normalization(self):
        stats={'actions_min':[-2]*7,'actions_max':[2]*7};a=np.linspace(-1,1,224).reshape(32,7)
        n=action_normalization(a,stats);np.testing.assert_allclose(2*n,a,atol=1e-7)
        with self.assertRaises(ValueError):action_normalization(a*10,stats)
    def test_same_bank_opportunity_and_oracle_contrast(self):
        rows=slots();baseline=[]
        for x in rows:x.update(completed=True,valid_start=True,success=x['plan']=='late4' and x['origin']==218)
        for o in ORIGINS:
            for i,s in enumerate(STREAMS):baseline.append({'origin':o,'plan':'base','continuation_seed':s,'repeat':i,'success':o==219,'valid_start':True,'completed':True})
        scores=[{'origin':o,'plan':p,'evidence':e,'repeat':r,'value':.9 if p==('late4' if e=='actual_endpoint_oracle' and o==218 else 'base') else .1}
            for o in ORIGINS for p in PLANS for e in ('native_prediction','reencoded_prediction','actual_endpoint_oracle') for r in range(3)]
        out=summarize(rows,baseline,scores);self.assertEqual(out['informative_origins'],[218,219]);self.assertEqual(out['bank_ceiling'],.5)
        self.assertEqual(out['evidence_cells']['actual_endpoint_oracle']['native_mean'],.5)
        self.assertEqual(out['evidence_cells']['reencoded_prediction']['native_mean'],.25)
