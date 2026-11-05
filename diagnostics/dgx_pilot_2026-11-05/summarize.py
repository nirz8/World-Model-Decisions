"""Small evidence summary; preserves invalid/unknown outcomes and pilot scope."""
import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = json.loads((args.run / 'result.json').read_text())
    audit = json.loads((args.run / 'audit.json').read_text())
    started = json.loads((args.run / 'run.json').read_text())
    assert result['candidate_origin'] == audit['candidate_origin'] == started['candidate_origin_before_competence_outcomes']
    competence = [{key: row.get(key) for key in ['environment_seed', 'sim_job', 'success', 'completed', 'actions', 'initial_check']}
                  for row in result['competence']]
    branches = [{key: row.get(key) for key in ['candidate_seed', 'repeat', 'sim_job', 'initial_check', 'valid_start',
                                               'success', 'completed', 'actions', 'nominal32_image_available']}
                for row in result['branches']]
    timings = {}
    for phase, rows in result['model_calls'].items():
        values = [row['seconds'] for row in rows]
        timings[phase] = {'queries': len(rows), 'generation_seconds_mean': statistics.mean(values),
                          'generation_seconds_median': statistics.median(values),
                          'generation_seconds_min': min(values), 'generation_seconds_max': max(values),
                          'torch_peak_allocated_bytes': max(row['peak_allocated_bytes'] for row in rows)}
    summary = {
        'scope': 'Fixed-task development pilot; no population success-rate, E1, native-equivalence or method claim',
        'status': result['status'], 'error': result.get('error'),
        'protocol_sha256': started['protocol_sha256'], 'execution_source_commit': started['source_commit'],
        'source_files': {name: sha256_file(args.run / name) for name in ['audit.json', 'run.json', 'result.json']},
        'audit': [{'environment_seed': row['environment_seed'], 'eligible': row['eligible'], 'checks': row['checks']}
                  for row in audit['rows']],
        'candidate_origin_fixed_before_outcomes': result['candidate_origin'],
        'competence': competence, 'branches': branches,
        'branch_status': result.get('branch_status', 'not reached'),
        'held_out_repeat': result.get('held_out_repeat', {'resolved': False}),
        'resumed_competence_from': result.get('resumed_competence_from'),
        'metadata_repair_prediction_controls': result.get('metadata_repair_prediction_controls'),
        'timings': timings, 'coordinator_seconds': result['seconds'],
        'native_equivalence_qualified': False, 'research_collection_qualified': False,
        'strict_image_criterion_relaxed': False,
        'limitations': ['three development starts in one task/layout; no held-out task population',
                        'two repeats at one eligible origin do not estimate expected candidate utility',
                        'native TE comparison remains unexecuted',
                        'shared task evaluator and direct outcome-prediction baseline are not fitted',
                        'arbitrary snapshot restoration remains unsupported'],
    }
    publish(args.output, summary)
    print(json.dumps({'status': summary['status'], 'competence': competence,
                      'branches': branches, 'held_out_repeat': summary['held_out_repeat']}))


if __name__ == '__main__':
    main()
