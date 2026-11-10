"""Privately grade a completed fixed stage. Human labels are never model inputs."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.roboreward import grade

p=argparse.ArgumentParser();p.add_argument('stage',choices=['development','test']);a=p.parse_args()
base=ROOT/'outputs/roboreward_2026-11-10'
keys=json.loads((base/'private-key.json').read_text())[a.stage]
suite=json.loads((base/'suite.json').read_text())
done=json.loads((base/a.stage/'completed.json').read_text())
assert done['pack_sha256']==suite['packs'][a.stage]['sha256'] and done['requests']==len(keys)
records={k['id']:json.loads((base/a.stage/(k['id']+'.json')).read_text()) for k in keys}
report=grade(keys,records)
report.update(protocol_sha256=suite['protocol_sha256'],prompt_sha256=suite['prompt_sha256'],
              pack_sha256=done['pack_sha256'],completed_sha256=sha256_file(base/a.stage/'completed.json'),
              model_invocations=sum(r['model_invoked'] for r in records.values()),
              wrapper_black_abstentions=sum(not r['model_invoked'] for r in records.values()),
              seconds=done['seconds'])
with (base/('grade-'+a.stage+'.json')).open('x') as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps(report,indent=2))
