import tempfile,unittest
from pathlib import Path
try:
 import numpy as np
except ImportError:np=None
from wmd.candidate_bundle import CAMERAS,write_candidate,read_candidate

@unittest.skipIf(np is None,'array worker dependency is intentionally absent from stdlib core')
class CandidateBundleTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.arrays={'actions':np.zeros((32,7),np.float32),**{c:np.zeros((224,224,3),np.uint8) for c in CAMERAS}}
 def test_pairing_and_corruption(self):
  p=self.root/'c';m=write_candidate(p,self.arrays,'a'*64,195,.2,{'scope':'fixture'})
  actual,loaded=read_candidate(p,'a'*64);self.assertEqual(m,loaded);np.testing.assert_array_equal(actual['actions'],self.arrays['actions'])
  with self.assertRaises(ValueError):read_candidate(p,'b'*64)
  with (p/'candidate.npz').open('ab') as f:f.write(b'corrupt')
  with self.assertRaises(ValueError):read_candidate(p,'a'*64)
 def test_reject_truncation_private_fields_and_nan(self):
  for changes in [{'actions':np.zeros((16,7))},{'success':np.array(True)},{'actions':np.full((32,7),np.nan)}]:
   with self.assertRaises(ValueError):write_candidate(self.root/'bad',{**self.arrays,**changes},'a'*64,195,.2,{})
