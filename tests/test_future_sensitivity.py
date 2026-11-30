import unittest
import numpy as np
from wmd.future_sensitivity import intervene, summarize, CONDITIONS, ORIGINS, PLANS, SLOTS


class FutureSensitivityTests(unittest.TestCase):
    def test_only_declared_future_slots_change(self):
        a=np.zeros((1,16,11,28,28),dtype=np.float32);b=a.copy()
        for i in range(5,11):a[:,:,i]=i;b[:,:,i]=i+100
        for c in CONDITIONS:
            r=intervene(a,b,c)
            for i in range(11):
                self.assertTrue(np.array_equal(r[:,:,i],(b if i in SLOTS[c] else a)[:,:,i]))
        self.assertEqual(float(a[0,0,6,0,0]),6)
        b[:,:,0]=1
        with self.assertRaises(ValueError):intervene(a,b,'swap_all')

    def test_selector_separates_action_and_future_dependence(self):
        # Future-following synthetic scorer: plan20's future is better even
        # when attached to action5. Shared-future conditions must tie to5.
        records=[]
        for o in ORIGINS:
            for a in PLANS:
                for r in range(3):
                    for c in CONDITIONS:
                        donor=(25-a) if c=='swap_all' else a
                        records.append(dict(origin=o,plan=a,repeat=r,condition=c,value=float(donor==20)))
        result=summarize(records)
        for row in result['origins']:
            c=row['conditions']
            self.assertEqual(c['own']['choice'],20)
            self.assertEqual(c['swap_all']['choice'],5)
            self.assertEqual(c['shared_future5']['choice'],5)
            self.assertEqual(c['shared_future20']['choice'],5)
        with self.assertRaises(ValueError):summarize(records[:-1])


if __name__=='__main__':unittest.main()
