"""CPU-only worker/auditor fixtures for both completion and600-action failure."""
import importlib.util,json,sys,tempfile,types,shutil
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.observation_bundle import write_bundle
from wmd.coffee_qualification import INSTRUCTION,native_predicate

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('old_fixture',ROOT/'diagnostics/grasp_completion_2026-11-12/check_worker_cpu.py')
worker=load('placement_release_worker',ROOT/'diagnostics/placement_release_2026-11-15/worker.py').worker
audit=load('placement_release_audit',ROOT/'diagnostics/placement_release_2026-11-15/audit.py')
class Fixture(old.FixtureSimulator):
    movable=False
    def __init__(self,task):
        super().__init__(task);e=self.env;e.sim.data.body_xpos=np.array([[0.,-.15,1.03]])
        e.sim.data.site_xpos=np.array([[.03,-.15,1.07],[0.,0.,1.]])
        e.sim.data.site_xmat=np.array([np.eye(3).ravel(),np.eye(3).ravel()])
        controller=types.SimpleNamespace(input_ref_frame='base',input_type='delta',_goal_update_mode='achieved',output_max=np.array([.05,.05,.05,.5,.5,.5]),origin_ori=np.eye(3))
        e.robots[0].part_controllers={'right':controller};e.objects={'obj':types.SimpleNamespace(bottom_offset=np.array([0.,0.,-.05]))}
        e._check_success=self.success
    def success(self):
        obj=self.env.sim.data.body_xpos[0];hand=self.env.sim.data.site_xpos[0]
        return native_predicate({'target_xy_distance':float(np.linalg.norm(obj[:2])), 'target_abs_z_distance':float(abs(obj[2]-1)), 'gripper_object_distance':float(np.linalg.norm(obj-hand))})
    def observe(self):
        o=old.observation(self.n);o['robot0_eef_pos']=self.env.sim.data.site_xpos[0].copy();return o
    def step(self,action):
        if self.n>=192 and self.movable:
            data=self.env.sim.data;data.site_xpos[0]+=np.asarray(action[:3])*.05
            if action[6]>0:data.body_xpos[0]=data.site_xpos[0]-[.03,0.,.04]
        result=super().step(action);result['success']=self.success();result['done']=self.success();return result

def main():
    saved=ROOT/'outputs/grasp_completion_2026-11-12/mirror/full-01/input';results=[]
    for movable in (False,True):
        Fixture.movable=movable
        with tempfile.TemporaryDirectory(prefix='wmd-placement-fixture-') as temp:
            root=Path(temp);base=root/'outputs/placement_release_2026-11-15';incoming=base/'input';incoming.mkdir(parents=True)
            out=root/'outputs/dgx_limits_2026-11-04/fixture';out.mkdir(parents=True)
            for name in ('prefixes','candidates'):shutil.copytree(saved/name,incoming/name)
            shutil.copytree(saved/'recorded/e218-body_target',incoming/'recorded/e218-body_target')
            cfg=old.read(ROOT/'configs/placement-release-2026-11-15.json');(incoming/'protocol.json').write_text(json.dumps(cfg));prefix=old.read(incoming/'prefixes/origin218.json')
            for n,name in ((0,prefix['initial_observation']),(96,prefix['decision_observation']),(192,'fixture192')):
                s=Fixture('CoffeeSetupMug');s.n=n;write_bundle(incoming/'observations'/name,s.observe(),INSTRUCTION,{})
            for name in ('initial','decision'):old.reference(incoming/'references/origin218'/name)
            old.reference(incoming/'endpoints/e218-body_target/state');(incoming/'endpoints/e218-body_target/endpoint.json').write_text('{"observation":"fixture192"}')
            ru=types.ModuleType('robocasa.utils');ru.object_utils=types.SimpleNamespace(check_obj_fixture_contact=lambda *args:False)
            with patch.dict(sys.modules,{'robocasa':types.ModuleType('robocasa'),'robocasa.utils':ru}),patch.object(worker,'RoboCasaSimulator',Fixture),patch.object(worker,'snapshot',old.snapshot),patch.object(worker,'INPUT',incoming),patch.object(worker,'OUT',out),patch.object(worker,'admit_start',old.admission):worker.run(218,'body_target',0)
            carry=incoming/'carry384/e218-body_target';carry.mkdir(parents=True)
            shutil.copytree(out/'states/384',carry/'state');shutil.copytree(out/'observations/384',carry/'observation')
            steps=[json.loads(x) for x in (out/'steps.jsonl').read_text().splitlines()]
            (carry/'prefix.json').write_text(json.dumps({'actual_actions':[x['actual_action'] for x in steps[:384]]}))
            ep=old.read(out/'episode.json');assert ep['completed'] and ep['success']==movable
            (base/'allocation.json').write_text('{"source_commit":"fixture"}')
            job=root/'outputs/jobs/fixture';job.mkdir(parents=True)
            (job/'job.json').write_text('{"timeout_seconds":240,"git_status":"","git_commit":"fixture"}');(job/'result.json').write_text('{"state":"succeeded"}')
            (out/'provenance.json').write_text('{"source_commit":"fixture","gpu_before":"FIXTURE, 0, 0"}')
            (root/'configs').mkdir();(root/'configs/dgx-exclusions.json').write_text('{"excluded_gpu_uuids":{}}')
            target=root/'diagnostics/targeted_grasp_2026-11-12';target.mkdir(parents=True);shutil.copyfile(ROOT/'diagnostics/targeted_grasp_2026-11-12/audit.py',target/'audit.py')
            with patch.object(audit,'admit_start',old.admission):checked=audit.audit_episode(root,base,'fixture',218,'body_target',0)
            results.append({'success':checked['success'],'commands_checked':checked['commands_checked'],'servo_commands_checked':checked['feedback_commands_recomputed']})
    print(json.dumps({'fixture_only':True,'physics_steps':0,'model_calls':0,'cases':results}))
if __name__=='__main__':main()
