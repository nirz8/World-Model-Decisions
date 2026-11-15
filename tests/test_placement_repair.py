import unittest
from wmd.placement_repair import Controller, geometry


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.g = geometry([0., -.15, 1.03], [0., 0., 1.], [0., 0., -.05])
        self.r = [[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]

    def test_support_level_is_bottom_not_centre(self):
        self.assertEqual(self.g['outward'], [0., -1., 0.])
        self.assertAlmostEqual(self.g['desired_object_position'][2]-.05, 1.003)
        self.assertAlmostEqual(self.g['desired_object_position'][1], -.015)

    def test_release_requires_time_and_four_stable_commands(self):
        c=Controller(self.g,self.r);d=self.g['desired_object_position']
        for i in range(192):self.assertEqual(c.target(i,d,[0.,0.,1.1])[1],1.)
        self.assertEqual(c.target(192,[0.,-.15,1.03],[0.,0.,1.1])[1],1.)
        for i in range(193,196):self.assertEqual(c.target(i,d,[0.,0.,1.1])[1],1.)
        self.assertEqual(c.target(196,d,[0.,0.,1.1])[1],-1.)
        self.assertEqual(c.release_index,196)

    def test_unreachable_target_never_opens(self):
        c=Controller(self.g,self.r)
        for i in range(408):self.assertEqual(c.target(i,[0.,-.15,1.03],[0.,-.15,1.08])[1],1.)
        self.assertIsNone(c.release_index)

    def test_open_motion_uses_frozen_hand_anchor(self):
        c=Controller(self.g,self.r);d=self.g['desired_object_position'];anchor=[.02,-.015,1.1]
        for i in range(189,193):c.target(i,d,anchor)
        goal,grip,phase=c.target(192+56,[9.,9.,9.],[8.,8.,8.])
        self.assertEqual(grip,-1.);self.assertEqual(phase,'withdraw')
        self.assertAlmostEqual(goal[0],anchor[0]);self.assertAlmostEqual(goal[1],anchor[1]-.34)
        self.assertAlmostEqual(goal[2],anchor[2]+.045)

    def test_kinematic_fixture_completes_without_early_open(self):
        # Free-space fixture checks schedule/gate geometry, not contact feasibility.
        import math
        c=Controller(self.g,self.r);obj=[0.,-.15,1.03];eef=[.03,-.15,1.07];offset=[eef[j]-obj[j] for j in range(3)]
        completed=False
        for i in range(408):
            goal,grip,phase=c.target(i,obj,eef)
            eef=[eef[j]+max(-.015,min(.015,goal[j]-eef[j])) for j in range(3)]
            if grip>0:obj=[eef[j]-offset[j] for j in range(3)]
            if math.hypot(obj[0],obj[1])<.04 and abs(obj[2]-1)<.1 and math.dist(eef,obj)>.25:
                completed=True;break
        self.assertTrue(completed);self.assertEqual(c.release_index,192)

    def test_degenerate_geometry_rejected(self):
        with self.assertRaises(ValueError):geometry([0.,0.,1.], [0.,0.,1.], [0.,0.,-.05])
