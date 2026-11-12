import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from wmd.targeted_grasp import geometry_targets,world_grasp,pose_command,phase


class TargetedGraspTests(unittest.TestCase):
    def mesh(self):
        a=np.arange(64)*2*np.pi/64
        body=np.array([[.035*np.cos(t),.035*np.sin(t),z] for z in (-.05,-.04,0,.04,.05) for t in a])
        handle=np.array([[x,y,z] for x in (.055,.065) for y in (-.004,.004) for z in (-.025,0,.025)])
        return np.r_[body,handle]

    def test_targets_and_rigid_transform(self):
        g=geometry_targets(self.mesh());self.assertGreater(g['handle_point'][0],.05)
        self.assertLess(g['body_point'][0],-.03)
        self.assertAlmostEqual(g['body_point'][2],.038,places=6)
        r=Rotation.from_euler('z',.7).as_matrix();p=np.array([1.,2.,3.]);pad=[0,0,-.0036]
        eef,ori,grasp=world_grasp(g,'handle_target',p,r,np.eye(3),pad)
        np.testing.assert_allclose(grasp,p+r@np.asarray(g['handle_point']))
        np.testing.assert_allclose(eef+ori@pad,grasp)
        np.testing.assert_allclose(ori.T@ori,np.eye(3),atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(ori),1.)
        self.assertAlmostEqual(abs(ori[:,0]@(r@np.asarray(g['handle_jaw_axis_local']))),1.)

    def test_pose_conversion_in_moving_frame(self):
        frame=Rotation.from_euler('z',np.pi/2).as_matrix();desired=Rotation.from_euler('z',.1).as_matrix()
        a=pose_command([0,.01,0],desired,[0,0,0],np.eye(3),frame,-1)
        np.testing.assert_allclose(a,[.2,0,0,0,0,.2,-1],atol=1e-12)
        pi=pose_command([10,0,0],Rotation.from_euler('x',np.pi).as_matrix(),[0,0,0],np.eye(3),np.eye(3),1)
        self.assertTrue(np.isfinite(pi).all());self.assertTrue((abs(pi[:6])<=.8).all())

    def test_fixed_phases(self):
        self.assertEqual([phase(i) for i in (0,12,32,52,68,88)],['open_retreat','align','descend','close','lift','hold'])

    def test_sparse_rim_layers_and_low_handle_do_not_bias_body_center(self):
        points=self.mesh();points=points[(abs(points[:,2])==.05)|(points[:,0]>.05)]
        points=np.r_[points,[[.065,-.004,-.05],[.065,.004,-.05]]]
        g=geometry_targets(points)
        self.assertLess(g['body_point'][0],-.03)
        self.assertGreater(g['handle_point'][0],.05)
