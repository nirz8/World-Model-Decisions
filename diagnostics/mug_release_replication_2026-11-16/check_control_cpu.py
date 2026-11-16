"""A stationary fake robot must fail motion qualification; no physics/GPU calls."""
import importlib.util,json,sys,tempfile,types
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
s=importlib.util.spec_from_file_location('control_fixture_base',ROOT/'diagnostics/grasp_completion_2026-11-12/check_worker_cpu.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
class Fixture(old.FixtureSimulator):
 def __init__(self,task):
  super().__init__(task);self.env.sim.data.site_xmat=np.array([np.eye(3).ravel(),np.eye(3).ravel()]);self.env.robots[0].part_controllers={'right':types.SimpleNamespace(origin_ori=np.eye(3))}
with tempfile.TemporaryDirectory(prefix='wmd-empty-control-fixture-') as temp,ExitStack() as stack:
 out=Path(temp);ref=ROOT/'outputs/mug_release_native_reach_2026-11-16/mirror/artifacts/mr04-e222-prefix';incoming=ROOT/'outputs/mug_release_replication_2026-11-16/input'
 for name,value in [('wmd.adapters.robocasa.RoboCasaSimulator',Fixture),('wmd.pilot_snapshot.snapshot',old.snapshot),('wmd.comparison.admit_start',lambda *a:{'development_admitted':True})]:stack.enter_context(patch(name,value))
 source=(ROOT/'diagnostics/mug_release_replication_2026-11-16/control_worker.py').read_text().replace("Path('/control-reference')",repr(ref)).replace("Path('/outputs')",repr(out)).replace("Path('/calibration')",repr(incoming))
 # repr(Path) names its concrete class; make that constructor explicit in fixture globals.
 exec(compile(source,'control_worker_fixture','exec'),{'PosixPath':Path})
 result=json.loads((out/'control-result.json').read_text());assert result['completed'] and not result['free_space_gate_pass'] and result['actions']==272 and len(result['checks'])==3
 print(json.dumps({'fixture_only':True,'physics_steps':0,'model_calls':0,'control_commands':272,'stationary_robot_correctly_fails_gate':True}))
