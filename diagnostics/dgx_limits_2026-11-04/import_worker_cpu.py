"""CPU import boundary only; full config imports eagerly require CUDA upstream."""
import json,time
from pathlib import Path
import torch,cv2
start=time.monotonic()
assert not torch.cuda.is_available(),'This check must not expose a GPU'
from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import PolicyEvalConfig,prepare_observation
from cosmos_policy._src.predict2.utils.model_loader import load_model_from_checkpoint
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import read_candidate
report={'cpu_imports_passed':True,'gpu_visible':False,'torch':torch.__version__,'opencv':cv2.__version__,'seconds':time.monotonic()-start,'full_config_resolution':'not tested here; upstream unused UMT5 class default calls current_device at import'}
Path('/outputs/cpu-import.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
