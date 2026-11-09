"""Bounded CPU-only audit/export, after the48-branch coordinator finishes."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from wmd.coffee_plan_evidence import export


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id',required=True);p.add_argument('--coordinator-job',required=True)
    a=p.parse_args()
    if ROOT!=Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid()!=1005:
        raise RuntimeError('Declared DGX RAID account required')
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[-1:])
    print(json.dumps(export(ROOT,a.run_id,a.coordinator_job)))


if __name__=='__main__':main()
