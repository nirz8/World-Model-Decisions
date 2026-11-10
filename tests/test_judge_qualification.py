import copy
import json
import unittest

from wmd.judge_qualification import (PROMPT, PROMPT_SHA, FEATURES, grade, parse_answer,
                                     reference, require_readiness, validate_public)


class JudgeQualificationTests(unittest.TestCase):
    def keys(self):
        values=[('a','yes','no'),('b','no','yes'),('c','no','no')]
        base=[{'id':i,'kind':'base','origin':210+n,'reference':dict(zip(FEATURES,(x,y)))}
              for n,(i,x,y) in enumerate(values)]
        return base+[{'id':'blank','kind':'blank','origin':None,'reference':dict.fromkeys(FEATURES,'unclear')},
                     {'id':'repeat','kind':'repeat','origin':210,'repeat_of':'a','reference':base[0]['reference']}]

    def responses(self):
        return {k['id']:json.dumps(dict(k['reference'],reason='visible evidence')) for k in self.keys()}

    def test_known_good_is_only_recognition(self):
        g=grade(self.keys(),self.responses(),sanity=True)
        self.assertTrue(g['stage_passed'])
        self.assertFalse(g['ready_for_research_attribution'])
        self.assertEqual(g['origin_count'],3)

    def test_abstention_cannot_pass_by_hiding_errors(self):
        r={k:json.dumps(dict.fromkeys(FEATURES,'unclear')|{'reason':'cannot see'}) for k in self.responses()}
        g=grade(self.keys(),r)
        self.assertFalse(g['stage_passed'])
        self.assertEqual(g['metrics'][FEATURES[0]]['coverage'],0)
        self.assertEqual(g['metrics'][FEATURES[0]]['balanced_recall'],0)

    def test_always_positive_and_constant_negative_fail(self):
        for answer in ('yes','no'):
            r={k:json.dumps(dict.fromkeys(FEATURES,answer)|{'reason':'constant'}) for k in self.responses()}
            self.assertFalse(grade(self.keys(),r)['stage_passed'])

    def test_partial_inventory_and_bad_parse_fail(self):
        r=self.responses();r.pop('a')
        with self.assertRaises(ValueError):grade(self.keys(),r)
        r=self.responses();r['a']='{"reason":"missing fields"}'
        g=grade(self.keys(),r,sanity=True)
        self.assertEqual(g['invalid_outputs'],['a'])
        self.assertFalse(g['stage_passed'])

    def test_repeat_mismatch_and_blank_hallucination_fail(self):
        for target in ('blank','repeat'):
            r=self.responses();r[target]=json.dumps(dict.fromkeys(FEATURES,'yes')|{'reason':'invented'})
            self.assertFalse(grade(self.keys(),r,sanity=True)['stage_passed'])

    def test_private_payload_and_path_rejected(self):
        im={'file':'a'*64+'.png','sha256':'a'*64}
        p={'schema':'wmd.state-judge-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,
           'cases':[{'id':'a'*24,'anchor':[im]*3,'target':[im]*3}]}
        validate_public(p)
        for field in ('outcome','origin','reference'):
            bad=copy.deepcopy(p);bad['cases'][0][field]=True
            with self.assertRaises(ValueError):validate_public(bad)
        bad=copy.deepcopy(p);bad['cases'][0]['target'][0]['file']='../../private-key.json'
        with self.assertRaises(ValueError):validate_public(bad)
        bad=copy.deepcopy(p);bad['cases'][0]['id']='../../private-key.json'
        with self.assertRaises(ValueError):validate_public(bad)

    def test_reference_is_present_state_not_eventual_outcome(self):
        t={'object_position':[0,0,.1],'gripper_object_distance':.05,'target_xy_distance':.3,
           'target_abs_z_distance':.2,'native_success':False,'counter_contact':False}
        self.assertEqual(reference(t,0),dict(zip(FEATURES,('yes','no'))))
        t['object_position'][2]=.02
        self.assertIsNone(reference(t,0)[FEATURES[0]])
        t['native_success']=True
        with self.assertRaises(ValueError):reference(t,0)

    def test_scopes_cannot_be_silently_promoted(self):
        record={'schema':'wmd.judge-readiness.v1','qualified':True,'scope':'real-image state recognition',
                **dict.fromkeys(('model_revision','prompt_sha256','input_domain','evaluation_sha256','protocol_sha256'),'hash')}
        require_readiness(record,'real-image state recognition')
        with self.assertRaises(ValueError):require_readiness(record,'generated-image ranking')

    def test_schema_rejects_unsupported_values(self):
        for value in (True,None,.9,'probably'):
            with self.assertRaises(ValueError):parse_answer(json.dumps({FEATURES[0]:value,FEATURES[1]:'no','reason':'x'}))


if __name__=='__main__':unittest.main()
