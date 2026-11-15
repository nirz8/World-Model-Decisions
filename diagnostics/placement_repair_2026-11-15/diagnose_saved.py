"""CPU-only analysis of every saved full-task first-opening and placement entry."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file

def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def run(mirror):
    rows=[];files={}
    for p in sorted((mirror/'artifacts').glob('*/episode.json')):
        e=read(p);tt=lines(p.with_name('task-trace.jsonl'));ss=lines(p.with_name('steps.jsonl'))
        assert e['completed'] and type(e['success']) is bool
        opened=next((x['episode_action_index'] for x in ss[192:] if x['actual_action'][6]<0),None)
        enter=next((x['episode_action_index'] for x in tt[193:] if x['target_xy_distance']<.04 and x['target_abs_z_distance']<.1),None)
        lost=next((x['episode_action_index'] for x in tt[193:] if not x['both_finger_contact_proxy']),None)
        row={'origin':e['origin'],'plan':e['plan'],'stream':e['continuation_seed'],'success':e['success'],
             'first_open_index':opened,'first_region_entry':enter,'first_contact_proxy_loss':lost,
             'first_open_xy_before_mm':None if opened is None else 1000*tt[opened-1]['target_xy_distance'],
             'first_open_xy_after_mm':None if opened is None else 1000*tt[opened]['target_xy_distance'],
             'first_open_contact_before':None if opened is None else tt[opened-1]['both_finger_contact_proxy'],
             'final_xy_mm':1000*tt[-1]['target_xy_distance'],'final_hand_mm':1000*tt[-1]['gripper_object_distance']}
        rows.append(row)
        for q in (p,p.with_name('steps.jsonl'),p.with_name('task-trace.jsonl')):files[str(q.relative_to(mirror))]=sha256_file(q)
    assert len(rows)==36
    summary={}
    for plan in ('base_hold','body_target','handle_target'):
        group=[x for x in rows if x['plan']==plan]
        summary[plan]={'runs':len(group),'successes':sum(x['success'] for x in group),
                       'first_open_outside_xy_region_before':sum(x['first_open_xy_before_mm'] is not None and x['first_open_xy_before_mm']>=40 for x in group),
                       'first_open_outside_xy_region_after':sum(x['first_open_xy_after_mm'] is not None and x['first_open_xy_after_mm']>=40 for x in group),
                       'never_entered_region':sum(x['first_region_entry'] is None for x in group)}
    return {'cpu_only':True,'new_model_calls':0,'new_simulator_steps':0,'summary':summary,'cases':rows,'source_sha256':files,
            'caution':'First opening is a command sign, not proof of physical release. Contact proxy loss is not definitive holding. Association is not a unique causal explanation.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mirror',type=Path,default=ROOT/'outputs/grasp_completion_2026-11-12/mirror');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.mirror);a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r['summary']))
