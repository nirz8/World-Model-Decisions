"""Check the recording path on a fake simulator, without physics/model execution."""
import importlib.util,json,sys,tempfile,types
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('old_fixture',ROOT/'diagnostics/grasp_completion_2026-11-12/check_worker_cpu.py')
w=load('mug_worker',ROOT/'diagnostics/mug_release_servo_2026-11-16/worker.py')
class Fixture(old.FixtureSimulator):
    def __init__(self,task):
        super().__init__(task)
        self.env.sim.data.site_xmat=np.array([np.eye(3).ravel(),np.eye(3).ravel()])
        self.env.robots[0].gripper['right']=types.SimpleNamespace(current_action=np.array([1.,-1.]))
        self.env.robots[0].part_controllers={'right':types.SimpleNamespace(input_ref_frame='base',input_type='delta',_goal_update_mode='achieved',output_max=np.array([.05,.05,.05,.5,.5,.5]),origin_ori=np.eye(3))}
ru=types.ModuleType('robocasa.utils');ru.object_utils=types.SimpleNamespace(check_obj_fixture_contact=lambda *a:False)
with tempfile.TemporaryDirectory(prefix='wmd-mug-fixture-') as tmp:
    incoming=ROOT/'outputs/mug_release_servo_2026-11-16/input';out=Path(tmp)
    def read_bundle(p):return old.observation(int(p.parent.name)),{}
    with patch.dict(sys.modules,{'robocasa':types.ModuleType('robocasa'),'robocasa.utils':ru}),patch.object(w,'RoboCasaSimulator',Fixture),patch.object(w,'snapshot',old.snapshot),patch.object(w,'state',lambda p:({},{})),patch.object(w,'read_bundle',read_bundle),patch.object(w,'admit_start',old.admission),patch.object(w,'INPUT',incoming),patch.object(w,'OUT',out):
        w.run(218,'body_target','lower15',0)
    ep=json.loads((out/'episode.json').read_text());assert ep['completed'] and ep['success'] is False and ep['actions_executed']==600
    steps=[json.loads(x) for x in (out/'steps.jsonl').read_text().splitlines()]
    case=incoming/'cases/e218-body_target';arrays=[]
    for n in ('prefix.npz','decision-lower15.npz'):
        with np.load(case/n) as z:arrays.append(z['actions'])
    np.testing.assert_array_equal(np.array([x['actual_action'][:7] for x in steps[:416]]),np.concatenate(arrays))
    assert all(x['actual_action'][6]==0. and max(abs(v) for v in x['actual_action'][:6])<=.3 and x['target_world'] is not None for x in steps[416:])
    assert {0,96,192,384,400,416,600}=={int(n) for n in ep['references']}
    assert all(str(n) in ep['observations'] for n in range(388,449,4))
    print(json.dumps({'fixture_only':True,'physics_steps':0,'model_calls':0,'exact_command_rows':len(steps),'observation_boundaries':len(ep['observations']),'private_snapshots':len(ep['references'])}))
