"""Grade local copies, preserving raw model answers and private references."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.judge_qualification import grade

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('stage',choices=['sanity','development','locked'])
a=p.parse_args()
base=ROOT/'outputs/judge_qualification_2026-11-10'
private=json.loads((base/'private-key.json').read_text())
suite=json.loads((base/'suite.json').read_text())
stages=['sanity','development'] if a.stage=='development' else [a.stage]
responses={};runtime={}
for stage in stages:
    expected=suite['packs'][stage]
    completed=json.loads((base/stage/'completed.json').read_text())
    assert completed['pack_sha256']==expected['sha256'] and completed['requests']==expected['requests']
    for key in private['stages'][stage]:
        path=base/stage/(key['id']+'.json'); row=json.loads(path.read_text())
        assert row['id']==key['id'] and row['id'] not in responses
        responses[row['id']]=row['raw']
    runtime[stage]={'runtime_sha256':sha256_file(base/stage/'runtime.json'),
                    'completed_sha256':sha256_file(base/stage/'completed.json'),
                    'requests':completed['requests'],'seconds':completed['seconds']}
keys=private['splits'][a.stage] if a.stage!='sanity' else private['stages']['sanity']
result=grade(keys,responses,sanity=a.stage=='sanity')
result.update(protocol_sha256=suite['protocol_sha256'],prompt_sha256=suite['prompt_sha256'],
              suite_sha256=sha256_file(base/'suite.json'),execution=runtime)
with (base/('grade-'+a.stage+'.json')).open('x') as f:
    json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
print(json.dumps(result,indent=2))
