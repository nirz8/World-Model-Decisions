"""Derive a corrected manifest without changing/replacing historical audit data."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.core import digest
from wmd.pilot_exchange import publish
from wmd.pilot_rules import require_observation_origin


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--seed', type=int, choices=[195, 196, 197], required=True)
    p.add_argument('--destination', type=Path, required=True)
    args = p.parse_args()
    executed = json.loads((args.audit / 'kitchen.json').read_text())
    assert executed['seed'] == args.seed and executed['completed']
    source = args.audit / 'legal-model-input'
    original = json.loads((source / 'manifest.json').read_text())
    assert original['sha256'] == sha256_file(source / 'observation.npz')
    assert digest({k: v for k, v in original.items() if k != 'digest'}) == original['digest']
    assert original['provenance']['seed'] == 195, 'Only the diagnosed historical hard-coded label is repaired'
    corrected = json.loads(json.dumps(original))
    corrected['provenance']['seed'] = args.seed
    corrected['digest'] = digest({k: v for k, v in corrected.items() if k != 'digest'})
    require_observation_origin(corrected, args.seed)
    args.destination.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source / 'observation.npz', args.destination / 'observation.npz')
    assert sha256_file(args.destination / 'observation.npz') == original['sha256']
    publish(args.destination / 'manifest.json', corrected)
    report = {'scope': 'Metadata-only derivation; historical run files unchanged',
              'executed_environment_seed': args.seed, 'historical_bundle_seed': original['provenance']['seed'],
              'source_audit': args.audit.name, 'source_kitchen_sha256': sha256_file(args.audit / 'kitchen.json'),
              'original_manifest_digest': original['digest'], 'corrected_manifest_digest': corrected['digest'],
              'observation_npz_sha256_before_and_after': original['sha256'],
              'arrays_instruction_and_preprocessing_unchanged': True,
              'required_control': 'regenerate195/196; candidate payload SHA and value must match old proposals exactly before replay'}
    publish(args.destination.parent / 'metadata-repair.json', report)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
