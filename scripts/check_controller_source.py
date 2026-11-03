"""Compare the owned constructor's arm config to pinned upstream data, without globals."""
import io
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from wmd.adapters.robocasa import ARM_CONFIG


class DataOnly(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError("Class/global construction is forbidden")


source = ROOT/"external/cosmos-policy/cosmos_policy/experiments/robot/robocasa/robocasa_controller_configs.pkl"
config = DataOnly(io.BytesIO(source.read_bytes())).load()
if config != ARM_CONFIG:
    raise SystemExit("Adapter arm config differs from pinned official controller data")
print("Adapter arm config exactly matches pinned official data-only pickle")
