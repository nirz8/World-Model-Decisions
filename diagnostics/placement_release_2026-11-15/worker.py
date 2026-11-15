"""One prospective changed-release-gate trial; all carry/withdraw logic reused."""
import importlib.util
from pathlib import Path
from wmd.placement_release import ReleaseController, require_protocol

spec=importlib.util.spec_from_file_location('frozen_placement_worker',Path(__file__).resolve().parents[2]/'diagnostics/placement_repair_2026-11-15/worker.py')
worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)


worker.Controller=ReleaseController;worker.require_protocol=require_protocol
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--origin',type=int,choices=(218,219,220,221),required=True)
    p.add_argument('--plan',choices=('body_target','handle_target'),required=True);p.add_argument('--repeat',type=int,choices=(0,1),required=True)
    a=p.parse_args();assert not a.repeat or (a.origin,a.plan)==(218,'body_target');worker.run(a.origin,a.plan,a.repeat)
