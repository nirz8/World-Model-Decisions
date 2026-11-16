import unittest
from wmd.release_tracking_reference import select
class TrackingReference(unittest.TestCase):
    def test_stalled_high_command_backs_off(self):
        r=select([[.2,0,0,0,0,0,1]]*16,[[0,0,0],[.0002,0,0],[.0001,0,0]])
        self.assertEqual(r['plan'],'lower15')
    def test_moving_hand_does_not_trigger_stall(self):
        r=select([[.2,0,0,0,0,0,1]]*16,[[0,0,0],[.003,0,0],[.006,0,0]])
        self.assertEqual(r['plan'],'inward30')
    def test_quiet_hold_is_not_push_stall(self):
        self.assertEqual(select([[.01,0,0,0,0,0,1]]*16,[[0,0,0]]*3)['plan'],'inward30')
    def test_no_future_extra_rows_accepted(self):
        with self.assertRaises(ValueError):select([[0]*7]*17,[[0,0,0]]*3)
