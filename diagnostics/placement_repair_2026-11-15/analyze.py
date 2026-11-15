"""Local independent replay audit, quality diagnostics and saved-view review."""
import hashlib,importlib.util,json,math,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out=ROOT/'outputs/placement_repair_2026-11-15';review=out/'review';review.mkdir(exist_ok=True)
    mirrors={stage:ROOT/f'outputs/placement_{stage}_2026-11-15/mirror' for stage in ('repair','release')}
    vroot=out/'local-verification';vroot.mkdir(exist_ok=True);(vroot/'outputs/dgx_limits_2026-11-04').mkdir(parents=True,exist_ok=True);(vroot/'outputs/jobs').mkdir(exist_ok=True)
    def link(path,target):
        if path.is_symlink():assert path.resolve()==target.resolve()
        else:path.symlink_to(target,target_is_directory=True)
    link(vroot/'configs',ROOT/'configs');link(vroot/'diagnostics',ROOT/'diagnostics')
    for stage,mirror in mirrors.items():
        link(vroot/f'outputs/placement_{stage}_2026-11-15',mirror/'run')
        for name,target in [('artifacts','dgx_limits_2026-11-04'),('jobs','jobs')]:
            for folder in (mirror/name).iterdir():link(vroot/'outputs'/target/folder.name,folder)
    rows=[];sources={};commands=frames=feedback=admissions=0;maximum_geometry_error=0.;roundoff=[]
    for stage,mirror in mirrors.items():
        base=mirror/'run';a=read(base/'allocation.json');r=read(base/'result.json');assert r['status']=='completed'
        for name,h in a['source_sha256'].items():assert hashlib.sha256(subprocess.check_output(['git','show',a['source_commit']+':'+name],cwd=ROOT)).hexdigest()==h
        assert all(sha256_file(base/'input'/n)==h for n,h in a['input_sha256'].items())
        sources[stage]={'source_commit':a['source_commit'],'source_hashes':len(a['source_sha256']),'input_hashes':len(a['input_sha256']),'prior_results':len(a['prior_results_sha256']),'historical_failure_hashes':len(a['preserved_failure_sha256'])}
        audit=load(stage+'_local_audit',ROOT/f'diagnostics/placement_{stage}_2026-11-15/audit.py')
        for row in r['episodes']:
            checked=audit.audit_episode(vroot,vroot/f'outputs/placement_{stage}_2026-11-15',row['job'],row['origin'],row['plan'],row['repeat'])
            differences={k:(checked[k],row[k]) for k in checked if checked[k]!=row[k]}
            assert set(differences)<= {'maximum_feedback_recompute_error'}
            assert checked['maximum_feedback_recompute_error']<1e-10 and row['maximum_feedback_recompute_error']<1e-10
            if differences:roundoff.append({'job':row['job'],'differences':differences,'unchanged_command_tolerance':1e-10})
            folder=mirror/'artifacts'/row['job'];tt=lines(folder/'task-trace.jsonl');ss=lines(folder/'steps.jsonl');ep=read(folder/'episode.json')
            for t in tt:
                obj=t['object_position'];target=t['target_site_position'];hand=t['gripper_site_position']
                ds=(math.dist(obj[:2],target[:2]),abs(obj[2]-target[2]),math.dist(obj,hand))
                maximum_geometry_error=max(maximum_geometry_error,max(abs(x-t[k]) for x,k in zip(ds,('target_xy_distance','target_abs_z_distance','gripper_object_distance'))))
                assert (ds[0]<.04 and ds[1]<.10 and ds[2]>.25)==t['native_success'];frames+=1
            span=max(math.dist(x['object_position'],y['object_position']) for x in tt[-8:] for y in tt[-8:])
            usable=bool(row['success'] and row['final_tilt_degrees']<=10 and row['final_machine_contact'] and not row['final_counter_contact'] and span<=.002)
            rows.append({'stage':stage,**{k:row[k] for k in ('origin','plan','repeat','job','success','commands_checked','first_success','release_index','final_xy_mm','final_hand_distance_mm','final_tilt_degrees','final_machine_contact','final_counter_contact')},'last8_position_span_mm':span*1000,'secondary_usable_reference':usable})
            commands+=len(ss);feedback+=row['feedback_commands_recomputed'];admissions+=len(row['admissions'])
    assert maximum_geometry_error<1e-12
    panel=[]
    for origin in (218,219,220,221):
        for plan in ('body_target','handle_target'):
            group={stage:next(x for x in rows if x['stage']==stage and x['origin']==origin and x['plan']==plan and not x['repeat']) for stage in mirrors}
            a,b=group['repair'],group['release'];fa=mirrors['repair']/'artifacts'/a['job'];fb=mirrors['release']/'artifacts'/b['job']
            sa,sb=lines(fa/'steps.jsonl'),lines(fb/'steps.jsonl');ta,tb=lines(fa/'task-trace.jsonl'),lines(fb/'task-trace.jsonl')
            assert [x['actual_action'] for x in sa[:384]]==[x['actual_action'] for x in sb[:384]] and ta[:385]==tb[:385]
            same_full=sa==sb and ta==tb
            panel.append({'origin':origin,'grasp':plan,'learned_continuation_successes':0,'learned_continuation_trials':3,
                          'precise_gate':a,'hover_gate':b,'first384_commands_and385_task_frames_exact':True,'entire_stage1_stage2_trace_exact':same_full})
    summary={'unique_cells':8,'independent_origins':4,'stage1_unique_successes':sum(p['precise_gate']['success'] for p in panel),
             'stage2_unique_successes':sum(p['hover_gate']['success'] for p in panel),'stage1_usable_references':sum(p['precise_gate']['secondary_usable_reference'] for p in panel),
             'stage2_usable_references':sum(p['hover_gate']['secondary_usable_reference'] for p in panel),
             'native_failure_to_success_cells':[[p['origin'],p['grasp']] for p in panel if not p['precise_gate']['success'] and p['hover_gate']['success']],
             'unchanged_complete_traces':sum(p['entire_stage1_stage2_trace_exact'] for p in panel)}
    report={'status':'completed','summary':summary,'panel':panel,'all_trials':rows,'sources':sources,'local_independent_audit':{'commands_checked':commands,'geometry_frames':frames,'maximum_geometry_metric_error':maximum_geometry_error,'feedback_commands_recomputed':feedback,'admissions_recomputed':admissions,'cross_host_metadata_roundoff':roundoff},
            'new_model_calls':0,'prediction_quality_or_selection_benefit_measured':False,'quality_screen_is_separate_from_native_utility':True}
    (out/'analysis.json').write_text(json.dumps(report,indent=2)+'\n')
    load('placement_render',Path(__file__).with_name('render.py')).run()

if __name__=='__main__':main()
