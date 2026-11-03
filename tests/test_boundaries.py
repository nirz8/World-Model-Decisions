import copy
import tempfile
import unittest
from pathlib import Path
from wmd.core import ArgmaxSelector, validate_plan, require_collection_ready, write_manifest, load_plugin
from wmd.ports import COSMOS_ROBOCASA_V1, Interface, require_compatible
from wmd.adapters.robocasa import environment_action


class Boundaries(unittest.TestCase):
    def plan(self):
        import json
        return json.loads((Path(__file__).parents[1]/"configs/qualification.json").read_text())

    def test_incompatible_semantics_even_when_dimensions_match(self):
        with self.assertRaises(ValueError):
            require_compatible(COSMOS_ROBOCASA_V1, Interface(COSMOS_ROBOCASA_V1.observation, "world_frame", 32))

    def test_prefix_is_not_original_forecast(self):
        plan=self.plan(); validate_plan(plan)
        plan["execution"]["steps"]=16
        with self.assertRaises(ValueError): validate_plan(plan)
        plan["purpose"]="prefix_utility"; validate_plan(plan)

    def test_collection_fails_closed(self):
        with self.assertRaises(ValueError): require_collection_ready(self.plan())

    def test_no_destructive_artifact_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"run.json"; write_manifest(p,"probe",{"ok":True},{})
            with self.assertRaises(FileExistsError): write_manifest(p,"probe",{"ok":False},{})

    def test_selector_stable_ties_and_invalid_scores(self):
        s=load_plugin("wmd.core:ArgmaxSelector")
        self.assertEqual(s.select(["a","b"],[1,1]),"a")
        for scores in [[float("nan"),1],[float("inf"),1],[True,1]]:
            with self.assertRaises(ValueError): s.select(["a","b"],scores)

    def test_action_mapping_keeps_arm_mode(self):
        a=[.1]*6+[-1.]
        self.assertEqual(environment_action(a,12),a+[0.,0.,0.,0.,-1.])
        self.assertEqual(environment_action(a,7),a)
        for action,dim in [([0]*6,12),([float("nan")]*7,12),(a,8)]:
            with self.assertRaises(ValueError): environment_action(action,dim)

    def test_core_has_no_robotics_import_side_effect(self):
        import subprocess,sys
        subprocess.run([sys.executable,"-c", "import wmd.core, sys; assert not any(m in sys.modules for m in ['torch','mujoco','robosuite','cosmos_policy'])"],check=True)

    def test_asset_integrity_fails_closed(self):
        import hashlib
        from wmd.assets import verify_asset
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"asset"; p.write_bytes(b"expected")
            verify_asset(p,hashlib.sha256(b"expected").hexdigest())
            for h in [None,"*"*64,hashlib.sha256(b"other").hexdigest()]:
                with self.assertRaises(ValueError): verify_asset(p,h)


if __name__ == "__main__": unittest.main()
