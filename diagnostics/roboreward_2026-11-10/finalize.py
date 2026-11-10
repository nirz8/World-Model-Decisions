"""Read-only aggregation of stages and the existing plan bank; no new inference."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.roboreward import parse_answer

base=ROOT/'outputs/roboreward_2026-11-10'
def read(p):return json.loads(p.read_text())
def write(p,v):
    with p.open('x') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
private=read(base/'private-key.json');suite=read(base/'suite.json');config=read(ROOT/'configs/roboreward-2026-11-10.json')
grades={s:read(base/('grade-'+s+'.json')) for s in ('development','test') if (base/('grade-'+s+'.json')).exists()}
records={};executed={}
for stage in ('development','test','plans'):
    done=base/stage/'completed.json'
    if not done.exists():continue
    terminal=read(done);assert terminal['pack_sha256']==suite['packs'][stage]['sha256']
    rows={k['id']:read(base/stage/(k['id']+'.json')) for k in private[stage]}
    records[stage]=rows;executed[stage]={'requests':len(rows),'model_calls':sum(r['model_invoked'] for r in rows.values()),
                                       'seconds':terminal['seconds'],'completed_sha256':sha256_file(done)}
report={'schema':'wmd.roboreward-completed.v1','model':config['model'],'protocol_sha256':suite['protocol_sha256'],
        'prompt_sha256':suite['prompt_sha256'],'suite_sha256':sha256_file(base/'suite.json'),
        'stages':executed,'grades':grades,'human_review_received':(base/'human-review.json').exists(),
        'qualification':'pending' if grades.get('test',{}).get('real_control_gate') else 'failed_real_controls',
        'new_cosmos_queries':0,'new_simulator_episodes':0,'ready_for_research_attribution':False}
if (base/'grade-video-probe.json').exists():
    report['video_format_probe']=read(base/'grade-video-probe.json')
    report['video_format_probe']['completed']=read(base/'video_probe/completed.json')
    report['static_video_is_not_a_rollout']='Each camera image was repeated twice. This probes media encoding without added motion evidence; no published rollout-video benchmark is reproduced.'
if 'plans' in records:
    source=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror/grasp-01/result.json'
    bank=read(source);arrays=[]
    for domain in ('generated','actual'):
        for origin in (210,211,212,213):
            subset=sorted([k for k in private['plans'] if k['domain']==domain and k['origin']==origin],key=lambda k:k['candidate_seed'])
            answers={k['candidate_seed']:parse_answer(records['plans'][k['id']]['raw']) for k in subset}
            scores={str(seed):a['score'] for seed,a in answers.items()}
            all_known=all(v is not None for v in scores.values())
            chosen=max(answers,key=lambda seed:answers[seed]['score']) if all_known else 195
            valid=[v for v in scores.values() if v is not None]
            choices=[r for r in bank['branches'] if r['arm']=='full32' and r['origin']==origin and r['candidate_seed']==chosen]
            assert len(choices)==3
            arrays.append({'origin':origin,'domain':domain,'scores':scores,
               'stages':{str(seed):a['stage'] for seed,a in answers.items()},
               'all_scores_known':all_known,'score_range':max(valid)-min(valid) if valid else None,
               'stage_classes':len({a['stage'] for a in answers.values() if a['stage']!='unclear'}),
               'top_tied':sum(v==max(valid) for v in valid)>1 if valid else None,
               'selected_candidate_seed':chosen,'any_unknown_fallback_to_first':not all_known,
               'native_successes_over_three_continuations':sum(r['success'] for r in choices)})
    totals={d:sum(r['native_successes_over_three_continuations'] for r in arrays if r['domain']==d) for d in ('generated','actual')}
    first=sum(r['success'] for r in bank['branches'] if r['arm']=='full32' and r['candidate_seed']==195)
    report['plan_usefulness']={'source_sha256':sha256_file(source),'panels':arrays,'selected_native_successes_of12':totals,
      'first_plan_native_successes_of12':first,'observed_gain_over_first':{d:(n-first)/12 for d,n in totals.items()},
      'generated_all_four_sets_scored_flat':all(r['score_range']==0 for r in arrays if r['domain']=='generated'),
      'limit':'Scores describe visible progress; same-bank selected outcomes are descriptive development evidence, not held-out efficacy. No alternative beats first plan in the existing bank.'}
if (base/'human-review.json').exists():
    human=read(base/'human-review.json');review=read(base/'review-pack.json');mapping=read(base/'review-private-key.json')
    assert human['pack_sha256']==sha256_file(base/'review-pack.json')
    assert set(human['answers'])=={c['id'] for c in review['cases']}
    all_rows={cid:r for stage in ('test','plans') for cid,r in records.get(stage,{}).items()}
    compared=[]
    for source_key,c in zip(mapping['keys'],review['cases']):
        label=human['answers'][c['id']];row=all_rows.get(c['id'])
        answer=parse_answer(row['raw']) if row else None
        compared.append({'source_key':source_key,'human':label,'model':answer,
                         'stage_agrees':answer['stage']==label['stage'] if answer else None,
                         'tilt_agrees':answer['tilted']==label['tilted'] if answer else None})
    generated=[c for c in compared if c['source_key'].startswith('predicted-')]
    judgeable=[c for c in generated if c['human']['stage']!='unclear']
    known=[c for c in judgeable if c['model'] and c['model']['stage']!='unclear']
    gen_good=sum(c['stage_agrees'] is True for c in judgeable)
    holding=compared[:2]
    held_ok=(all(c['human']['stage']=='held_moving' and c['stage_agrees'] is True for c in holding)
             if all(c['model'] is not None for c in holding) else None)
    gen_ok=(bool(len(judgeable)>=2 and gen_good/len(judgeable)>=.9 and len(known)/len(judgeable)>=.8
                and all(c['stage_agrees'] is True for c in generated if c['human']['stage']=='unclear'))
             if all(c['model'] is not None for c in generated) else None)
    report['human_content_check']={'cards':compared,'human_judgeable_generated':len(judgeable),
      'generated_correct':gen_good if gen_ok is not None else None,
      'generated_coverage':len(known)/len(judgeable) if judgeable and gen_ok is not None else None,
      'generated_gate':gen_ok,'held_moving_gate':held_ok}
    real_ok=all(grades.get(s,{}).get('real_control_gate') is True for s in ('development','test'))
    report['qualification']='provisional_visible_progress' if real_ok and gen_ok and held_ok else 'not_qualified'
readiness={'schema':'wmd.judge-readiness.v1','scope':'coffee three-view visible progress',
   'qualified':report['qualification']=='provisional_visible_progress','model_revision':config['model']['revision'],
   'prompt_sha256':suite['prompt_sha256'],'input_domain':'canonical RGB224 simultaneous left/right/wrist actual/generated',
   'protocol_sha256':suite['protocol_sha256'],'evaluation_sha256':None,'ready_for_eventual_utility_ranking':False,
   'reason':report['qualification']}
write(base/'final-report.json',report);readiness['evaluation_sha256']=sha256_file(base/'final-report.json')
write(base/'readiness.json',readiness)
print(json.dumps({'qualification':report['qualification'],'stages':executed,'real_grades':{s:g['real_control_gate'] for s,g in grades.items()},
                  'plan_usefulness':report.get('plan_usefulness')},indent=2))
