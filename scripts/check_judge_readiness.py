"""Fail closed unless a judge is qualified for the requested scientific scope."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from wmd.judge_qualification import require_readiness

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--record',type=Path,required=True)
p.add_argument('--scope',required=True)
a=p.parse_args()
try:
    require_readiness(json.loads(a.record.read_text()),a.scope)
except (ValueError,OSError) as exc:
    print(json.dumps({'allowed':False,'reason':str(exc)}));sys.exit(1)
print(json.dumps({'allowed':True,'scope':a.scope}))
