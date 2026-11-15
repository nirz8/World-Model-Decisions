"""Independent CPU reconstruction of utility, actions, admission and repeat checks."""
import argparse,gzip,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_qualification import validate_trace,native_predicate
from wmd.comparison import admit_start
from wmd.mug_release_opportunity import ORIGINS,GRASPS,PLANS,case_id,slots
from wmd.mug_release_servo import withdraw_goal,calibration_gate
from wmd.targeted_grasp import pose_command
from wmd.observation_bundle import IMAGES,KEYS,read_bundle

def read(p):return json.loads(p.read_text())
def jsonl(p):return [json.loads(x) for x in p.read_text().splitlines()]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def audit(cohort):
    servo=cohort=='servo';name='mug_release_'+('servo' if servo else 'opportunity')+'_2026-11-16'
    base=ROOT/'outputs'/name;mirror=base/'mirror';cfg=read(base/'input/protocol.json');freeze=read(base/'freeze.json');closing=read(mirror/'closing.json')
    assert closing['coordinator']['status']=='completed' and len(closing['jobs'])==(28 if servo else 27)
    assert all(x['state']=='succeeded' and x['exit_code']==0 for n,x in closing['jobs'].items() if not (servo and n=='mr02-coordinator'))
    if servo:assert closing['jobs']['mr02-coordinator']['state']=='failed' and closing['initial_coordinator']['status']=='calibration_stopped'
    assert closing['source_hashes_pass'] and closing['input_hashes_pass']
    assert all(sha256_file(ROOT/n)==h for n,h in freeze['prior_evidence_sha256'].items())
    if servo:
        amendment=read(base/'amendment.json');assert amendment==read(mirror/'amendment.json')
        assert sha256_file(base/'complete_mug_release_servo_dgx.py')==amendment['coordinator_sha256']
        assert sha256_file(base/'initial-calibration-closing.json')==amendment['initial_closing_sha256']
        assert sha256_file(base/'freeze.json')==amendment['initial_freeze_sha256']
    source=(base/'source') if (base/'source').exists() else ROOT
    assert all(sha256_file(source/n)==h for n,h in freeze['source_sha256'].items())
    assert all(sha256_file(base/'input'/n)==h for n,h in freeze['input_sha256'].items())
    results=[];paths={};admissions=commands=gripchecks=obschecks=0;controller_difference=0.
    for o in ORIGINS:
        for slot in slots(o):
            cid=case_id(o,slot['grasp']);job=f'mr0{2 if servo else 1}-{cid}-{slot["plan"]}-r{slot["repeat"]}'
            folder=mirror/'artifacts'/job;ep=read(folder/'episode.json');steps=jsonl(folder/'steps.jsonl');task=jsonl(folder/'task-trace.jsonl');paths[job]=(steps,task)
            assert ep['status']=='completed' and ep['completed'] and ep['model_calls']==0
            validate_trace(steps,task,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step']);commands+=len(steps)
            case=base/'input/cases'/cid;m=read(case/'manifest.json')
            with np.load(case/'prefix.npz',allow_pickle=False) as z:prefix=z['actions']
            with np.load(case/('decision-'+slot['plan']+'.npz'),allow_pickle=False) as z:decision=z['actions']
            executed=np.array([x['actual_action'][:7] for x in steps]);fixed=np.concatenate([prefix,decision])
            np.testing.assert_array_equal(executed[:min(416,len(steps))],fixed[:len(steps)])
            if servo:
                anchor=task[416];orientation=anchor['eef_site_rotation']
                for i in range(416,len(steps)):
                    goal=withdraw_goal(anchor['gripper_site_position'],m['outward'],i-416)
                    np.testing.assert_array_equal(steps[i]['target_world'],goal)
                    t=task[i];action=pose_command(goal,orientation,t['gripper_site_position'],t['eef_site_rotation'],t['controller_origin_rotation'],0.)
                    action[:6]=np.clip(action[:6],-.3,.3)
                    controller_difference=max(controller_difference,float(np.max(np.abs(executed[i]-action))))
                    np.testing.assert_allclose(executed[i],action,rtol=0,atol=1e-12)
            else:
                with np.load(case/'tail.npz',allow_pickle=False) as z:tail=z['actions']
                np.testing.assert_array_equal(executed[416:],tail[:len(steps)-416])
            for count in (0,96,192,384):
                old,_=read_bundle(case/'references'/str(count)/'observation');new,_=read_bundle(folder/'observations'/str(count))
                d={k:np.abs(new[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
                delta={'max_abs':max(int(v.max()) for v in d.values()),'changed_channels':sum(int(np.count_nonzero(v)) for v in d.values()),
                    'proprio_exact':all(np.array_equal(new[k],old[k]) for k in KEYS if k not in IMAGES),
                    'views_distinct':all(not np.array_equal(new[a],new[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}
                a=admit_start(*state(case/'references'/str(count)/'state'),*state(folder/'states'/str(count)),delta,cfg)
                assert a==ep['admissions'][str(count)] and a['development_admitted'];admissions+=1
            for boundary,r in ep['observations'].items():
                obs,manifest=read_bundle(folder/r['folder']);assert manifest==r['manifest'];assert manifest['provenance']['boundary']==('initial' if boundary=='0' else 'after'+boundary);obschecks+=1
            for i,t in enumerate(task):
                obj=np.array(t['object_position']);hand=np.array(t['gripper_site_position']);target=np.array(t['target_site_position'])
                np.testing.assert_allclose([np.linalg.norm(obj[:2]-target[:2]),abs(obj[2]-target[2]),np.linalg.norm(obj-hand)],
                    [t['target_xy_distance'],t['target_abs_z_distance'],t['gripper_object_distance']],rtol=0,atol=1e-14)
                assert native_predicate(t)==t['native_success']
                if i>384:
                    g=np.clip(np.array(task[i-1]['gripper_current_action'])+np.array([-1.,1.])*.2*np.sign(executed[i-1,6]),-1.,1.)
                    np.testing.assert_allclose(g,t['gripper_current_action'],rtol=0,atol=1e-15);gripchecks+=1
            final=task[-1];q=final['object_quaternion_wxyz'];tilt=math.degrees(math.acos(max(-1.,min(1.,1-2*(q[1]**2+q[2]**2)))))
            positions=np.array([t['object_position'] for t in task[-8:]])
            span=float(np.linalg.norm(positions[:,None,:]-positions[None,:,:],axis=2).max())
            usable=ep['success'] and tilt<=10 and final['coffee_machine_contact'] and not final['counter_contact'] and span<=.002
            start=task[416]['gripper_site_position'];end=final['gripper_site_position'];movement=[end[i]-start[i] for i in range(3)]
            results.append({**slot,'job':job,'success':ep['success'],'usable':bool(usable),'commands':len(steps),'seconds':ep['seconds'],
                'xy_mm':1000*final['target_xy_distance'],'z_mm':1000*final['target_abs_z_distance'],'hand_mm':1000*final['gripper_object_distance'],
                'tilt_deg':tilt,'machine_contact':final['coffee_machine_contact'],'counter_contact':final['counter_contact'],'last8_span_mm':1000*span,
                'withdraw_outward_mm':1000*sum(movement[i]*m['outward'][i] for i in range(3)),'withdraw_rise_mm':1000*movement[2],
                'adjust_hand_distance_mm':1000*math.dist(task[384]['gripper_site_position'],task[400]['gripper_site_position']),
                'actual_future_geometry_scores':{str(h):-(task[h]['target_xy_distance']/.04+task[h]['target_abs_z_distance']/.10) for h in (416,448) if h<len(task)},
                'episode_sha256':sha256_file(folder/'episode.json'),'steps_sha256':sha256_file(folder/'steps.jsonl'),'task_sha256':sha256_file(folder/'task-trace.jsonl')})
    repeats=[]
    for r in results:
        if r['repeat']:
            original=r['job'].rsplit('-r',1)[0]+'-r0';assert paths[original]==paths[r['job']]
            repeats.append({'job':r['job'],'original':original,'all_commands_and_task_rows_exact':True})
    primary=[r for r in results if r['repeat']==0];lookup={(r['origin'],r['grasp'],r['plan']):r for r in primary}
    fixed={p:sum(r['success'] for r in primary if r['plan']==p) for p in PLANS};best=max(PLANS,key=fixed.__getitem__)
    cases=[]
    for o in ORIGINS:
        for grasp in GRASPS:
            outcomes={p:lookup[o,grasp,p]['success'] for p in PLANS};ceiling=any(outcomes.values())
            cases.append({'origin':o,'grasp':grasp,'outcomes':outcomes,'ceiling':ceiling,'gain_over_best_fixed':int(ceiling)-int(outcomes[best]),
                          'usable':{p:lookup[o,grasp,p]['usable'] for p in PLANS}})
    gain=[c for c in cases if c['gain_over_best_fixed']];headroom=len(gain)>=cfg['minimum_native_headroom_cases'] and len({x['origin'] for x in gain})>=cfg['minimum_headroom_origins']
    loo=[]
    for held in ORIGINS:
        scores={p:sum(r['success'] for r in primary if r['origin']!=held and r['plan']==p) for p in PLANS};winner=max(PLANS,key=scores.__getitem__)
        loo.append({'held_origin':held,'plan':winner,'successes':sum(r['success'] for r in primary if r['origin']==held and r['plan']==winner)})
    future_oracles=[]
    for h in ('416','448'):
        choices=[]
        for c in cases:
            group={p:lookup[c['origin'],c['grasp'],p] for p in PLANS}
            if all(h in r['actual_future_geometry_scores'] for r in group.values()):
                choice=max(PLANS,key=lambda p:group[p]['actual_future_geometry_scores'][h])
                choices.append({'origin':c['origin'],'grasp':c['grasp'],'plan':choice,'success':group[choice]['success']})
        future_oracles.append({'action_index':int(h),'eligible_states':len(choices),'successes':sum(x['success'] for x in choices),'choices':choices,'privileged_analyst_only':True})
    report={'schema':'wmd.mug-release-audit.v1','cohort':cohort,'primary_branches':24,'technical_repeats':2,'origin_clusters':4,'states':8,
        'native_successes':sum(r['success'] for r in primary),'native_failures':sum(not r['success'] for r in primary),'unknown':0,'invalid':0,
        'fixed_plan_successes_out_of8':fixed,'best_fixed_plan':best,'best_fixed_successes':fixed[best],'uniform_success_rate':sum(fixed.values())/24,
        'actual_branch_ceiling_successes':sum(c['ceiling'] for c in cases),'native_ceiling_gain_above_best_fixed':sum(c['gain_over_best_fixed'] for c in cases),
        'headroom_origin_count':len({x['origin'] for x in gain}),'prospective_headroom_screen_pass':headroom,'leave_one_origin_out_best_fixed':loo,
        'actual_future_geometry_oracles':future_oracles,'cases':cases,'rows':results,'repeat_checks':repeats,'audited_commands':commands,'independent_admissions':admissions,
        'controller_recomputation_max_abs':controller_difference,'gripper_transition_checks':gripchecks,'legal_observation_checks':obschecks,'terminal_jobs':len(closing['jobs']),
        'simulation_job_seconds':sum(r['seconds'] for r in results),'prior_evidence_hashes_unchanged':len(freeze['prior_evidence_sha256']),
        'source_files_locked':len(freeze['source_sha256']),'input_files_locked':len(freeze['input_sha256']),'closing_gpus':closing['gpus'],
        'closing_compute_apps':closing['compute_apps'],'freeze_sha256':sha256_file(base/'freeze.json'),'closing_sha256':sha256_file(mirror/'closing.json'),
        'model_calls':0,'new_origins':0,'training':False,'new_weights':0}
    if servo:
        report['calibration_checks']=read(mirror/'calibration-result.json');report['amendment']=read(mirror/'amendment.json')
        report['initial_coordinator_failure_preserved']=True
    dest=ROOT/'diagnostics'/name/'evidence';dest.mkdir(exist_ok=True);(dest/'final-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','cases','repeat_checks','calibration_checks','actual_future_geometry_oracles')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cohort',choices=('opportunity','servo'),required=True);audit(p.parse_args().cohort)
