"""Close a terminal saved-data diagnostic and preserve small versioned evidence."""
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file

base=ROOT/'outputs/gemma_presentation_2026-11-10';evidence=ROOT/'diagnostics/gemma_presentation_2026-11-10/evidence'
analysis=json.loads((base/'analysis.json').read_text());closing=json.loads((base/'closing.json').read_text())
names=['audit','audit02','infer','infer-stills'];jobs={}
for name in names:
    d=base/'jobs'/('gemmapres-20261110-'+name)
    result=json.loads((d/'result.json').read_text());job=json.loads((d/'job.json').read_text())
    assert result['state']==('failed' if name=='infer' else 'succeeded')
    jobs[name]={'result':result,'job':job,'stdout_sha256':sha256_file(d/'stdout.log'),'stderr_sha256':sha256_file(d/'stderr.log')}
assert 'torch.OutOfMemoryError' in (base/'jobs/gemmapres-20261110-infer/stderr.log').read_text()
assert not list((base/'infer').glob('*-numerics.json'))
assert json.loads((base/'infer-stills/completed.json').read_text())['requests']==10
gpu_seconds=sum(jobs[n]['result']['elapsed_seconds'] for n in ('infer','infer-stills'))
cpu_seconds=sum(jobs[n]['result']['elapsed_seconds'] for n in ('audit','audit02'))
assert gpu_seconds<=1800 and cpu_seconds<=600 and closing['selected_gpus_idle']
answers=json.loads((base/'answers.json').read_text())['cases']
assert len(answers)==10 and all(r['prefill_finite'] and r['scores_valid'] for r in answers)
summary={'schema':'wmd.gemma-presentation-final.v1','metrics':analysis['metrics'],
    'new_case_attempts':11,'valid_still_answers':10,'failed_video_prefills':1,'reused_video_answers':5,
    'gpu_job_seconds':gpu_seconds,'device_seconds':gpu_seconds*3,'cpu_job_seconds':cpu_seconds,
    'peak_cuda_bytes_completed_stills':[max(r['peak_cuda_bytes'][i] for r in answers) for i in range(3)],
    'jobs':jobs,'closing':closing,'all_completed_payloads_match_cpu':True,'all_completed_numerics_finite':True,
    'unmeasured_conditions':analysis['unmeasured_conditions'],'wrapper_guard_controls_passed':analysis['wrapper_guards_passed'],
    'visible_fact_readiness':False,'generated_content_readiness':False,'eventual_utility_readiness':False,
    'new_simulator_episodes':0,'new_cosmos_calls':0,'new_downloads':0,'training':False,
    'limitations':'Five inspected development cases from four origins; no unseen-case qualification. Video280 missing after OOM; no factorial-interaction estimate. Stills alter temporal context, media representation, labelling and total tokens together.'}
with (base/'final-report.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
readiness={'schema':'wmd.judge-readiness.v1','scope':'coffee presentation diagnostic',
    'qualified':False,'model_revision':'842da3794eaa0b77d5f08bae87a17459d91ff475',
    'evaluation_sha256':sha256_file(base/'analysis.json'),'protocol_sha256':sha256_file(ROOT/'configs/gemma-presentation-2026-11-10.json'),
    'ready_for_eventual_utility_ranking':False,'ready_for_generated_interpretation':False,
    'reason':'Development presentation comparison cannot qualify an unseen-case judge or future/utility scorer.'}
with (base/'readiness.json').open('x') as f:json.dump(readiness,f,indent=2);f.write('\n')
for n in ['analysis.json','answers.json','final-report.json','readiness.json','private-key.json','baseline.json']:
    shutil.copy2(base/n,evidence/n)
for source,dest in [('audit02/input-audit.json','input-audit.json'),('infer/provenance.json','failed-video-provenance.json'),
                    ('infer-stills/provenance.json','still-provenance.json'),('infer-stills/runtime.json','still-runtime.json')]:
    shutil.copy2(base/source,evidence/dest)
print(json.dumps({'gpu_job_seconds':gpu_seconds,'cpu_job_seconds':cpu_seconds,'jobs_terminal':4,'readiness':False}))
