"""CPU file/worker integration fixture; no physics engine, GPU or model execution."""
import importlib.util,json,sys,tempfile,types,gzip,shutil
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.observation_bundle import write_bundle,KEYS,IMAGES
from wmd.candidate_bundle import write_candidate
from wmd.coffee_qualification import INSTRUCTION,validate_trace
from wmd.pilot_rules import without_images
from wmd.recovery_calibration import read_commands

def read(p):return json.loads(p.read_text())
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def observation(n):
    return {**{k:np.full((224,224,3),(n+10*i)%256,np.uint8) for i,k in enumerate(IMAGES)},
            'robot0_gripper_qpos':np.zeros(2),'robot0_eef_pos':np.array([0.,0.,1.]),'robot0_eef_quat':np.array([0.,0.,0.,1.])}

class FixtureSimulator:
    task='CoffeeSetupMug'
    def __init__(self,task):
        self.n=0;data=types.SimpleNamespace(body_xpos=np.array([[0.,0.,0.]]),body_xquat=np.array([[1.,0.,0.,0.]]),
            site_xpos=np.array([[0.,0.,1.],[1.,1.,0.]]),time=.5)
        self.env=types.SimpleNamespace(control_freq=20,action_dim=12,timestep=10,sim=types.SimpleNamespace(data=data,model=types.SimpleNamespace(site_name2id=lambda _:1)),
            get_ep_meta=lambda:{'lang':INSTRUCTION},obj_body_id={'obj':0},robots=[types.SimpleNamespace(eef_site_id={'right':0},gripper={'right':0})],
            coffee_machine=types.SimpleNamespace(naming_prefix=''),counter=0,objects={'obj':0},_check_success=lambda:False,_check_grasp=lambda *args:False)
    def reset(self,seed):return self.observe()
    def observe(self):return observation(self.n)
    def step(self,action):
        self.n+=1;self.env.timestep+=1;self.env.sim.data.time=.5+self.n/20
        return {'actual_action':list(map(float,action))+[0.,0.,0.,0.,-1.],'step':self.env.timestep,
                'sim_time':self.env.sim.data.time,'reward':0.,'done':False,'success':False}
    def close(self):pass

def snapshot(sim,dest):
    (dest/'initial-private-state.json').write_text('{}')
    (dest/'initial-physics.json').write_text('{}')
    return {'legal_hashes':{}}

def reference(dest):
    dest.mkdir(parents=True)
    with gzip.open(dest/'initial-private-state.json.gz','wt') as f:json.dump({},f)
    (dest/'initial-physics.json').write_text('{}')

def admission(*args):
    delta=args[-2];assert delta['max_abs']==0 and delta['changed_channels']==0 and delta['proprio_exact'] and delta['views_distinct']
    return {'development_admitted':True,'image_comparison':delta,'nonimage_private_exact':True,'physics_max_abs':0.,'strict_legal_equality':True}

def main():
    saved=ROOT/'outputs/targeted_grasp_2026-11-12/mirror';assert saved.is_dir()
    worker=load('completion_worker_fixture',ROOT/'diagnostics/grasp_completion_2026-11-12/worker.py')
    audit=load('completion_audit_fixture',ROOT/'diagnostics/grasp_completion_2026-11-12/audit.py')
    with tempfile.TemporaryDirectory(prefix='wmd-completion-fixture-') as temp:
        root=Path(temp);run=root/'outputs/grasp_completion_2026-11-12/full-01';incoming=run/'input';incoming.mkdir(parents=True)
        out=root/'outputs/dgx_limits_2026-11-04/fixture';out.mkdir(parents=True)
        shutil.copytree(saved/'input/prefixes',incoming/'prefixes');shutil.copytree(saved/'input/candidates',incoming/'candidates')
        folder=incoming/'recorded/e218-body_target';shutil.copytree(saved/'recorded/e218-body_target',folder)
        cfg=read(ROOT/'configs/grasp-completion-2026-11-12.json');(incoming/'protocol.json').write_text(json.dumps(cfg))
        prefix=read(incoming/'prefixes/origin218.json')
        for count,name in [(0,prefix['initial_observation']),(96,prefix['decision_observation']),(192,'fixture192')]:
            write_bundle(incoming/'observations'/name,observation(count),INSTRUCTION,{})
        for name in ('initial','decision'):reference(incoming/'references/origin218'/name)
        endpoint=incoming/'endpoints/e218-body_target';reference(endpoint/'state')
        (endpoint/'endpoint.json').write_text(json.dumps({'observation':'fixture192','reference_files':{n: {'sha256':sha256_file(endpoint/'state'/n)} for n in ('initial-private-state.json.gz','initial-physics.json')}}))
        for name in ('observations','candidates','replies'):(run/name).mkdir()
        calls=[]
        def command(path,timeout):
            index=int(path.stem)
            if index==27:return {'kind':'stop'}
            count=192+(index-1)*16;name=f'fixture-obs{count:04d}';m=read(run/'observations'/name/'manifest.json');candidate=f'fixture{index}'
            cm=write_candidate(run/'candidates'/candidate,{'actions':np.zeros((32,7)),**{k:np.zeros((224,224,3),np.uint8) for k in ('future_wrist_image','future_image','future_image2')}},m['digest'],195,.5,{'joint_denoising_steps':5})
            calls.append({'session':'fixture','candidate':candidate,'manifest':cm,'observation':name,'denoising_steps':5,'purpose':'continuation'})
            return {'kind':'step','candidate':candidate,'candidate_input_digest':m['digest'],'current_input_digest':m['digest'],'steps':min(16,600-count)}
        robot_utils=types.ModuleType('robocasa.utils');robot_utils.object_utils=types.SimpleNamespace(check_obj_fixture_contact=lambda *args:False)
        with patch.dict(sys.modules,{'robocasa':types.ModuleType('robocasa'),'robocasa.utils':robot_utils}),patch('wmd.adapters.robocasa.RoboCasaSimulator',FixtureSimulator),patch('wmd.pilot_snapshot.snapshot',snapshot),patch.object(worker,'ROOT',run),patch.object(worker,'INPUT',incoming),patch.object(worker,'OUT',out),patch.object(worker,'receive',command),patch.object(worker,'admit_start',admission):
            worker.simulator_worker(218,'fixture','body_target',195)
        ep=read(out/'episode.json');assert ep['completed'] and ep['success'] is False and ep['actions_executed']==600 and len(ep['chunks'])==26
        (run.parent/'allocation.json').write_text(json.dumps({'source_commit':'fixture'}))
        job=root/'outputs/jobs/fixture';job.mkdir(parents=True)
        (job/'job.json').write_text(json.dumps({'timeout_seconds':700,'git_status':'','git_commit':'fixture'}))
        (job/'result.json').write_text(json.dumps({'state':'succeeded'}))
        (out/'provenance.json').write_text(json.dumps({'source_commit':'fixture','gpu_before':'FIXTURE, 0, 0'}))
        (root/'configs').mkdir();(root/'configs/dgx-exclusions.json').write_text('{"excluded_gpu_uuids":{}}')
        with patch.object(audit,'admit_start',admission):checked=audit.audit_episode(root,run,'fixture',218,'body_target',195,calls)
        assert checked['commands_checked']==600 and checked['model_queries']==26 and len(checked['admissions'])==3
        print(json.dumps({'fixture_only':True,'physics_steps':0,'model_calls':0,'trace_commands_validated':600,'continuation_receipts':26,'state_image_admissions':3,'short_final_remainder':ep['chunks'][-1]['steps_executed']}))
if __name__=='__main__':main()
