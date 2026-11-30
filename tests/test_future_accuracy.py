"""Direction/choice accounting with planted improvements, reversals and ties."""
import importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('accuracy',Path(__file__).resolve().parents[1]/'diagnostics/future_accuracy_2026-11-22/analyze.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class AccuracyAccounting(unittest.TestCase):
    def fixture(self):
        keys=[{'origin':o,'plan_steps':p,'successes':([1,0,0] if p==5 else [1,1,1]) if o==210 else ([1,1,1] if o==212 else [0,0,0])} for o in a.O for p in a.P]
        scores=[{'origin':o,'plan':p,'repeat':r,'condition':c,'value':.2 if p==5 else .3,'duplicate':False} for o in a.O for p in a.P for r in range(3) for c in a.C]
        return scores,keys
    def test_improvement_without_choice_gain(self):
        s,k=self.fixture()
        for row in s:
            if row['origin']==210 and row['condition']=='actual' and row['plan']==20:row['value']=.4
        d=a.decisions(s,k)
        self.assertGreater(d['contrasts']['bridge-to-actual'][0]['mean_margin_delta'],0)
        self.assertEqual(d['cached_selected_successes_out_of_12'],dict.fromkeys(a.C,6))
    def test_reversal_is_harm(self):
        s,k=self.fixture()
        for row in s:
            if row['origin']==210 and row['condition']=='actual' and row['plan']==20:row['value']=.1
        d=a.decisions(s,k);change=d['contrasts']['bridge-to-actual'][0]
        self.assertLess(change['mean_margin_delta'],0);self.assertEqual(change['selected_success_delta'],-2)
        self.assertEqual(d['cached_selected_successes_out_of_12']['actual'],4)
    def test_exact_tie_uses_five_and_missing_entry_rejected(self):
        s,k=self.fixture()
        for row in s:row['value']=.2
        d=a.decisions(s,k)
        self.assertTrue(all(x['chosen']==5 for rows in d['conditions'].values() for x in rows))
        with self.assertRaises(AssertionError):a.decisions(s[:-1],k)
if __name__=='__main__':unittest.main()
