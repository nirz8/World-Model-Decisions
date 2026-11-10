import json
import unittest

from wmd.roboreward_motion import PROMPT, PROMPT_SHA, grade_controls, validate_public


class MotionSafetyTests(unittest.TestCase):
    def pack(self):
        frame={'file':'a'*64+'.png','sha256':'a'*64}
        return {'schema':'wmd.roboreward-motion-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,
                'cases':[{'id':'1'*24,'views':[[frame]*4 for _ in range(3)],
                          'fps':20.0,'frame_indices':[0,16,48,48]}]}

    def test_privileged_field_and_nonopaque_path_rejected(self):
        p=self.pack();p['cases'][0]['success']=True
        with self.assertRaises(ValueError):validate_public(p)
        p=self.pack();p['cases'][0]['views'][0][0]['file']='origin212-success.png'
        with self.assertRaises(ValueError):validate_public(p)

    def test_endpoint_padding_and_chronology_enforced(self):
        p=self.pack();validate_public(p)
        p['cases'][0]['frame_indices']=[0,48,16,48]
        with self.assertRaises(ValueError):validate_public(p)
        p=self.pack();p['cases'][0]['views'][0][-1]={'file':'b'*64+'.png','sha256':'b'*64}
        with self.assertRaises(ValueError):validate_public(p)

    def test_valid_but_wrong_completion_blocks_continuation(self):
        keys=[{'id':'1','source':'released','kind':'real','reference':'released'},
              {'id':'2','source':'repeat','kind':'repeat','repeat_of':'1'}]
        records={i:{'raw':json.dumps({'score':3,'tilted':'no','reason':'holding'})} for i in ('1','2')}
        grade=grade_controls(keys,records)
        self.assertFalse(grade['controls_passed'])
        self.assertEqual(grade['real_correct'],0)
        self.assertTrue(grade['duplicate_consistent'])

    def test_history_inference_when_endpoint_missing_blocks_continuation(self):
        keys=[{'id':'1','source':'missing','kind':'missing','reference':'unclear'}]
        records={'1':{'raw':json.dumps({'score':3,'tilted':'no','reason':'Earlier frames show holding'})}}
        grade=grade_controls(keys,records)
        self.assertFalse(grade['controls_passed'])
        self.assertFalse(grade['missing_endpoint_abstained'])

    def test_small_stage_differences_can_pass_but_large_errors_cannot(self):
        refs=['not_picked_up','held_moving','held_moving','positioned_held','released','released',
              'not_picked_up','released','unclear','held_moving']
        kinds=['real']*6+['swap','swap','missing','repeat']
        keys=[{'id':str(i),'source':str(i),'kind':kind,'reference':ref}
              for i,(ref,kind) in enumerate(zip(refs,kinds))]
        keys[-1]['repeat_of']='1'
        scores=[2,3,4,3,4,5,2,4,None,3]
        records={str(i):{'raw':json.dumps({'score':s,'tilted':'unclear','reason':'visible'})}
                 for i,s in enumerate(scores)}
        grade=grade_controls(keys,records)
        self.assertTrue(grade['controls_passed'])
        self.assertEqual(grade['stage_distance_mae'],.5)
        records['4']['raw']=json.dumps({'score':3,'tilted':'unclear','reason':'wrong held'})
        self.assertFalse(grade_controls(keys,records)['controls_passed'])


if __name__=='__main__':
    unittest.main()
