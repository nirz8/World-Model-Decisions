import importlib.util
from pathlib import Path
import tempfile
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def module(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/'diagnostics/independent_cases_2026-11-11'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class IndependentAuditTests(unittest.TestCase):
    def test_source_array_decoder_preserves_both_float_formats(self):
        m=module('indep_audit','audit_export.py')
        with tempfile.TemporaryDirectory() as d:
            for dtype in (np.float64,np.float32):
                a=(np.arange(224,dtype=dtype).reshape(32,7)-111)/103
                p=Path(d)/'a.npz';np.savez_compressed(p,actions=a)
                self.assertEqual(m.actions(p),a.tolist())
    def test_bf16_rounding_and_proprio_inverse(self):
        m=module('indep_analysis','analyze.py')
        x=np.array([1.,-1.,.5,-.5,0.,.31415926,-.28348921,.18769231,-.22911372],np.float32)
        q=m.bf16(x);self.assertTrue(np.isfinite(q).all());np.testing.assert_array_equal(q[:5],x[:5])
        self.assertTrue(np.all((q.view(np.uint32)&0xffff)==0))
        from wmd.fixed_forecast import repeated_vector_mean
        np.testing.assert_array_equal(repeated_vector_mean(np.tile(q,1394)[:16*28*28].reshape(16,28,28)),q)
