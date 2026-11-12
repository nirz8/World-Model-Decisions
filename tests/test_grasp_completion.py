import unittest
from wmd.grasp_completion import continuation_steps,validate_command,slots,summarize
class GraspCompletionTests(unittest.TestCase):
    def test_budget_counts_every_scripted_action(self):
        boundaries=list(range(192,600,16));self.assertEqual(len(boundaries),26)
        self.assertEqual(sum(continuation_steps(x) for x in boundaries),408)
        self.assertEqual(continuation_steps(592),8)
        for invalid in (128,191,193,600,True):
            with self.assertRaises(ValueError):continuation_steps(invalid)
    def test_wrong_model_conditioning_or_length_rejected(self):
        command={'kind':'step','candidate':'x','candidate_input_digest':'a','current_input_digest':'a','steps':16}
        self.assertEqual(validate_command(command,192,'a'),16)
        for patch in ({'candidate_input_digest':'b'},{'current_input_digest':'b'},{'steps':32},{'private_outcome':True}):
            with self.assertRaises(ValueError):validate_command({**command,**patch},192,'a')
    def test_unknown_does_not_become_failure_or_improvement(self):
        rows=slots();self.assertEqual(len(rows),36)
        self.assertEqual(summarize(rows,[])['new_unknown'],36)
        self.assertFalse(summarize(rows,[])['complete'])
    def test_time_matched_control_does_not_replace_original_reference(self):
        rows=slots();baseline=[]
        for r in rows:r.update(completed=True,valid_start=True,success=r['plan']!='base_hold')
        for o in (218,219,220,221):
            for seed in (195,196,197):baseline.append({'origin':o,'continuation_seed':seed,'completed':True,'valid_start':True,'success':o==219})
        result=summarize(rows,baseline)
        self.assertEqual(result['fixed_plan_successes'],{'original':3,'base_hold':0,'body_target':12,'handle_target':12})
        rim_original=next(x for x in result['contrasts'] if x['plan']=='body_target' and x['reference']=='original')
        self.assertEqual((rim_original['wins'],rim_original['losses'],rim_original['ties']),(9,0,3))
if __name__=='__main__':unittest.main()
