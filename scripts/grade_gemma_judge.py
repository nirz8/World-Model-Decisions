"""Private post-inference grading; no labels are exposed to the model worker."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.gemma_judge import FACTS,grade,parse_answer

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('stage',choices=['compatibility','qualification','generated'])
p.add_argument('--bf16-repair',action='store_true');a=p.parse_args()
suffix='-bf16' if a.bf16_repair else ''
base=ROOT/'outputs/gemma_judge_2026-11-10'
suite=json.loads((base/'suite.json').read_text());keys=json.loads((base/'private-key.json').read_text())
assert suite['protocol_sha256']==sha256_file(ROOT/'configs/gemma-judge-2026-11-10.json')
cpu_audit={c['id']:c for c in json.loads((base/'audit/input-audit.json').read_text())['cases']}
def records(stage):
    folder=base/(stage+suffix)
    completed=json.loads((folder/'completed.json').read_text())
    assert completed['requests']==suite['stages'][stage]['requests']
    assert completed['pack_sha256']==suite['stages'][stage]['pack_sha256']
    result={k['id']:json.loads((folder/(k['id']+'.json')).read_text()) for k in keys[stage]}
    for cid,row in result.items():
        assert row['input_tensor_sha256']==cpu_audit[cid]['input_tensor_sha256'],'Inference payload differs from frozen CPU audit'
    return result
if a.stage=='compatibility':
    rows=records(a.stage);runtime=json.loads((base/(a.stage+suffix)/'runtime.json').read_text())
    valid={}
    for cid,r in rows.items():
        try:parse_answer(r['clean']);parsed=True
        except (ValueError,TypeError):parsed=False
        valid[cid]=bool(parsed and r['prefill_logits_finite'] and r['generation_scores_valid'])
    report={'schema':'wmd.gemma-compatibility-gate.v1','passed':all(valid.values()) and len(valid)==2
            and set(runtime['device_map'].values())=={0,1,2},'case_checks':valid,
            'semantic_accuracy':'Not graded in this stage; combine with qualification references.',
            'device_map':runtime['device_map']}
    filename='compatibility'+suffix+'-gate.json'
elif a.stage=='qualification':
    report=grade(keys['compatibility']+keys['qualification'],records('compatibility')|records('qualification'))
    filename='qualification'+suffix+'-grade.json'
else:
    rows=records('generated');answers={cid:parse_answer(r['clean']) for cid,r in rows.items()}
    known=[(k,f) for k in keys['generated'] for f in FACTS if k['reference'][f] is not None]
    correct=sum(answers[k['id']][f]==k['reference'][f] for k,f in known)
    report={'schema':'wmd.gemma-generated-descriptive.v1','known_facts':len(known),'correct':correct,
            'agreement':correct/len(known) if known else None,
            'unknown_human_cases':[k['source'] for k in keys['generated'] if all(v is None for v in k['reference'].values())],
            'cases':[dict(k,answer=answers[k['id']]) for k in keys['generated']],
            'ready_for_eventual_utility_ranking':False,
            'scope':'Descriptive agreement on two judgeable generated endpoints; remaining human-unclear labels ungraded.'}
    filename='generated-grade.json'
report.update(protocol_sha256=suite['protocol_sha256'],prompt_sha256=suite['prompt_sha256'])
if a.bf16_repair:
    report.update(precision_profile='bf16-repair',repair_sha256=sha256_file(ROOT/'configs/gemma-bf16-repair-2026-11-10.json'))
with (base/filename).open('x') as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps(report,indent=2))
