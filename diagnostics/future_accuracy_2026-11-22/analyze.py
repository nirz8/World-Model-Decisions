"""Independent saved-input, encoder-construction, readout and decision audit."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.fixed_forecast import repeated_vector_mean,validate_public
from wmd.candidate_bundle import CAMERAS,read_candidate
O=(210,211,212,213);P=(5,20);C=('native','bridge','actual')
def read(p):return json.loads(p.read_text())
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def bf16(x):
    u=np.asarray(x,dtype=np.float32).copy().view(np.uint32)
    return ((u+0x7fff+((u>>16)&1))&np.uint32(0xffff0000)).view(np.float32)
def eq(a,b):np.testing.assert_array_equal(a,b)
def decisions(scores,keys):
    lookup={(r['origin'],r['plan'],r['repeat'],r['condition']):r['value'] for r in scores if not r['duplicate']}
    assert set(lookup)=={(o,p,r,c) for o in O for p in P for r in range(3) for c in C}
    successes={(k['origin'],k['plan_steps']):sum(k['successes']) for k in keys}
    cells={}
    for c in C:
        cells[c]=[]
        for o in O:
            means={p:float(np.mean([lookup[o,p,r,c] for r in range(3)])) for p in P}
            choose=lambda values:max(P,key=values.__getitem__)
            selected=choose(means);single=[choose({p:lookup[o,p,r,c] for p in P}) for r in range(3)]
            cells[c].append({'origin':o,'mean_scores':means,'margin_20_minus_5':means[20]-means[5],
                'seed_margins':[lookup[o,20,r,c]-lookup[o,5,r,c] for r in range(3)],
                'chosen':selected,'single_choices':single,'selected_cached_successes':successes[o,selected],
                'seedwise_selected_cached_means':[successes[o,p]/3 for p in single],
                'regret_successes':max(successes[o,p] for p in P)-successes[o,selected],
                'utility_tied':successes[o,5]==successes[o,20]})
    totals={c:sum(x['selected_cached_successes'] for x in rows) for c,rows in cells.items()}
    contrasts={}
    for left,right in [('bridge','actual'),('native','bridge'),('native','actual')]:
        contrasts[left+'-to-'+right]=[{'origin':o,'mean_margin_delta':b['margin_20_minus_5']-a['margin_20_minus_5'],
            'seed_margin_deltas':[y-x for x,y in zip(a['seed_margins'],b['seed_margins'])],
            'choice_before':a['chosen'],'choice_after':b['chosen'],'selected_success_delta':b['selected_cached_successes']-a['selected_cached_successes'],
            'utility_tied':a['utility_tied']} for o,a,b in zip(O,cells[left],cells[right])]
    return {'conditions':cells,'cached_selected_successes_out_of_12':totals,'contrasts':contrasts,
        'baselines':{'fixed5_successes':sum(successes[o,5] for o in O),'fixed20_successes':sum(successes[o,20] for o in O),
        'uniform_expected_successes':sum(successes.values())/2,'bank_ceiling_successes':sum(max(successes[o,p] for p in P) for o in O)},
        'independent_origins':4,'utility_informative_origins':[o for o in O if successes[o,5]!=successes[o,20]],
        'new_simulator_trials':0}
def analyze(base,mirror):
    freeze=read(base/'freeze01.json');assert freeze==read(mirror/'freeze01.json')
    for group,folder in [('source_sha256','source01'),('input_sha256','input')]:
        assert all(sha256_file(base/folder/n)==h for n,h in freeze[group].items())
    assert all(sha256_file(ROOT/n)==h for n,h in freeze['prior_result_sha256'].items())
    assert all(sha256_file(ROOT/x['path'])==x['sha256'] for x in freeze['lineage'])
    closing=read(mirror/'closing.json');assert closing['status']=='completed' and closing['generation_calls']==74
    assert closing['source_hashes_pass'] and closing['input_hashes_pass']
    assert all(x['state']=='succeeded' for x in closing['jobs'].values())
    pack=validate_public(read(base/'input/pack.json'));keys=read(ROOT/'outputs/fixed_action_forecast_2026-11-11/private-key.json')
    scores=[];errors=[];audits=[];baselines=0;duplicates=[];pair_errors=[]
    for o in O:
        out=mirror/f'e{o}';report=read(out/'completed.json')
        admission=read(mirror/f'admission-e{o}.json')
        assert admission['admitted'] and len(admission['checks'])<=12
        for check in admission['checks'][-3:]:
            uuid,mem,util=[x.strip() for x in check['gpu'].split(',')]
            assert check['idle'] and int(mem)<=512 and int(util)==0 and uuid not in check['apps']
        assert report['status']=='completed' and report['generation_calls']==(19 if o in (210,211) else 18)
        assert len(report['scores'])==report['generation_calls'] and len(report['artifacts'])==12
        assert len(list(out.glob('request*.json')))==len(list(out.glob('trace*.json')))==len(report['scores'])
        stats=read(out/'runtime.json')['stats'];lo=np.array(stats['proprio_min']);hi=np.array(stats['proprio_max'])
        source={p:arrays(out/f'source-p{p}.npz') for p in P}
        eq(source[5]['base'][:,:,:5],source[20]['base'][:,:,:5])
        data={};truth={};physical={}
        for p in P:
            case=next(c for c in pack['cases'] if c['origin']==o and c['plan_steps']==p);cid=case['id']
            original=arrays(base/'input/latents'/(cid+'.npz'))['base'];eq(source[p]['base'],original)
            candidate,cm=read_candidate(base/'input/candidates'/case['candidate'],case['input_digest'])
            target=arrays(base/'input/actuals'/(cid+'.npz'));true=target['proprio'];normal=2*((true-lo)/(hi-lo))-1;truth[p]=true
            for r in range(3):
                cached=arrays(base/'input/scores'/f'e{o}-p{p}-r{r}.npz')
                # Independent CPU approximate command decoder plus exact CUDA admission.
                normalized=cached['input'][0,:,5].reshape(56,32,7).mean(0,dtype=np.float64)
                assert np.isfinite(normalized).all()
                admission=next(x for x in report['admissions'] if x['plan']==p and x['repeat']==r)
                assert admission['commands_bit_equal'] and admission['context_replay_exact']
                for c in C:
                    e=arrays(out/f'{c}-p{p}-r{r}.npz');latent=e['latent'];data[p,r,c]=e
                    assert latent.shape==(1,16,11,28,28) and np.isfinite(latent).all()
                    eq(latent[:,:,:6],cached['input'][:,:,:6]);eq(latent[:,:,10:],cached['input'][:,:,10:])
                    if c=='native':
                        eq(latent,cached['input'])
                        saved=arrays(base/'input/predictions'/f'{cid}-r{r}.npz')
                        for field in [*CAMERAS,'normalized_proprio']:eq(e[field],saved[field])
                    else:
                        art=next(x for x in report['artifacts'] if x['plan']==p and x['repeat']==r and x['condition']==c)
                        assert sha256_file(out/art['file'])==art['sha256']
                        eq(e['encoded'][:,:,:7],source[p]['clean_encoded'][:,:,:7]);eq(latent[:,:,7:10],e['encoded'][:,:,7:10])
                        injected=bf16(normal if c=='actual' else data[p,r,'native']['normalized_proprio'])
                        eq(injected,e['injected_proprio']);eq(latent[0,:,6],np.tile(injected,1394)[:12544].reshape(16,28,28))
                        if c=='actual' and r:
                            # Conditional frames are identical; slot10 preserves each
                            # cached recipient's unconditioned value placeholder.
                            eq(latent[:,:,:10],data[p,0,'actual']['latent'][:,:,:10])
                    prop=repeated_vector_mean(latent[0,:,6]);eq(prop,e['normalized_proprio'])
                    phys=(prop.astype(float)+1)*.5*(hi-lo)+lo;physical[p,r,c]=phys
                    camera={k:float(np.mean(abs((e[k].astype(float)-target[k].astype(float))/255))) for k in CAMERAS}
                    errors.append({'origin':o,'plan':p,'repeat':r,'condition':c,'rgb_mae':float(np.mean(list(camera.values()))),
                        'camera_mae':camera,'normalized_proprio_mae':float(np.mean(abs(prop-normal))),
                        'eef_position_error_mm':1000*float(np.linalg.norm(phys[2:5]-true[2:5]))})
        for r in range(3):
            for c in C:
                effect=(physical[20,r,c][2:5]-physical[5,r,c][2:5])-(truth[20][2:5]-truth[5][2:5])
                pair_errors.append({'origin':o,'repeat':r,'condition':c,'hand_action_effect_error_mm':float(np.linalg.norm(effect))*1000})
        for s in report['scores']:
            p,r,c=s['plan'],s['repeat'],s['condition'];tr=read(out/s['trace_file'].replace('call','trace').replace('.npz','.json'))
            assert sha256_file(out/tr['file'])==tr['sha256']
            request=read(out/s['trace_file'].replace('call','request').replace('.npz','.json'))
            for field in ('origin','plan','repeat','condition','duplicate'):assert tr[field]==s[field]==request[field]
            assert tr['seed']==s['value_seed']==405+r and tr['steps']==request['steps']==20 and tr['conditioning']==10
            z=arrays(out/s['trace_file']);eq(z['input'],data[p,r,c]['latent']);eq(z['input'][:,:,:10],z['output'][:,:,:10])
            assert np.isfinite(z['output']).all() and tr['previous_unchanged'] and tr['conditioned_frames_equal']
            scalar=float(np.clip((np.mean(z['output'][0,:,10],dtype=np.float64)+1)/2,0,1));assert abs(scalar-s['value'])<=1e-6
            if c=='native':
                cached=arrays(base/'input/scores'/f'e{o}-p{p}-r{r}.npz');eq(z['output'],cached['output'])
                assert s['archive_output_exact'] and s['archive_value_exact'];baselines+=1
            if s['duplicate']:
                first=next(x for x in report['scores'] if x['plan']==p and x['repeat']==r and x['condition']==c and not x['duplicate'])
                eq(z['output'],arrays(out/first['trace_file'])['output']);assert s['value']==first['value'];duplicates.append(s)
            audits.append({'origin':o,'call':tr['call'],'condition':c,'input_and_output_pass':True,'scalar_abs_error':abs(scalar-s['value'])})
            scores.append(s)
    assert len(audits)==74 and baselines==24 and len(duplicates)==2 and len(errors)==72
    fields=('rgb_mae','normalized_proprio_mae','eef_position_error_mm')
    means={c:{f:float(np.mean([e[f] for e in errors if e['condition']==c])) for f in fields} for c in C}
    improvements=[]
    for o in O:
        for p in P:
            for r in range(3):
                a,b=(next(e for e in errors if (e['origin'],e['plan'],e['repeat'],e['condition'])==(o,p,r,c)) for c in ('bridge','actual'))
                improvements.append({'origin':o,'plan':p,'repeat':r,**{f:b[f]<a[f] for f in fields}})
    result={'status':'completed','decision':decisions(scores,keys),'fidelity_means':means,'fidelity_rows':errors,
        'actual_better_than_bridge_counts':{f:sum(x[f] for x in improvements) for f in fields},'paired_accuracy_improvements':improvements,
        'hand_action_effect_errors':pair_errors,'scores':scores,'audit':{'calls':len(audits),'exact_archive_baselines':baselines,
        'exact_actual_repeats':len(duplicates),'source_hashes':len(freeze['source_sha256']),'input_hashes':len(freeze['input_sha256']),
        'lineage_hashes':len(freeze['lineage']),'prior_report_hashes':len(freeze['prior_result_sha256']),'independent_checks':audits},
        'execution':closing,'new_forecasts':0,'new_trials':0,'learned_predictor_improvement_tested':False}
    return result
if __name__=='__main__':
    base=ROOT/'outputs/future_accuracy_2026-11-22';report=analyze(base,base/'mirror')
    out=ROOT/'diagnostics/future_accuracy_2026-11-22/evidence';out.mkdir(exist_ok=True)
    (out/'final-report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:report[k] for k in ('decision','fidelity_means','actual_better_than_bridge_counts')},indent=2))
