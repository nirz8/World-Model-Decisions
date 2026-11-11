import copy,json,unittest
from pathlib import Path
from wmd.core import digest
from wmd.independent_cases import ORIGINS,PLANS,STREAMS,EVIDENCE,require_protocol,slots,validate_prefix,summarize
from wmd.endpoint_oracle import pixel_slice
class IndependentCasesTests(unittest.TestCase):
    def setUp(self):
        self.rows=slots();self.origins={str(o):{'eligible':True,'plans':{str(p):{'manifest':{'value':.3 if p==20 else .2}} for p in PLANS}} for o in ORIGINS}
        for x in self.rows:x.update(valid_start=True,completed=True,success=(x['plan_steps']==20 if x['origin'] in (218,219) else x['plan_steps']==5))
    def test_fresh_origins_full_inventory(self):
        self.assertEqual(len(self.rows),24);self.assertEqual(set(x['origin'] for x in self.rows),set(range(218,222)))
        self.assertEqual(len({(x['origin'],x['plan_steps'],x['continuation_seed']) for x in self.rows}),24)
    def test_same_codec_oracle_selection_effect(self):
        scores=[{'origin':o,'plan_steps':p,'evidence':e,'repeat':r,'value':.8 if p==(20 if e!='actual_endpoint_oracle' or o in (218,219) else 5) else .2}
            for o in ORIGINS for p in PLANS for e in EVIDENCE for r in range(3)]
        s=summarize(self.rows,self.origins,scores)
        self.assertEqual(s['always_twenty_mean'],.5);self.assertEqual(s['bank_ceiling'],1)
        self.assertEqual(s['evidence_cells']['actual_endpoint_oracle']['native_mean'],1)
        self.assertEqual(s['contrasts'][1]['paired_native_utility']['mean_difference'],.5)
    def test_missing_outcome_is_unknown(self):
        self.rows[0]['success']=None;s=summarize(self.rows,self.origins)
        self.assertFalse(s['primary_panel_complete']);self.assertEqual(s['unknown'],1)
    def test_unavailable_prefix_is_not_failure(self):
        for x in self.rows:
            if x['origin']==218:x.update(success=None,completed=False,status='unavailable_prefix_success')
        self.origins['218']={'eligible':False,'reason':'native_success_during_prefix'}
        s=summarize(self.rows,self.origins);self.assertFalse(s['origins']['218']['eligible']);self.assertEqual(s['unknown'],6)
    def test_duplicate_scores_rejected(self):
        x={'origin':218,'plan_steps':5,'evidence':EVIDENCE[0],'repeat':0,'value':.2}
        with self.assertRaises(ValueError):summarize(self.rows,self.origins,[x,x])
    def test_prefix_identity_and_old_seeds(self):
        a=[[0.]*7 for _ in range(96)];p={'origin':218,'decision_action_index':96,'actions':a,'actions_sha256':digest(a)}
        self.assertEqual(validate_prefix(p,218),a)
        with self.assertRaises(ValueError):validate_prefix(p,210)
        p['actions'][0][0]=.1
        with self.assertRaises(ValueError):validate_prefix(p,218)
    def test_future_frame_map_and_contract(self):
        self.assertEqual([(pixel_slice(i).start,pixel_slice(i).stop) for i in (7,8,9)],[(25,29),(29,33),(33,37)])
        with self.assertRaises(ValueError):pixel_slice(5)
        c=json.loads((Path(__file__).resolve().parents[1]/'configs/independent-cases-2026-11-11.json').read_text());require_protocol(c)
        c['origins'][0]=210
        with self.assertRaises(ValueError):require_protocol(c)
