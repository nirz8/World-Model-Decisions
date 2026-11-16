"""File/command path checks on fake physics; no GPU, model or real simulation."""
import importlib.util,json,sys,tempfile,types
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=load('varied_fixture_base',ROOT/'diagnostics/grasp_completion_2026-11-12/check_worker_cpu.py')
w=load('varied_worker_fixture',ROOT/'diagnostics/mug_release_native_reach_2026-11-16/worker.py')
class Fixture(old.FixtureSimulator):
    def __init__(self,task):
        super().__init__(task);e=self.env
        e.sim.data.site_xmat=np.array([np.eye(3).ravel(),np.eye(3).ravel()]);e.sim.data.body_xmat=np.array([np.eye(3).ravel()]);e.sim.model.geom_name2id=lambda _:0
        e.objects['obj']=types.SimpleNamespace(contact_geoms=['mug'],bottom_offset=np.array([0.,0.,-.05]))
        e.robots[0].gripper['right']=types.SimpleNamespace(current_action=np.array([1.,-1.]))
        e.robots[0].part_controllers={'right':types.SimpleNamespace(input_ref_frame='base',input_type='delta',_goal_update_mode='achieved',output_max=np.array([.05,.05,.05,.5,.5,.5]),origin_ori=np.eye(3))}
ru=types.ModuleType('robocasa.utils');ru.object_utils=types.SimpleNamespace(check_obj_fixture_contact=lambda *a:False)
incoming=ROOT/'outputs/mug_release_native_reach_2026-11-16/input';pad=json.loads((incoming/'geometry.json').read_text())['pad'];realsha=w.sha256_file
from wmd.candidate_bundle import write_candidate
with tempfile.TemporaryDirectory(prefix='wmd-native-reach-fixture-') as temp,ExitStack() as stack:
    top=Path(temp);prefix=top/'prefix';branch=top/'branch';repeat=top/'repeat'
    for x in (prefix,branch,repeat):x.mkdir()
    exchange=top/'exchange'
    for n in ('control','replies','observations','candidates'):(exchange/n).mkdir(parents=True)
    def fake_receive(path,timeout):
        if path.name=='ready.json':return {'status':'ready'}
        command=json.loads((exchange/'control'/path.name).read_text())
        if command['kind']=='stop':return {'status':'stopped'}
        if command['kind']=='skip':return {'status':'skipped'}
        m=json.loads((exchange/'observations'/command['observation']/'manifest.json').read_text())
        arrays={'actions':np.zeros((32,7)),**{k:np.zeros((224,224,3),np.uint8) for k in ('future_wrist_image','future_image','future_image2')}}
        cm=write_candidate(exchange/'candidates'/command['candidate'],arrays,m['digest'],195,.5,{'fixture':True})
        return {'status':'generated','manifest':cm}
    stack.enter_context(patch.object(w,'EXCHANGE',exchange));stack.enter_context(patch.object(w,'receive',fake_receive))
    for obj,name,value in [(w,'RoboCasaSimulator',Fixture),(w,'snapshot',old.snapshot),(w,'private',lambda p:({},{})),(w,'read_bundle',lambda p:(old.observation(int(p.name)),{})),(w,'admit_start',old.admission),(w,'INPUT',incoming),
      (w,'compiled_vertices',lambda *a:np.zeros((30,3))),(w,'geometry_targets',lambda *a:{}),(w,'world_grasp',lambda *a:(np.array([0.,0.,1.]),np.eye(3),np.zeros(3))),
      (w,'geometry',lambda *a:{'outward':[1.,0.,0.],'desired_object_position':[0.,0.,0.],'initial_object_position':[0.,0.,0.]}),
      (w,'sha256_file',lambda p:pad['xml_sha256'] if str(p).startswith('/opt/robosuite/') else realsha(p))]:stack.enter_context(patch.object(obj,name,value))
    stack.enter_context(patch.dict(sys.modules,{'robocasa':types.ModuleType('robocasa'),'robocasa.utils':ru}))
    with patch.object(w,'OUT',prefix):w.run(222,'prefix','here',0)
    ep=json.loads((prefix/'episode.json').read_text());assert ep['model_calls']==6 and len(ep['prefix_queries'])==6
    assert ep['prefix_available'] and ep['actions_executed']==384 and not ep['held_precondition']['pass']
    with patch.object(w,'PREFIX',prefix),patch.object(w,'OUT',branch):w.run(222,'branch','inward30',0)
    with patch.object(w,'PREFIX',prefix),patch.object(w,'OUT',repeat),patch.object(w,'RECORDED',branch):w.run(222,'branch','inward30',1)
    with np.load(branch/'commands.npz') as a,np.load(repeat/'commands.npz') as b:np.testing.assert_array_equal(a['actions'],b['actions'])
    e=json.loads((branch/'episode.json').read_text());assert e['completed'] and e['actions_executed']==600 and len(e['admissions'])==4
    rows=[json.loads(s) for s in (branch/'steps.jsonl').read_text().splitlines()]
    assert [r['actual_action'][6] for r in rows[384:416]]==[1.]*16+[-1.]*16
    assert all(r['actual_action'][6]==0 for r in rows[416:])
    assert set(map(int,e['references']))=={0,96,192,384,400,416,448,600}
    print(json.dumps({'fixture_only':True,'physics_steps':0,'model_calls':0,'prefix_commands':384,'branch_commands':600,'exact_replay_commands':600,'admissions':4,'private_boundaries':8,'mock_native_requests':6}))
