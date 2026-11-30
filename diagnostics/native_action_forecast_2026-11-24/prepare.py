"""Verify the observed transition and export only the inputs available before it."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import read_candidate

ARCHIVE = ROOT / 'outputs/grasp_approaches_2026-11-12/mirror'
OUT = ROOT / 'outputs/native_action_forecast_2026-11-24'
HERE = Path(__file__).resolve().parent
START = ARCHIVE / 'source-input/observations/e218-prefix-obs0096'
END = ARCHIVE / 'grasp-01/observations/e218-base-r0-obs0128'
CANONICAL = ARCHIVE / 'preprocess/input/canonical/e218-base.npz'
CANDIDATE = ARCHIVE / 'source-input/candidates/e218-plan5'
SOURCE = ARCHIVE / 'prepare-e218/source.npz'
REPLAY = ARCHIVE / 'grasp-01/e218-control'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text())

def prepare():
    current, start = read_bundle(START)
    actual, end = read_bundle(END)
    candidate, cm = read_candidate(CANDIDATE, start['digest'])
    executed, em = read_candidate(ARCHIVE / 'grasp-01/candidates/e218-base', start['digest'])
    request = read(REPLAY / 'sim-control/e218-base-r0/000001.json')
    receipt = read(REPLAY / 'sim-replies/e218-base-r0/000001.json')
    assert request['current_input_digest'] == request['candidate_input_digest'] == start['digest']
    assert receipt['steps_executed'] == len(receipt['steps']) == 32 and receipt['total_actions'] == 128
    assert [s['episode_action_index'] for s in receipt['steps']] in [list(range(96,128)),list(range(97,129))]
    assert receipt['candidate_digest'] == em['digest'] and receipt['observation_manifest'] == end
    for commands in (executed['actions'], [s['actual_action'][:7] for s in receipt['steps']]):
        np.testing.assert_array_equal(commands, candidate['actions'])
    assert sha(SOURCE) == read(ARCHIVE / 'prepare-e218/completed.json')['source']['sha256']
    dest = OUT / 'input'
    dest.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(START/'observation.npz',dest/'initial.npz')
    np.save(dest/'commands.npy',candidate['actions'])
    (dest/'instruction.txt').write_text(start['instruction'])
    with np.load(SOURCE) as z:
        base_hash = hashlib.sha256(z['base'].tobytes()).hexdigest()
    pin = dict(joint_latent=base_hash, cameras={k:hashlib.sha256(candidate[k].tobytes()).hexdigest()
               for k in candidate if k!='actions'})
    (dest/'replay-check.json').write_text(json.dumps(pin,indent=2)+'\n')
    movement=(actual['robot0_eef_pos']-current['robot0_eef_pos'])*1000
    (HERE/'provenance.json').write_text(json.dumps(dict(initial=start['digest'],endpoint=end['digest'],
        original_candidate=cm['digest'],executed_candidate=em['digest'],matched_commands=32,actual_displacement_mm=movement.tolist(),
        command_log_sha256=sha(REPLAY/'sim-replies/e218-base-r0/000001.json'),canonical_sha256=sha(CANONICAL),
        legal_input_files={p.name:sha(p) for p in sorted(dest.iterdir())}),indent=2)+'\n')

if __name__=='__main__':
    prepare()
