import copy
import json
from pathlib import Path
import unittest

from wmd.coffee_plans import require_protocol, slots, step_contract, validate_prefix
from wmd.coffee_plan_review import answer
from wmd.core import digest

ROOT=Path(__file__).resolve().parents[1]


class CoffeePlanTests(unittest.TestCase):
    def test_allocation_is36_main_plus12_original_candidate_controls(self):
        rows=slots()
        self.assertEqual(len(rows),48)
        self.assertEqual(sum(r['arm']=='full32' for r in rows),36)
        self.assertEqual({r['candidate_seed'] for r in rows if r['arm']=='feedback16'},{195})
        p=json.loads((ROOT/'configs/coffee-plan-comparison-2026-11-09.json').read_text());require_protocol(p)
        for key,value in [('decision_action_index',112),('feedback_control_candidate',196),('primary_branches_maximum',72)]:
            bad={**p,key:value}
            with self.assertRaises(ValueError):require_protocol(bad)
        self.assertEqual(8+36*30+12*31,1460)

    def test_first_execution_uses_anchor_conditioning_then_current_continuation(self):
        def command(n,source='anchor',current='current'):
            return {'kind':'step','candidate':'plan','candidate_input_digest':source,'current_input_digest':current,'steps':n}
        self.assertEqual(step_contract(command(32),96,False,'full32','current','anchor'),(32,'anchor'))
        self.assertEqual(step_contract(command(16),96,False,'feedback16','current','anchor'),(16,'anchor'))
        self.assertEqual(step_contract(command(8,'current'),592,True,'full32','current','anchor'),(8,'current'))
        for count,first,arm,cmd in [(96,False,'full32',command(16)),(96,False,'feedback16',command(32)),
                                    (128,True,'full32',command(16)),(96,False,'full32',command(32,current='stale')),
                                    (600,True,'full32',command(8,'current'))]:
            with self.assertRaises(ValueError):step_contract(cmd,count,first,arm,'current','anchor')

    def test_prefix_is_exact_and_abstention_is_separate(self):
        a=[[0.]*7 for _ in range(96)];p={'origin':210,'decision_action_index':96,'actions':a,'actions_sha256':digest(a)}
        self.assertEqual(validate_prefix(p,210),a)
        bad=copy.deepcopy(p);bad['actions'][95][0]=.2
        with self.assertRaises(ValueError):validate_prefix(bad,210)
        self.assertEqual(answer({'label':'unclear','reason':'Mug hidden'})['label'],'unclear')
        with self.assertRaises(ValueError):answer({'label':'failed','reason':'Mug hidden'})


if __name__=='__main__':unittest.main()
