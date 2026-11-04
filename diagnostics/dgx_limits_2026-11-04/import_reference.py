"""Import and resolve the exact declared model configuration; no weight load."""
import json,os,time
from pathlib import Path
start=time.monotonic()
from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import PolicyEvalConfig
from cosmos_policy._src.predict2.utils.model_loader import load_model_from_checkpoint
from cosmos_policy.config.config import make_config
from cosmos_policy._src.imaginaire.utils.config_helper import override
cfg=override(make_config(),['--','experiment=cosmos_predict2_2b_480p_robocasa_50_demos_per_task__inference','model.config.net.atten_backend=torch','model.config.precision='+os.environ['WMD_REFERENCE_DTYPE']])
result={'imports_passed':True,'precision':cfg.model.config.precision,'attention':cfg.model.config.net.atten_backend,'model_target':str(cfg.model._target_),'network_target':str(cfg.model.config.net._target_),'seconds':time.monotonic()-start}
Path('/outputs/reference-import.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
