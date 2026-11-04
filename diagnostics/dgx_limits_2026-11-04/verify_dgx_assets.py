"""Rehash staged immutable assets; no GPUs or deserialization."""
from pathlib import Path
import json,os,sys,time
ROOT=Path(__file__).resolve().parents[2];assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2]);sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import verify_model_assets
from wmd.kitchen_assets import verify_prepared
start=time.monotonic();report={'model_files':verify_model_assets(ROOT/'models',ROOT/'configs/assets.lock.json')}
report['kitchen']=verify_prepared(ROOT/'data/robocasa/prepared',json.loads((ROOT/'configs/robocasa-assets.lock.json').read_text()))
report['seconds']=time.monotonic()-start
out=ROOT/'outputs/dgx_limits_2026-11-04/assets-verified.json'
with out.open('x') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
