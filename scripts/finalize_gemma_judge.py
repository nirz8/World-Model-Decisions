"""Summarize a terminal factual check without promoting it to future ranking."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file

base=ROOT/'outputs/gemma_judge_2026-11-10'
evidence=ROOT/'diagnostics/gemma_judge_2026-11-10/evidence'
suite=json.loads((base/'suite.json').read_text())
grade=json.loads((base/'qualification-bf16-grade.json').read_text())
keys=json.loads((base/'private-key.json').read_text())
jobs=json.loads((base/'jobs-and-closing.json').read_text())
assert all(j['result']['state'] in ('succeeded','failed','timed_out','interrupted','launch_failed') for j in jobs['jobs'].values())
answers=[]
for stage in ('compatibility','qualification'):
    for k in keys[stage]:
        row=json.loads((base/(stage+'-bf16')/(k['id']+'.json')).read_text())
        assert row['precision_profile']=='bf16-repair'
        answers.append(dict(k,**row))
assert len(answers)==12
gpu_jobs={name:j['result']['elapsed_seconds'] for name,j in jobs['jobs'].items()
          if name in ('gemmajudge-20261110-compatibility','gemmajudge-20261110-compatibility-bf16','gemmajudge-20261110-qualification-bf16')}
total=sum(gpu_jobs.values());assert total<=2700
report={'schema':'wmd.gemma-final.v1','model':'google/gemma-4-31B-it',
        'revision':'842da3794eaa0b77d5f08bae87a17459d91ff475','executed_valid_dtype':'bfloat16',
        'factual_gate_passed':grade['passed'],'real_cases':9,'known_real_facts':27,
        'correct_facts':grade['correct'],'agreement':grade['agreement'],
        'macro_balanced_accuracy':grade['macro_balanced_accuracy'],'definite_coverage':grade['definite_coverage'],
        'missing_controls_passed':grade['missing_controls_passed'],'duplicate_consistent':grade['duplicate_consistent'],
        'false_released':grade['false_released'],'invalid_outputs':grade['invalid_outputs'],
        'case_attempts_including_failed_fp16':13,'completed_bf16_requests':12,
        'failed_fp16_prefill_requests':1,'generated_requests':0,'ranking_requests':0,
        'failed_fp16_interpretation':'Nonfinite prefill logits before generation; no semantic answer or accuracy measurement.',
        'gpu_job_seconds':total,'device_seconds':total*3,'gpu_job_seconds_by_stage':gpu_jobs,
        'peak_cuda_bytes_by_visible_device':[max(a['peak_cuda_bytes'][i] for a in answers) for i in range(3)],
        'input_hashes':'All12 inference payloads matched the frozen CPU audit exactly.',
        'scope':'Evaluated actual-video coffee-mug facts; '+('provisional functional pass only.' if grade['passed'] else 'not qualified.'),
        'unqualified_scopes':['generated-image interpretation','eventual-utility ranking','prediction-versus-scoring attribution'],
        'generated_stage_status':'Original4 cards unrun; native-dtype repair used one attempt, leaving3 under original16 ceiling.',
        'new_simulator_episodes':0,'new_cosmos_calls':0,'training':False,
        'software_validation':{'unit_checks_before_gpu':89,'bf16_finite_logits':True,
                               'input_hashes_matched':True,'output_format_valid':not grade['invalid_outputs']},
        'limitations':'Nine cases from six originating episodes, held pair shares212; development references combine user review and private native facts; sparse multiview clips and changed task interface are not an isolated model-size ablation.',
        'protocol_sha256':suite['protocol_sha256'],'repair_sha256':grade['repair_sha256'],
        'prompt_sha256':suite['prompt_sha256']}
readiness={'schema':'wmd.judge-readiness.v1','scope':'coffee actual-video visible-fact assistance',
           'qualified':grade['passed'],'model_revision':report['revision'],
           'prompt_sha256':suite['prompt_sha256'],'protocol_sha256':suite['protocol_sha256'],
           'repair_sha256':grade['repair_sha256'],'evaluation_sha256':sha256_file(base/'qualification-bf16-grade.json'),
           'input_domain':'Canonical224 RGB, three synchronized saved actual camera clips, eight sampled frames/view; native Gemma video processor70-token budget; BF16/eager on three V100s.',
           'ready_for_eventual_utility_ranking':False,'ready_for_generated_interpretation':False,
           'reason':('Provisional functional factual check only; generated domain and ranking untested.' if grade['passed']
                     else 'Factual gate failed: movement negatives, release positives and black-final abstention were missed.')}
for name,value in [('final-report.json',report),('readiness.json',readiness),('answers.json',{'cases':answers})]:
    with (base/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
for name in ('final-report.json','readiness.json','answers.json','qualification-bf16-grade.json',
             'compatibility-bf16-gate.json','jobs-and-closing.json'):
    shutil.copy2(base/name,evidence/name)
for name,origin in [('bf16-runtime.json','qualification-bf16/runtime.json'),
                    ('fp16-runtime.json','compatibility/runtime.json'),
                    ('gpu-execution-provenance.json','qualification-bf16/provenance.json'),
                    ('checkpoint-assets.json','download/assets.json')]:
    shutil.copy2(base/origin,evidence/name)
cmd=[sys.executable,str(ROOT/'scripts/check_judge_readiness.py'),'--record',str(base/'readiness.json'),'--scope',readiness['scope']]
actual=subprocess.run(cmd,capture_output=True,text=True)
assert actual.returncode==(0 if grade['passed'] else 1)
wrong=subprocess.run(cmd[:-1]+['eventual-utility ranking'],capture_output=True,text=True)
assert wrong.returncode==1
print(json.dumps(report,indent=2))
