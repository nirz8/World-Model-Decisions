"""Private grading after inference; never imported by the model worker."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.roboreward_motion import grade_controls

base=ROOT/'outputs/roboreward_motion_2026-11-10'
suite=json.loads((base/'suite.json').read_text())
assert suite['protocol_sha256']==sha256_file(ROOT/'configs/roboreward-motion-2026-11-10.json')
keys=json.loads((base/'private-key.json').read_text())['controls']
records={k['id']:json.loads((base/'controls'/(k['id']+'.json')).read_text()) for k in keys}
assert json.loads((base/'controls/completed.json').read_text())['requests']==10
grade=grade_controls(keys,records)
grade.update(protocol_sha256=suite['protocol_sha256'],pack_sha256=suite['stages']['controls']['pack_sha256'],
             records_sha256={cid:sha256_file(base/'controls'/(cid+'.json')) for cid in records})
with (base/'grade-controls.json').open('x') as f:
    json.dump(grade,f,indent=2);f.write('\n')
print(json.dumps(grade,indent=2))
