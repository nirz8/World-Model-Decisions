import unittest
from wmd.placement_repair import Controller,geometry
from wmd.placement_release import ReleaseController

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.f=geometry([0.,-.15,1.03],[0.,0.,1.],[0.,0.,-.05]);self.r=[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]
    def test_hover_gate_can_open_when_precise_gate_cannot(self):
        old=Controller(self.f,self.r);new=ReleaseController(self.f,self.r)
        for i in range(189,193):
            a=old.target(i,[0.,-.031,1.074],[.03,-.031,1.114]);b=new.target(i,[0.,-.031,1.074],[.03,-.031,1.114])
        self.assertEqual(a[1],1.);self.assertEqual(b[1],-1.)
    def test_parent_gate_cannot_open_after_fewer_than_four_samples(self):
        c=ReleaseController(self.f,self.r);d=self.f['desired_object_position']
        for i in (192,193,194):self.assertEqual(c.target(i,d,[0.,0.,1.1])[1],1.)
        self.assertEqual(c.target(195,d,[0.,0.,1.1])[1],-1.)
    def test_outside_target_never_opens(self):
        c=ReleaseController(self.f,self.r)
        for i in range(408):self.assertEqual(c.target(i,[0.,-.05,1.074],[.03,-.05,1.114])[1],1.)
    def test_carry_schedule_is_identical_before_384(self):
        a=Controller(self.f,self.r);b=ReleaseController(self.f,self.r)
        for i in range(192):
            obj=[0.,-.15+.00065*i,1.03+.0002*i];eef=[obj[0]+.03,obj[1],obj[2]+.04]
            self.assertEqual(a.target(i,obj,eef),b.target(i,obj,eef))
        self.assertIsNone(b.release_index)
