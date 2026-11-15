"""One prospective early-termination amendment; execute only24 unrun slots."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');BASE=ROOT/'outputs/mug_release_servo_2026-11-16';SOURCE=BASE/'source';sys.path.insert(0,str(SOURCE/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch,write_once
from wmd.mug_release_opportunity import slots,case_id
p=BASE/'amendment.json';amendment=json.loads(p.read_text());assert sha256_file(Path(__file__))==amendment['coordinator_sha256']
old=json.loads((BASE/'coordinator-result.json').read_text());assert old['status']=='calibration_stopped'
checks=json.loads((BASE/'calibration-result.json').read_text());assert len(checks)==2
for x in checks:
    # The independently measured motion gate passed. Target error was right-censored by native first-success stopping.
    assert x['exit_code']==0 and x['outward_m']>=.18 and x['rise_m']>=.025
    row=slots(x['calibration']['origin'])[x['calibration']['slot']];cid=case_id(row['origin'],row['grasp'])
    ep=json.loads((BASE/'artifacts'/f'mr02-{cid}-{row["plan"]}-r{row["repeat"]}'/'episode.json').read_text())
    assert ep['status']=='completed' and ep['success'] and 416<ep['actions_executed']<600
if '--detach' in sys.argv:
    job,_=launch(ROOT/'outputs/jobs','mr02-continuation',[sys.executable,str(Path(__file__).resolve()),'--coordinator'],6000,ROOT,SOURCE/'scripts/run_job.py',detach=True)
    print(json.dumps({'job':str(job),'detached':True}));sys.exit(0)
start=time.monotonic();results=[]
for wave in ((218,219),(220,221)):
    procs=[(o,subprocess.Popen([sys.executable,str(SOURCE/'scripts/run_mug_release_servo_dgx.py'),'--origin',str(o)])) for o in wave]
    result=[{'origin':o,'exit_code':proc.wait()} for o,proc in procs];results.extend(result)
    if any(x['exit_code'] for x in result):break
result={'status':'completed' if len(results)==4 and all(x['exit_code']==0 for x in results) else 'stopped',
    'origins':results,'seconds':time.monotonic()-start,'model_calls':0,'calibration_reused':2,'simulator_slots_total_maximum':26,
    'amendment_sha256':sha256_file(p),'initial_coordinator_status_preserved':old['status']}
write_once(BASE/'continuation-result.json',result);print(json.dumps(result));sys.exit(0 if result['status']=='completed' else 1)
