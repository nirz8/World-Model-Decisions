"""CPU-only free-space worker/auditor fixture; no physics engine or model."""
import importlib.util,json,sys,tempfile,types,gzip
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_qualification import INSTRUCTION,native_predicate
from wmd.observation_bundle import write_bundle,IMAGES
from wmd.candidate_bundle import write_candidate,CAMERAS
from wmd.release_comparison import desired_actions,tail_actions,write_actions

def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=load('old_fixture',ROOT/'diagnostics/grasp_completion_2026-11-12/check_worker_cpu.py')
worker=load('rc_worker_fixture',ROOT/'diagnostics/release_comparison_2026-11-15/sim_worker.py');audit=load('rc_audit_fixture',ROOT/'diagnostics/release_comparison_2026-11-15/audit.py')
class Fixture(old.FixtureSimulator):
    def __init__(self,task):
        super().__init__(task);e=self.env;e.sim.data.body_xpos=np.array([[0.,0.,1.05]]);e.sim.data.site_xpos=np.array([[.03,0.,1.09],[0.,0.,1.]])
        e.sim.data.site_xmat=np.array([np.eye(3).ravel(),np.eye(3).ravel()]);self.gripper=types.SimpleNamespace(current_action=np.array([-1.,1.]));e.robots[0].gripper={'right':self.gripper}
        e.robots[0].part_controllers={'right':types.SimpleNamespace(input_ref_frame='base',input_type='delta',_goal_update_mode='achieved',output_max=np.array([.05,.05,.05,.5,.5,.5]))};e._check_success=self.success
    def success(self):
        d=self.env.sim.data;obj,hand,target=d.body_xpos[0],d.site_xpos[0],d.site_xpos[1]
        return native_predicate({'target_xy_distance':float(np.linalg.norm(obj[:2]-target[:2])),'target_abs_z_distance':float(abs(obj[2]-target[2])),'gripper_object_distance':float(np.linalg.norm(obj-hand))})
    def observe(self):
        obs=old.observation(self.n);obs['robot0_eef_pos']=self.env.sim.data.site_xpos[0].copy();x=.022+.018*self.gripper.current_action[0];obs['robot0_gripper_qpos']=np.array([x,-x]);return obs
    def step(self,action):
        self.gripper.current_action=np.clip(self.gripper.current_action+np.array([-1.,1.])*.2*np.sign(action[6]),-1,1)
        if self.n>=384:
            d=self.env.sim.data;d.site_xpos[0]+=np.asarray(action[:3])*.05
            if self.gripper.current_action[0]<0:d.body_xpos[0]=d.site_xpos[0]-[.03,0.,.04]
        r=super().step(action);r.update(success=self.success(),done=self.success());return r

def main():
    results=[]
    with tempfile.TemporaryDirectory(prefix='wmd-rc-fixture-') as temp:
        root=Path(temp);base=root/'outputs/release_comparison_2026-11-15';incoming=base/'input';folder=incoming/'cases/e218-body_target';folder.mkdir(parents=True);plans=base/'plans';plans.mkdir()
        cfg=old.read(ROOT/'configs/release-comparison-2026-11-15.json');(incoming/'protocol.json').write_text(json.dumps(cfg));prefix=[[0.]*6+[1.] for _ in range(384)];tail=tail_actions([0.,-1.,0.],np.eye(3).tolist());write_actions(folder/'prefix.npz',prefix);write_actions(folder/'tail.npz',tail)
        manifests={}
        for n in (0,96,192,384):
            f=Fixture('CoffeeSetupMug');f.n=n;ref=folder/'references'/str(n);old.reference(ref/'state');manifests[n]=write_bundle(ref/'observation',f.observe(),INSTRUCTION,{})
        m={'source_actual_actions':[a+[0.,0.,0.,0.,-1.] for a in prefix],'prefix_sha256':sha256_file(folder/'prefix.npz'),'tail_sha256':sha256_file(folder/'tail.npz'),'controller_frame':np.eye(3).tolist(),'outward':[0.,-1.,0.],'decision_input_digest':manifests[384]['digest']};(folder/'manifest.json').write_text(json.dumps(m))
        for plan in ('open','hold'):write_candidate(plans/('e218-body_target-'+plan),{'actions':np.array(desired_actions(plan)),**{k:np.zeros((224,224,3),np.uint8) for k in CAMERAS}},manifests[384]['digest'],195,.5,{})
        (base/'allocation.json').write_text('{"source_commit":"fixture"}');(root/'configs').mkdir();(root/'configs/dgx-exclusions.json').write_text('{"excluded_gpu_uuids":{}}')
        for plan,repeat in (('open',0),('hold',0),('open',1)):
            job=f'rc01-e218-body_target-{plan}-r{repeat}';out=root/'outputs/dgx_limits_2026-11-04'/job;out.mkdir(parents=True)
            ru=types.ModuleType('robocasa.utils');ru.object_utils=types.SimpleNamespace(check_obj_fixture_contact=lambda *args:False)
            with patch.dict(sys.modules,{'robocasa':types.ModuleType('robocasa'),'robocasa.utils':ru}),patch.object(worker,'RoboCasaSimulator',Fixture),patch.object(worker,'snapshot',old.snapshot),patch.object(worker,'INPUT',incoming),patch.object(worker,'OUT',out),patch.object(worker,'PLANDIR',plans),patch.object(worker,'admit_start',old.admission):worker.run(218,'body_target',plan,repeat)
            jd=root/'outputs/jobs'/job;jd.mkdir(parents=True);(jd/'result.json').write_text('{"state":"succeeded"}');(jd/'job.json').write_text('{"git_commit":"fixture","git_status":"","timeout_seconds":240}');(out/'provenance.json').write_text('{"source_commit":"fixture","gpu_before":"FIXTURE,0,0"}')
            with patch.object(audit,'admit_start',old.admission):r=audit.audit_episode(root,base,job,{'origin':218,'grasp':'body_target','plan':plan,'repeat':repeat})
            assert r['success']==(plan=='open') and r['nominal416_available'];results.append({'plan':plan,'repeat':repeat,'success':r['success'],'commands':r['commands_checked'],'replay_endpoint_checks':len(r['replay_admissions'])})
    print(json.dumps({'fixture_only':True,'physics_steps':0,'model_calls':0,'cases':results}))
if __name__=='__main__':main()
