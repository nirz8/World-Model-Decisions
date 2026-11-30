"""Use the freed simulator device for held-out forecasts while development runs independently."""
from pathlib import Path
import os
import subprocess
import sys

base=Path(__file__).resolve().parent
assert (base.parent/"cabinet_latebank_2026-11-29/wave1.status").read_text().strip()=="0"
env=dict(os.environ,WMD_VISION_GPU="1")
for path,args in (("prepare_wave.py",["late-qualification-current"]),
                  ("model_launch.py",["predict","late-qualification-current","1","0","1"])):
    subprocess.run([sys.executable,"-Bu",str(base/path),*args],check=True,env=env)
