import unittest
from wmd.gpu_guard import foreign_compute_pids
class GpuGuard(unittest.TestCase):
 def test_keeps_other_user_process_outside_owned_ids(self):
  self.assertEqual(foreign_compute_pids('GPU-a, 12\nGPU-a, 34\nGPU-b, 56\n','GPU-a',{12}),{34})
  self.assertEqual(foreign_compute_pids('','GPU-a',{12}),set())
 def test_unknown_inventory_cannot_be_assumed_idle(self):
  for text in ['GPU-a, N/A','GPU-a, 12, extra']:
   with self.assertRaises(ValueError):foreign_compute_pids(text,'GPU-a',set())
