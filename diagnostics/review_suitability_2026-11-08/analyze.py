"""Read-only accounting of the completed bank and the rejected snapshot review."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate
from wmd.observation_bundle import IMAGES, read_bundle
from wmd.pilot_exchange import publish


def audit(mirror):
    branches, origins, source_files = [], {}, {}
    initial_rgb, initial_proprio = [], []
    replay_differences = []
    for block in range(4):
        run = mirror / f'b{block}-01'
        result = json.loads((run / 'result.json').read_text())
        specification = json.loads((run / 'run.json').read_text())
        assert result['status'] == 'completed' and result['block'] == block
        source_files[str(block)] = {'run_sha256': sha256_file(run / 'run.json'),
                                    'result_sha256': sha256_file(run / 'result.json'),
                                    'terminal_audit_sha256': sha256_file(mirror / f'audits/block{block}.json'),
                                    'protocol_sha256': specification['protocol_sha256']}
        branches.extend(result['branches'])
        for identity, origin in result['origins'].items():
            assert identity not in origins
            obs, manifest = read_bundle(run / 'observations' / origin['anchor']['observation'])
            initial_rgb.append(hashlib.sha256(b''.join(obs[k].tobytes() for k in IMAGES)).hexdigest())
            initial_proprio.append(np.concatenate([obs[k] for k in ['robot0_gripper_qpos', 'robot0_eef_pos', 'robot0_eef_quat']]))
            rows = [r for r in result['branches'] if str(r['origin']) == identity and not r['technical_duplicate']]
            success_by_candidate = {}
            for seed in (195, 196, 197):
                proposal = origin['proposals'][str(seed)]
                read_candidate(run / 'candidates' / proposal['candidate'], manifest['digest'])
                repeats = [r for r in rows if r['candidate_seed'] == seed]
                assert len(repeats) == 3 and all(r['valid_start'] and r['completed'] for r in repeats)
                success_by_candidate[str(seed)] = [r['success'] for r in repeats]
                actual = [read_bundle(run / 'observations' / r['nominal_receipt']['observation'])[0] for r in repeats]
                replay_differences.append({'origin': int(identity), 'candidate_seed': seed,
                                           'maximum_rgb_level_difference_across_primary_repeats': max(
                                               int(np.abs(actual[0][k].astype(np.int16) - other[k].astype(np.int16)).max())
                                               for other in actual[1:] for k in IMAGES)})
            origins[identity] = {'candidate_outcomes': success_by_candidate,
                                 'observed_binary_success_selection_headroom': len({r['success'] for r in rows}) > 1}
    primary = [r for r in branches if not r['technical_duplicate']]
    technical = [r for r in branches if r['technical_duplicate']]
    assert len(branches) == 78 and len(primary) == 72 and len(technical) == 6 and len(origins) == 8
    assert all(r['valid_start'] and r['completed'] and r['nominal32_image_available'] for r in branches)
    assert all(type(r['success']) is bool for r in branches)
    counts = [r['actions'] for r in branches]
    proprio = np.stack(initial_proprio)
    return {'scope': 'completed fixed DGX reference bank; post-hoc suitability audit, not a new experiment',
            'collection_completed': True, 'primary_trials': len(primary), 'technical_duplicates': len(technical),
            'successful_primary_trials': sum(r['success'] for r in primary),
            'successful_technical_duplicates': sum(r['success'] for r in technical),
            'invalid_or_unknown_trials': sum(not r['valid_start'] or not r['completed'] for r in branches),
            'origins': origins, 'review_cards': {'predicted': 24, 'actual': 72, 'total': 96},
            'nominal_snapshot_seconds': 32 / 20,
            'recorded_task_completion_actions_range': [min(counts), max(counts)],
            'recorded_task_completion_seconds_range': [min(counts) / 20, max(counts) / 20],
            'all_task_completions_after_reviewed_snapshot': all(n > 32 for n in counts),
            'actual_cards_are_three_replays_of_each_of_24_frozen_first_prefixes': True,
            'replay_rgb_differences': replay_differences,
            'initial_rgb_unique_byte_sets': len(set(initial_rgb)),
            'initial_proprio_range_by_coordinate': np.ptp(proprio, axis=0).tolist(),
            'qualitative_user_feedback': 'User cannot locate the button or assess eventual success from these similar stills.',
            'feedback_is_not_96_per_item_abstentions': True,
            'current_human_success_rating_task': 'retired_as_unsuitable',
            'visual_information_absence_proven': False,
            'world_model_or_scorer_failure_established': False,
            'native_equivalence_qualified': False,
            'milestone_attribution_complete': False,
            'source_files': source_files}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mirror', type=Path, default=ROOT / 'outputs/comparison_followup_2026-11-05/collection-01/mirror')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    report = audit(args.mirror)
    publish(args.output, report)
    print(json.dumps({k: report[k] for k in ['primary_trials', 'technical_duplicates', 'successful_primary_trials',
                                           'successful_technical_duplicates', 'recorded_task_completion_seconds_range',
                                           'current_human_success_rating_task']}))


if __name__ == '__main__':
    main()
