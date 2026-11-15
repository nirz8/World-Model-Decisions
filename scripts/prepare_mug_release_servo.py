"""Freeze a separate cohort; all original pilot files remain immutable."""
import ast,json,shutil,subprocess,sys,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.mug_release_servo import require_protocol
base=ROOT/'outputs/mug_release_servo_2026-11-16';base.mkdir()
old=ROOT/'outputs/mug_release_opportunity_2026-11-16'
closing=json.loads((old/'mirror/closing.json').read_text());assert closing['coordinator']['status']=='completed' and len(closing['jobs'])==27
assert closing['source_hashes_pass'] and closing['input_hashes_pass']
shutil.copytree(old/'input',base/'input')
protocol=json.loads((ROOT/'configs/mug-release-servo-2026-11-16.json').read_text());require_protocol(protocol)
(base/'input/protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
for case in sorted((base/'input/cases').iterdir()):
    m=json.loads((case/'manifest.json').read_text());m['predecessor_literal_tail_sha256']=m.pop('tail_sha256');m['continuation']='robot_proprioceptive_pose_servo'
    (case/'tail.npz').unlink();(case/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
shutil.copy2(old/'source-ledger.json',base/'source-ledger.json')
files=list((ROOT/'src/wmd').rglob('*.py'))+[ROOT/p for p in ['scripts/run_job.py','scripts/run_mug_release_servo_dgx.py','diagnostics/mug_release_servo_2026-11-16/worker.py','configs/mug-release-servo-2026-11-16.json']]
source=base/'source'
for p in files:
    if p.suffix=='.py':ast.parse(p.read_text())
    dest=source/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
previous=json.loads((old/'freeze.json').read_text())
freeze={'schema':'wmd.mug-release-servo-freeze.v1','source_commit_before_overlay':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    'source_sha256':{str(p.relative_to(source)):sha256_file(p) for p in source.rglob('*') if p.is_file()},
    'input_sha256':{str(p.relative_to(base/'input')):sha256_file(p) for p in (base/'input').rglob('*') if p.is_file()},
    'prior_evidence_sha256':previous['prior_evidence_sha256'],
    'predecessor_freeze_sha256':sha256_file(old/'freeze.json'),'predecessor_closing_sha256':sha256_file(old/'mirror/closing.json'),
    'authorization':'User16November permits experiments to refine mug-release study. Separately frozen withdrawal correction only, max26 slots, no model/training/new origins. Prior26 retained; no automatic third cohort.',
    'strongest_objections':previous['strongest_objections'],
    'calibration_gate':protocol['calibration_gate'],'screen':previous['screen']}
assert all(sha256_file(ROOT/p)==h for p,h in freeze['prior_evidence_sha256'].items())
(base/'freeze.json').write_text(json.dumps(freeze,indent=2)+'\n')
with tarfile.open(base/'upload.tar.gz','w:gz') as t:
    for name in ('source','input','freeze.json','source-ledger.json'):t.add(base/name,arcname=name)
print(json.dumps({'source_files':len(freeze['source_sha256']),'input_files':len(freeze['input_sha256']),'bytes':(base/'upload.tar.gz').stat().st_size,'prior_hashes':len(freeze['prior_evidence_sha256'])}))
