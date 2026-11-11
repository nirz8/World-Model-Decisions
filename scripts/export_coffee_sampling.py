import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.coffee_sampling_evidence import export
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[-1:])
print(json.dumps(export(ROOT,'coffee-sampling-20261111-01')))
