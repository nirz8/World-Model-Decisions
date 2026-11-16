"""Freeze one legal history rule before fresh replication release work exists."""
import json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'outputs/mug_release_replication_2026-11-16'
data={'schema':'wmd.release-tracking-reference.v1','rule':'Compute median Euclidean norm of the last16 issued translation commands (steps369..384). Compute maximum pairwise hand-position distance from legal observations368,376,384. If median>=0.1 and span<=0.002m choose lower15; otherwise inward30.',
 'thresholds':{'median_command_norm_minimum':.1,'hand_span_maximum_m':.002},'development':'Exploratory on mr04 old8;5/8 successes equals that bank ceiling. No fresh mr05 branch outcome used. Thresholds frozen once, no fresh-data tuning.',
 'input_whitelist':['past issued7D commands369..384','legal robot0_eef_pos at368/376/384','candidate IDs'],
 'excluded_inputs':['current or future mug/target physics','contact flags','future robot states','outcome labels','origin ID as a feature'],
 'scope':'A legal reactive-history selector in this scripted-preparation experiment; not a vision-only end-to-end policy qualification. All learned comparators must receive the same causally available action/proprio history.',
 'interpretation':'Compare on all fresh states and the predecision held subset, including ties/failures. If it captures the bank ceiling, this bank cannot establish added utility from a learned future selector. Original grades and physical gates unchanged.'}
CODE='''from pathlib import Path
import json,sys,datetime,hashlib
b=Path('/raid/users_data/nsassy/World-Model-Decisions/outputs/mug_release_replication_2026-11-16')
assert not list((b/'artifacts').glob('*-r[01]')), 'Fresh release already allocated: do not freeze'
d=json.load(sys.stdin);d['frozen_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();d['fresh_release_artifacts_at_freeze']=0
p=b/'tracking-reference-freeze.json'
with p.open('x') as f:json.dump(d,f,indent=2);f.write('\\n')
# Correct only a possible JSON trailing-literal-newline formatting error in the earlier contact reference.
old=b/'current-contact-baseline-freeze.json'
try:json.loads(old.read_text())
except json.JSONDecodeError:
 t=old.read_text();assert t.endswith('\\\\n');fixed=t[:-2]+'\\n';json.loads(fixed)
 before=hashlib.sha256(t.encode()).hexdigest();old.with_suffix('.before-format.txt').write_text(t);old.write_text(fixed)
 (b/'contact-reference-format-note.json').write_text(json.dumps({'scope':'JSON trailing newline formatting only; frozen rule/timestamp unchanged','before_sha256':before,'after_sha256':hashlib.sha256(fixed.encode()).hexdigest()},indent=2)+'\\n')
print(json.dumps(d))
'''
ssh=['ssh','-o','ControlPath=none','-o','ControlMaster=no','-o','BatchMode=yes','-o','ConnectTimeout=12','lab-dgx']
r=subprocess.run(ssh+['python3 -c '+shlex.quote(CODE)],input=json.dumps(data),capture_output=True,text=True,check=True)
d=json.loads(r.stdout);(BASE/'tracking-reference-freeze.json').write_text(json.dumps(d,indent=2)+'\n');(ROOT/'diagnostics/mug_release_replication_2026-11-16/evidence/tracking-reference-freeze.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d))
