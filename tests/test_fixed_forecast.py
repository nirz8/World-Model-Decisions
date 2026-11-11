import copy
import json
from pathlib import Path
import unittest
import numpy as np
from wmd.fixed_forecast import require_protocol,validate_public,repeated_vector_mean,analyze_scores

class FixedForecastTests(unittest.TestCase):
    def setUp(self):
        self.keys=[{'origin':o,'plan_steps':p,'successes':([1,0,0] if p==5 else [1,1,1]) if o==210 else ([1,1,1] if o==212 else [0,0,0])}
                   for o in (210,211,212,213) for p in (5,20)]
        self.records=[{'origin':o,'plan_steps':p,'future_steps':f,'value_steps':v,'repeat':r,
                      'value':.7 if p==(20 if f==20 else 5) else .2}
                      for o in (210,211,212,213) for p in (5,20) for f in (1,20) for v in (1,20) for r in range(3)]
    def test_fixed_action_effect_is_grouped(self):
        x=analyze_scores(self.records,self.keys)
        self.assertEqual(x['utility_informative_origins'],[210])
        self.assertAlmostEqual(x['cells']['f1-v1']['native_mean'],1/3)
        self.assertEqual(x['cells']['f20-v1']['native_mean'],.5)
        self.assertAlmostEqual(x['contrasts'][0]['native_utility_delta'],1/6)
        self.assertEqual(x['contrasts'][2]['native_utility_delta'],0)
    def test_missing_and_duplicate_are_unknown(self):
        for data in (self.records[:-1],self.records+self.records[:1]):
            with self.assertRaises(ValueError):analyze_scores(data,self.keys)
    def test_tie_chooses_first(self):
        for r in self.records:r['value']=.4
        x=analyze_scores(self.records,self.keys)
        self.assertTrue(all(o['selected']==5 for c in x['cells'].values() for o in c['origins']))
    def test_decoder_ignores_partial_tail(self):
        v=np.arange(9,dtype=np.float32)/8
        tiled=np.tile(v,1394)[:16*28*28].reshape(16,28,28)
        np.testing.assert_array_equal(repeated_vector_mean(tiled),v)
        with self.assertRaises(ValueError):repeated_vector_mean([np.nan]*9)
    def test_decoder_nonbinary_repetition_roundtrip(self):
        v=np.array([.31415926,-.28348921,.18769231,-.22911372,.01882715,.77219313,-.33812345,.12657231,-.93341957],np.float32)
        tiled=np.tile(v,1394)[:16*28*28].reshape(16,28,28)
        np.testing.assert_array_equal(repeated_vector_mean(tiled),v)
    def test_no_private_fields(self):
        pack={'schema':'wmd.fixed-action-input.v1','cases':[{'id':f'{i:024x}','origin':o,'plan_steps':p,
              'observation':f'e{o}','candidate':f'e{o}-p{p}','input_digest':'a'*64,'candidate_digest':'b'*64}
              for i,(o,p) in enumerate((o,p) for o in (210,211,212,213) for p in (5,20))]}
        validate_public(pack)
        for field in ('successes','true_proprio','actual_future'):
            changed=copy.deepcopy(pack);changed['cases'][0][field]=[]
            with self.assertRaises(ValueError):validate_public(changed)
    def test_frozen_allocation(self):
        cfg=json.loads((Path(__file__).resolve().parents[1]/'configs/fixed-action-forecast-2026-11-11.json').read_text())
        require_protocol(cfg);cfg['max_total_generation_calls']+=1
        with self.assertRaises(ValueError):require_protocol(cfg)
