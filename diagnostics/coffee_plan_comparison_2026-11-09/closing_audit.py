"""Read-only terminal-job, idle-device and preserved-bank audit after review is fixed."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish

REMOTE='/raid/users_data/nsassy/World-Model-Decisions'
OLD={
    'outputs/comparison_bank_2026-11-05/b0-01/result.json':'016ee9152997a991a2c193632c082ceeb318f3d9b08b2da5a68711109a5b1db0',
    'outputs/comparison_bank_2026-11-05/b1-01/result.json':'5673c961f5f37a8d99df4dd401a052318b71c8a44aee20490efe205716793b09',
    'outputs/comparison_bank_2026-11-05/b2-01/result.json':'aa20ef580217aec42c33e73a2b81df927210098a567c1de0aabe9e3da3c183b1',
    'outputs/comparison_bank_2026-11-05/b3-01/result.json':'d80dbcf8da94f8ae0a0cb026183366e0c4cec28289cc38cf0ccf743829840aab',
    'outputs/contact_decisions_2026-11-08/contact-02/result.json':'6261586fe1dc30deb13adb3f9a0119ffd0c1174a7e512d1d6976ffb6f66fdc4b',
    'outputs/replanning_control_2026-11-09/replan-01/result.json':'4057570551e5dc440a3431b221368f14f7499a916473ed28370e744e7b6fe932',
    'outputs/coffee_qualification_2026-11-09/coffee-01/result.json':'fae31be9b028c1c62fb88c96a30bf7287ad8b8d18d2da8d2da30bd882be25588',
}


def main():
    final=ROOT/'outputs/coffee_plan_final_2026-11-09/grasp-01/completed-comparison.json'
    completed=json.loads(final.read_text())
    if completed['status']!='completed' or not completed['visual_assessment']['judgments_complete']:
        raise ValueError('Fix all visual judgments and finalize before closing audit')
    code='''import csv,datetime,hashlib,io,json,subprocess
from pathlib import Path
r=Path(REMOTE)
result=json.loads((r/'outputs/coffee_plan_comparison_2026-11-09/grasp-01/result.json').read_text())
jobs={p['job'] for p in result['model_phases']}|{b['sim_job'] for b in result['branches']}
assert len(jobs)==64
terminal={n:json.loads((r/'outputs/jobs'/n/'result.json').read_text()) for n in sorted(jobs)}
assert all(t['state']=='succeeded' for t in terminal.values())
extra=['coffee-plans-20261109-01','coffee-plan-export-20261109-01','coffee-review-geometry-20261109-01','coffee-review-geometry-20261109-02']
extra+=['coffee-review-preprocess-e'+str(o)+'-20261109-01' for o in [210,211,212,213]]
analysis={n:json.loads((r/'outputs/jobs'/n/'result.json').read_text()) for n in extra}
assert all(t['state']==('failed' if n=='coffee-review-geometry-20261109-01' else 'succeeded') for n,t in analysis.items())
hashes={n:hashlib.sha256((r/n).read_bytes()).hexdigest() for n in OLD}
assert hashes==OLD,'Earlier completed result changed'
raw=subprocess.check_output(['nvidia-smi','-i','1,2','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
gpus=[{'index':int(v[0]),'uuid':v[1].strip(),'memory_used_mib':int(v[2]),'utilization_percent':int(v[3])} for v in csv.reader(io.StringIO(raw))]
apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
selected={g['uuid'] for g in gpus}
active=[v for v in csv.reader(io.StringIO(apps)) if v and v[0].strip() in selected]
assert len(gpus)==2,'Selected device telemetry missing'
idle=all(g['memory_used_mib']==0 and g['utilization_percent']==0 for g in gpus) and not active
print(json.dumps({'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'worker_jobs':terminal,'analysis_jobs':analysis,'earlier_result_sha256':hashes,'selected_gpus':gpus,'selected_gpu_compute_apps':active,'selected_gpus_idle_at_check':idle,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'git_status':subprocess.check_output(['git','status','--short'],cwd=r,text=True)}))
'''
    code=code.replace('REMOTE',repr(REMOTE)).replace('OLD',repr(OLD))
    response=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx','python3 -B -'],
                            input=code,text=True,capture_output=True,check=True,timeout=50)
    report=json.loads(response.stdout)
    follower=json.loads((ROOT/'outputs/jobs/coffee-plan-follow-20261109-01/result.json').read_text())
    if follower['state']!='succeeded':raise ValueError('Local follower is not terminal-successful')
    if report['source_commit']!=completed['source_commit'] or report['git_status']:
        raise ValueError('Remote source changed during collection')
    report.update(local_follower=follower,completed_comparison_sha256=sha256_file(final))
    path=ROOT/'diagnostics/coffee_plan_comparison_2026-11-09/evidence/terminal-status.json'
    publish(path,report)
    print(json.dumps({'evidence':str(path),'worker_jobs':len(report['worker_jobs']),'selected_gpus':report['selected_gpus'],'earlier_banks_unchanged':True}))


if __name__=='__main__':main()
