"""Join actual model scores and both executed outcomes on the coordinator side."""
import json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
sys.path.insert(0,str(ROOT/'src'))
from wmd.scorers import NativeValueScorer
from wmd.core import ArgmaxSelector
r=ROOT/'outputs/dgx_limits_2026-11-04';bank=json.loads((r/'dgx-model-bank-bf16-01/model-bank.json').read_text())
rows=[]
for sample,job in [(bank['samples'][0],'dgx-candidate-replay-01'),(bank['samples'][2],'dgx-candidate-replay-seed196-01')]:
 replay=json.loads((r/job/'replay.json').read_text());m=sample['manifest']
 # First repeat has the same full candidate bytes/value as the separately saved cold sample.
 if sample['seed']==195:
  cold=json.loads((r/'dgx-model-joint-bf16-02/model-joint.json').read_text())['candidate_manifest']
  assert cold['sha256']==m['sha256'] and cold['value']==m['value'] and cold['input_digest']==m['input_digest']
  assert replay['candidate_digest']==cold['digest']
 else:assert replay['candidate_digest']==m['digest']
 assert replay['input_digest']==m['input_digest'] and replay['steps_executed']==32 and not replay['early_done']
 rows.append({'id':str(sample['seed']),'value':m['value'],'terminal_success':replay['terminal_success'],'strict_initial_rgb_equal':replay['strict_initial_rgb_equal'],'replay_job':job})
scores=NativeValueScorer().score([{'value':x['value']} for x in rows]);chosen=ArgmaxSelector().select([x['id'] for x in rows],scores)
report={'scope':'engineering transport/scoring/selection/outcome join only; not a scientific comparison','input_digest':bank['samples'][0]['manifest']['input_digest'],'rows':rows,'selected_id':chosen,'all_replay_steps':32,'research_collection_qualified':False,'reasons':['native-baseline equivalence open','initial image equality fails for one replay','only one state and two candidates','no full-policy competence or selection headroom established']}
with (r/'engineering-bank.json').open('x') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
