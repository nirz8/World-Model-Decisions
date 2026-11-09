import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from wmd.candidate_bundle import CAMERAS, write_candidate
from wmd.coffee_plans import CANDIDATES, ORIGINS, slots, summarize
from wmd.coffee_plan_evidence import verify
from wmd.coffee_qualification import INSTRUCTION, validate_trace
from wmd.core import digest
from wmd.comparison import admit_start
from wmd.observation_bundle import IMAGES,PROPRIO,write_bundle

ROOT=Path(__file__).resolve().parents[1]


class CoffeePlanEvidenceTests(unittest.TestCase):
    def test_full32_and_feedback16_pairing_survives_roundtrip_and_detects_consistent_log_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'run';run.mkdir();artifacts=root/'artifacts'
            def save(path,value):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value))
            p=json.loads((ROOT/'configs/coffee-plan-comparison-2026-11-09.json').read_text())
            obs={k:np.full((224,224,3),i,np.uint8) for i,k in enumerate(IMAGES)}
            obs.update({k:np.zeros(shape,np.float64) for k,shape in PROPRIO.items()})
            arrays={'actions':np.zeros((32,7),np.float32),**{k:np.zeros((224,224,3),np.uint8) for k in CAMERAS}}
            delta={'max_abs':0,'changed_channels':0,'proprio_exact':True,'views_distinct':True}
            origins={};calls=[];rows=slots();saved=[]
            for o in ORIGINS:
                manifests={}
                for count in [0,96,112,128]:
                    name=f'e{o}-{count}'
                    manifests[count]={'observation':name,'observation_manifest':write_bundle(run/'observations'/name,obs,INSTRUCTION,
                        {'task':'CoffeeSetupMug','layout':1,'style':1,'seed':o,'boundary':'initial' if count==0 else f'after{count}','settling_steps':10})}
                anchor=manifests[96]['observation_manifest'];proposals={};a=[[0.]*7 for _ in range(96)]
                prefix={'origin':o,'decision_action_index':96,'actions':a,'actions_sha256':digest(a),
                        'initial_observation':manifests[0]['observation'],'decision_observation':manifests[96]['observation'],
                        'decision_input_digest':anchor['digest'],'source_chunks':[]}
                for i in range(6):
                    name=f'e{o}-prefix{i}';write_candidate(run/'prefix_candidates'/name,arrays,anchor['digest'],195,.5,{})
                    prefix['source_chunks'].append(name)
                save(run/'prefixes'/f'origin{o}.json',prefix)
                for c in CANDIDATES:
                    name=f'e{o}-c{c}';m=write_candidate(run/'candidates'/name,arrays,anchor['digest'],c,.5,{})
                    proposal={'candidate':name,'manifest':m,'status':'cached' if c==195 else 'generated'};proposals[str(c)]=proposal
                    if c!=195:calls.append({'phase':f'e{o}-f0','session':None,'observation':manifests[96]['observation'],**proposal})
                origins[str(o)]={'proposals':proposals,'anchor_manifest':anchor,'initial_observation':manifests[0]['observation'],
                                 'anchor_observation':manifests[96]['observation']}
                for boundary,count in [('initial',0),('decision',96)]:
                    base=run/'references'/f'origin{o}'/boundary
                    save(base/'initial-nonimage-state.json',{'timestep':10+count});save(base/'initial-physics.json',{'time':1.+count/20})
                for row in [r for r in rows if r['origin']==o]:
                    n=32 if row['arm']=='full32' else 16;end=96+n;session=f'e{o}-{row["arm"]}-c{row["candidate_seed"]}-r{row["repeat"]}'
                    base=artifacts/session
                    steps=[{'episode_action_index':i,'step':10+i,'sim_time':1.+i/20,'actual_action':[0.]*11+[-1.],
                            'done':False,'success':i==end,'command_kind':'prefix' if i<=96 else 'candidate'} for i in range(1,end+1)]
                    task=[{'episode_action_index':i,'target_xy_distance':.02 if i==end else .2,'target_abs_z_distance':.02,
                           'gripper_object_distance':.3,'native_success':i==end,'object_position':[0.,0.,1.],
                           'both_finger_contact_proxy':False,'counter_contact':True} for i in range(end+1)]
                    proposal=proposals[str(row['candidate_seed'])]
                    chunk={'candidate':proposal['candidate'],'candidate_digest':proposal['manifest']['digest'],'steps_executed':n,
                           'requested_steps':n,'steps':steps[96:],'total_actions':end,'success':True,'terminal':True,**manifests[end]}
                    e={'origin':o,'actions_executed':end,'completed':True,'success':True,'initial_time':1.,'initial_step':10,
                       'initial':manifests[0],'decision':manifests[96],'chunks':[chunk],'nominal32_receipt':chunk if n==32 else None}
                    for boundary,count in [('initial',0),('decision',96)]:
                        save(base/boundary/'initial-nonimage-state.json',{'timestep':10+count})
                        save(base/boundary/'initial-physics.json',{'time':1.+count/20})
                    admission=admit_start({'timestep':10},{'time':1.},{'timestep':10},{'time':1.},delta,p)
                    row.update(status='finished',valid_start=True,completed=True,success=True,actions=end,sim_job=session,
                               session=session,phase=f'e{o}-f{row["repeat"]}',reset_check=admission,decision_check=admission,
                               trace_audit=validate_trace(steps,task,True,True,1.,10),nominal32_receipt=e['nominal32_receipt'])
                    save(run/f'{session}-ready.json',{'total_actions':96,'success':False,'initial_image_comparison':delta,'image_comparison':delta})
                    save(base/'episode.json',e)
                    (base/'steps.jsonl').write_text(''.join(json.dumps(s)+'\n' for s in steps))
                    (base/'task-trace.jsonl').write_text(''.join(json.dumps(t)+'\n' for t in task))
                    saved.append((base,e,steps))
            result={'status':'completed','branches':rows,'origins':origins,'model_calls':calls,'summary':summarize(rows,origins)}
            save(run/'result.json',result);save(run/'run.json',{'protocol':p,'source_commit':'test'})
            checked=verify(run,artifacts,True)
            self.assertEqual(checked['nominal32_available'],36)
            self.assertEqual(checked['postdecision_array_commands_checked'],36*32+12*16)
            self.assertEqual(checked['unique_prefix_array_commands_checked'],384)
            from wmd.coffee_plan_review import build,analyze
            review=root/'review';pack=build(root,'run',review)
            self.assertEqual(pack['items'],24)
            public=json.loads((review/'public-pack.json').read_text())
            self.assertTrue(all(set(i)=={'id','instruction','image','sha256'} for i in public['items']))
            judged={'pack_sha256':public['digest'],'reviewer':'synthetic test',
                    'items':{i['id']:{'label':'carried','reason':'synthetic'} for i in public['items']}}
            self.assertTrue(all(r['resolved'] for r in analyze(root,'run',review,judged)['decisions']))
            judged['items'][public['items'][0]['id']]={'label':'unclear','reason':'synthetic occlusion'}
            self.assertEqual(sum(r['uses_first_plan_fallback'] for r in analyze(root,'run',review,judged)['decisions']),1)
            judged['items'].pop(public['items'][0]['id'])
            with self.assertRaisesRegex(ValueError,'Incomplete'):analyze(root,'run',review,judged)
            # Mutate both the actual trace and its copied receipt. Immutable source arrays must still catch this.
            base,e,steps=saved[0];steps[96]['actual_action'][0]=.5;e['chunks'][0]['steps']=steps[96:]
            save(base/'episode.json',e)
            (base/'steps.jsonl').write_text(''.join(json.dumps(s)+'\n' for s in steps))
            with self.assertRaisesRegex(ValueError,'source arrays'):verify(run,artifacts,True)


if __name__=='__main__':unittest.main()
