import copy
import json
import unittest
from wmd.roboreward import PROMPT,PROMPT_SHA,grade,parse_answer,validate_public

class RoboRewardTests(unittest.TestCase):
    def row(self,score):return {'raw':json.dumps({'score':score,'tilted':'unclear','reason':'visible state'})}
    def fixture(self):
        keys=[{'id':'a','kind':'base','domain':'actual','reference':'not_picked_up'},
              {'id':'b','kind':'base','domain':'actual','reference':'positioned_held'},
              {'id':'c','kind':'base','domain':'actual','reference':'released'},
              {'id':'blank','kind':'blank','domain':'control','reference':None},
              {'id':'repeat','kind':'repeat','domain':'control','reference':'not_picked_up','repeat_of':'a'}]
        return keys,dict(zip(('a','b','c','blank','repeat'),map(self.row,(1,4,5,None,1))))
    def test_correct_controls_do_not_imply_full_qualification(self):
        k,r=self.fixture();g=grade(k,r)
        self.assertTrue(g['real_control_gate']);self.assertFalse(g['ready_for_research_attribution'])
    def test_all_unclear_fails(self):
        k,r=self.fixture();g=grade(k,{i:self.row(None) for i in r})
        self.assertFalse(g['real_control_gate']);self.assertEqual(g['coverage'],0)
    def test_constant_majority_cannot_hide_missed_success(self):
        k,r=self.fixture()
        for i in range(30):k.append({'id':str(i),'kind':'base','domain':'actual','reference':'not_picked_up'});r[str(i)]=self.row(1)
        r['b']=self.row(1);r['c']=self.row(1)
        g=grade(k,r);self.assertGreater(g['agreement'],.9);self.assertFalse(g['real_control_gate'])
    def test_blank_repeat_and_false_release_fail(self):
        for cid in ('blank','repeat','a'):
            k,r=self.fixture();r[cid]=self.row(5);self.assertFalse(grade(k,r)['real_control_gate'])
    def test_missing_or_invalid_response(self):
        k,r=self.fixture();r.pop('b')
        with self.assertRaises(ValueError):grade(k,r)
        k,r=self.fixture();r['b']={'raw':'invented'};self.assertFalse(grade(k,r)['real_control_gate'])
    def test_parser_keeps_quality_separate(self):
        a=parse_answer('{"score":5,"tilted":"yes","reason":"released but tilted"}')
        self.assertEqual(a['stage'],'released');self.assertEqual(a['tilted'],'yes')
        self.assertEqual(parse_answer('ANSWER: 3')['stage'],'held_moving')
        for score in (0,6,True,5.0):
            with self.assertRaises(ValueError):parse_answer(json.dumps({'score':score,'tilted':'no','reason':''}))
    def test_public_pack_rejects_private_fields_and_paths(self):
        im={'file':'a'*64+'.png','sha256':'a'*64}
        p={'schema':'wmd.roboreward-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,'cases':[{'id':'b'*24,'target':[im]*3}]}
        validate_public(p)
        for field in ('origin','outcome','reference','domain'):
            q=copy.deepcopy(p);q['cases'][0][field]=True
            with self.assertRaises(ValueError):validate_public(q)
        q=copy.deepcopy(p);q['cases'][0]['target'][0]['file']='../../key.json'
        with self.assertRaises(ValueError):validate_public(q)

if __name__=='__main__':unittest.main()
