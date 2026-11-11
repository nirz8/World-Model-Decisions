import copy
import json
from pathlib import Path
import unittest
import tempfile
import contextlib
from types import SimpleNamespace,ModuleType
from unittest.mock import patch
from wmd.adapters.cosmos import CosmosCandidateModel,sampling_profile
from wmd.coffee_sampling import ORIGINS,STREAMS,legal_delta,require_protocol,slots,summarize

class SamplingTests(unittest.TestCase):
    def data(self):
        rows=slots();baseline=[];values={}
        for r in rows:r.update(valid_start=True,completed=True,success=True,status='finished')
        for o in ORIGINS:
            values[str(o)]={'5':.2,'20':.3}
            for s in STREAMS:baseline.append({'origin':o,'continuation_seed':s,'valid_start':True,'completed':True,'success':False})
        return rows,baseline,values

    def test_fixed_allocation(self):
        p=json.loads(Path('configs/coffee-sampling-2026-11-11.json').read_text());require_protocol(p)
        self.assertEqual(len(slots()),12)
        for key,value in [('alternative_denoising_steps',40),('new_states',1),('visual_judge_calls',1),('max_episode_actions',700)]:
            q=copy.deepcopy(p);q[key]=value
            with self.assertRaises(ValueError):require_protocol(q)

    def test_decision_utility_and_origin_grouping(self):
        r,b,v=self.data();s=summarize(r,b,v)
        self.assertTrue(s['complete']);self.assertEqual(s['twenty_minus_first']['states'],4)
        self.assertEqual(s['first_mean'],0);self.assertEqual(s['always_twenty_mean'],1)
        self.assertEqual(s['native_mean'],1);self.assertEqual(s['uniform_mean'],.5)

    def test_unknown_is_not_failure_and_ties_choose_first(self):
        r,b,v=self.data();r[0]['success']=None;r[0]['completed']=False
        s=summarize(r,b,v);self.assertFalse(s['complete']);self.assertEqual(s['new_unknown'],1)
        self.assertNotIn('first_mean',s)
        r,b,v=self.data()
        for x in r:x['success']=False
        for value in v.values():value['20']=value['5']
        s=summarize(r,b,v);self.assertEqual(s['optimistic_mean_gain_over_first'],0)
        self.assertTrue(all(x['native_selected']==5 for x in s['origins'].values()))

    def test_default_metadata_is_unchanged_and_alternative_is_explicit(self):
        old={'precision':'bfloat16','native_parity_qualified':False};saved=copy.deepcopy(old)
        self.assertIs(sampling_profile(old,5),old)
        self.assertEqual(sampling_profile(old,20),dict(old,joint_denoising_steps=20))
        self.assertEqual(old,saved)
        for step in (True,0,10,21):
            with self.assertRaises(ValueError):sampling_profile(old,step)

    def test_stdlib_legal_image_delta_and_proprio_checks(self):
        import numpy as np
        from wmd.observation_bundle import IMAGES,PROPRIO
        old={k:np.full((224,224,3),i+1,np.uint8) for i,k in enumerate(IMAGES)}
        old.update({k:np.zeros(shape,np.float64) for k,shape in PROPRIO.items()})
        new={k:v.copy() for k,v in old.items()};new[IMAGES[0]][0,0,0]+=1
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/'a.npz',Path(t)/'b.npz';np.savez_compressed(a,**old);np.savez_compressed(b,**new)
            d=legal_delta(a,b);self.assertEqual(d,{'max_abs':1,'changed_channels':1,'proprio_exact':True,'views_distinct':True})
            new['robot0_eef_pos'][0]=.01;np.savez_compressed(b,**new)
            self.assertFalse(legal_delta(a,b)['proprio_exact'])

    def test_requested_budget_reaches_joint_sampler_with_default_unchanged(self):
        import numpy as np
        model=CosmosCandidateModel.__new__(CosmosCandidateModel)
        model.runtime_profile={'precision':'bfloat16'};model.cfg=SimpleNamespace(flip_images=True)
        model.model=object();model.stats={};calls=[]
        evaluator=ModuleType('cosmos_policy.experiments.robot.robocasa.run_robocasa_eval')
        evaluator.prepare_observation=lambda observation,flip_images:observation
        utils=ModuleType('cosmos_policy.experiments.robot.cosmos_utils');utils.t5_text_embeddings_cache={'task':object()}
        def sample(*args,**kwargs):
            calls.append(kwargs);return {'actions':np.zeros((32,7)), 'future_image_predictions':{},'value_prediction':.4}
        utils.get_action=sample
        with patch.dict('sys.modules',{'torch':SimpleNamespace(inference_mode=contextlib.nullcontext),
            evaluator.__name__:evaluator,utils.__name__:utils}):
            first=model.generate({},'task',195)
            alternative=model.generate({},'task',195,denoising_steps=20)
        self.assertEqual([c['num_denoising_steps_action'] for c in calls],[5,20])
        self.assertTrue(all(c['generate_future_state_and_value_in_parallel'] for c in calls))
        self.assertIs(first['runtime_profile'],model.runtime_profile)
        self.assertEqual(alternative['runtime_profile']['joint_denoising_steps'],20)

if __name__=='__main__':unittest.main()
