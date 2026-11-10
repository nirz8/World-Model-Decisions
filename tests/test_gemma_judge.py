import json
import unittest
from wmd.gemma_judge import FACTS,PROMPT,PROMPT_SHA,grade,parse_answer,validate_public


class GemmaJudgeTests(unittest.TestCase):
    def data(self):
        refs=[['no']*3,['no']*3,['yes','no','no'],['yes','no','no'],['yes','yes','no']]+[['yes']*3]*4
        keys=[{'id':str(i),'source':str(i),'kind':'real','reference':dict(zip(FACTS,r))} for i,r in enumerate(refs)]
        for i,kind in [(9,'black'),(10,'missing')]:keys.append({'id':str(i),'source':str(i),'kind':kind,'reference':dict.fromkeys(FACTS,'unclear')})
        keys.append({'id':'11','source':'repeat','kind':'repeat','repeat_of':'5','reference':dict.fromkeys(FACTS,'yes')})
        records={k['id']:{'clean':json.dumps(dict(k['reference'],evidence='visible'))} for k in keys}
        return keys,records

    def test_correct_facts_only_qualify_visible_scope(self):
        k,r=self.data();g=grade(k,r)
        self.assertTrue(g['passed']);self.assertFalse(g['ready_for_eventual_utility_ranking'])

    def test_single_ambiguous_fact_does_not_require_exact_agreement(self):
        k,r=self.data();a=json.loads(r['4']['clean']);a['under_dispenser']='unclear';r['4']['clean']=json.dumps(a)
        self.assertTrue(grade(k,r)['passed'])

    def test_constant_and_all_unclear_fail(self):
        for answer in ('yes','unclear'):
            k,r=self.data()
            for v in r.values():v['clean']=json.dumps(dict.fromkeys(FACTS,answer)|{'evidence':'guess'})
            self.assertFalse(grade(k,r)['passed'])

    def test_black_endpoint_claim_and_false_release_fail(self):
        for cid,fact in [('10','mug_moved'),('2','released')]:
            k,r=self.data();a=json.loads(r[cid]['clean']);a[fact]='yes';r[cid]['clean']=json.dumps(a)
            self.assertFalse(grade(k,r)['passed'])

    def test_incomplete_inventory_and_bad_format_fail_closed(self):
        k,r=self.data();del r['1']
        with self.assertRaises(ValueError):grade(k,r)
        with self.assertRaises(ValueError):parse_answer('{"mug_moved":"yes"}')

    def test_private_inputs_and_wrong_frame_budget_rejected(self):
        frame={'file':'a'*64+'.png','sha256':'a'*64}
        c={'id':'b'*24,'views':[[frame]*8 for _ in range(3)],'fps':20.0,'frame_indices':list(range(8))}
        p={'schema':'wmd.gemma-judge-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,'cases':[c]}
        validate_public(p);c['success']=True
        with self.assertRaises(ValueError):validate_public(p)
        del c['success'];c['views'][0]=[frame]*7
        with self.assertRaises(ValueError):validate_public(p)


if __name__=='__main__':unittest.main()
