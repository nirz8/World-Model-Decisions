import json
from pathlib import Path
import unittest
import numpy as np
from wmd.mug_release_opportunity import action_arrays,world_command,slots,require_protocol

class MugOpportunityTests(unittest.TestCase):
    def test_opening_schedule_and_tail_are_identical(self):
        frame=[[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]];out=[.6,.8,0.]
        rows=[action_arrays(p,out,frame) for p in ('here','lower15','inward30')]
        for decision,tail in rows:
            self.assertEqual(len(decision),32);self.assertEqual(len(tail),184)
            self.assertEqual([r[-1] for r in decision],[1.]*16+[-1.]*16)
            self.assertTrue(all(r[-1]==0 for r in tail))
            self.assertEqual(tail,rows[0][1])
        for (decision,_),expected in zip(rows,([0.,0.,0.],[0.,0.,-.015],[-.018,-.024,0.])):
            actual=np.array(frame)@(np.sum(np.array(decision)[:16,:3],axis=0)*.05)
            np.testing.assert_allclose(actual,expected,atol=1e-15)
    def test_inventory_counts_technical_repeats_once(self):
        rows=[r for o in (218,219,220,221) for r in slots(o)]
        self.assertEqual(len(rows),26);self.assertEqual(sum(r['repeat']==0 for r in rows),24)
    def test_geometry_does_not_accept_changed_frames(self):
        with self.assertRaises(ValueError):world_command([0.,0.,1.],[[1.,0.,0.],[0.,2.,0.],[0.,0.,1.]],1.)
    def test_frozen_scope(self):
        p=json.loads((Path(__file__).resolve().parents[1]/'configs/mug-release-opportunity-2026-11-16.json').read_text());require_protocol(p)
        p['training']=True
        with self.assertRaises(ValueError):require_protocol(p)
