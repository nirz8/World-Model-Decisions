"""Paired outcomes, input sensitivity and optional common-judge comparison."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.candidate_bundle import read_candidate
from wmd.observation_bundle import IMAGES, read_bundle
from wmd.comparison import choose, paired_interval, summarize_origin
from wmd.pilot_exchange import publish
from wmd.pilot_rules import max_numeric_difference


def candidate(run, record):
    return read_candidate(run / 'candidates' / record['candidate'], record['manifest']['input_digest'])


def sensitivity(run, origin, candidates):
    import numpy as np
    if not origin['sensitivity_proposals']:
        return {'available': False}
    values, other, deltas = {}, {}, {}
    for seed in candidates:
        a, am = candidate(run, origin['proposals'][str(seed)])
        b, bm = candidate(run, origin['sensitivity_proposals'][str(seed)])
        values[seed], other[seed] = am['value'], bm['value']
        deltas[seed] = {'action_max_abs_per_coordinate': np.abs(a['actions'] - b['actions']).max(axis=0).tolist(),
                        'value_abs_difference': abs(am['value'] - bm['value']),
                        'future_rgb_mae': {k: float(np.abs(a[k].astype(float) - b[k].astype(float)).mean())
                                           for k in a if k != 'actions'}}
    first, second = choose(values, candidates), choose(other, candidates)
    return {'available': True, 'anchor_selected': first, 'reconstructed_input_selected': second,
            'selection_changed': first != second, 'per_candidate': deltas,
            'input': origin['sensitivity_input']}


def review_scores(key, response):
    if (set(response) != {'schema_version', 'pack_sha256', 'judge_id', 'answers'} or
            response['schema_version'] != 'wmd.visual-review.v1' or response['pack_sha256'] != key['pack_sha256'] or
            not isinstance(response['judge_id'], str) or not response['judge_id'].strip() or
            set(response['answers']) != set(key['items'])):
        raise ValueError('Review identity/complete item inventory mismatch')
    lookup = {}
    for identity, answer in response['answers'].items():
        if (set(answer) != {'score', 'abstain', 'reason'} or type(answer['abstain']) is not bool or
                not isinstance(answer['reason'], str) or len(answer['reason']) > 600 or
                not (answer['score'] is None or type(answer['score']) is int and 0 <= answer['score'] <= 4) or
                answer['abstain'] and answer['score'] is not None):
            raise ValueError('Invalid visual judgment')
        item = key['items'][identity]
        address = (item['origin'], item['candidate_seed'], item['source'], item['continuation_seed'])
        if address in lookup:
            raise ValueError('Duplicate paired evidence identity')
        lookup[address] = answer['score']
    return lookup


def visual_choices(origin, summary, scores, candidates, streams):
    result = {}
    for source in ['predicted', 'actual']:
        counts = [None] if source == 'predicted' else streams
        available = all(scores.get((origin, c, source, s)) is not None for c in candidates for s in counts)
        row = {'complete_judgments': available}
        if available and summary['complete_primary_panel']:
            means = {c: sum(scores[origin, c, source, s] for s in counts) / len(counts) for c in candidates}
            selected = choose(means, candidates)
            row.update(scores=means, selected_candidate=selected, selected_outcome_mean=summary['candidate_means'][selected])
        result[source] = row
    return result


def analyze(runs, artifacts=None, reviews=()):
    import numpy as np
    report = {'scope': 'exploratory fixed DGX reference variant; not native equivalence or broad efficacy',
              'origins': {}, 'native_equivalence_qualified': False, 'visual_review_complete': False}
    protocol_hash = None
    all_scores = {}
    reviewed_protocols = set()
    completed_review_items = set()
    judge_ids = set()
    completed_blocks = set()
    required_review_items = set()
    for key_path, response_path in reviews:
        key = json.loads(Path(key_path).read_text())
        reviewed_protocols.add(key['protocol_sha256'])
        response = json.loads(Path(response_path).read_text())
        scores = review_scores(key, response)
        judge_ids.add(response['judge_id'])
        for identity, item in key['items'].items():
            entry = response['answers'][identity]
            if entry['score'] is not None or entry['abstain']:
                completed_review_items.add((item['origin'], item['candidate_seed'], item['source'], item['continuation_seed']))
        if all_scores.keys() & scores.keys():
            raise ValueError('Duplicate judge evidence; specify separate analyses for separate judges')
        all_scores.update(scores)
    for run in runs:
        specification = json.loads((run / 'run.json').read_text())
        protocol = specification['protocol']
        if protocol_hash is not None and protocol_hash != specification['protocol_sha256']:
            raise ValueError('Cannot combine different protocols')
        protocol_hash = specification['protocol_sha256']
        result = json.loads((run / 'result.json').read_text())
        if result['status'] == 'completed':
            completed_blocks.add(result['block'])
        for identity, origin in result['origins'].items():
            if identity in report['origins']:
                raise ValueError('An origin cannot be counted twice across attempts')
            seeds = protocol['candidate_seeds']
            streams = protocol['continuation_seeds']
            rows = [r for r in result['branches'] if str(r['origin']) == identity]
            required_review_items.update((int(identity), c, 'predicted', None) for c in seeds if str(c) in origin['proposals'])
            required_review_items.update((r['origin'], r['candidate_seed'], 'actual', r['continuation_seed'])
                                         for r in rows if not r['technical_duplicate'] and r['valid_start'] and r['nominal32_image_available'])
            values = {s: origin['proposals'][str(s)]['manifest']['value'] for s in seeds} if origin['proposals'] else {}
            summary = summarize_origin(rows, seeds, streams, values)
            summary.update(split='development' if int(identity) in protocol['development_seeds'] else 'held_out',
                           sensitivity=sensitivity(run, origin, seeds),
                           known_branches=len(rows), invalid_starts=sum(not r['valid_start'] for r in rows),
                           nominal32_available=sum(r['nominal32_image_available'] for r in rows))
            summary['visual_judge'] = visual_choices(int(identity), summary, all_scores, seeds, streams)
            duplicates = []
            for technical in [r for r in rows if r['technical_duplicate']]:
                original = next((r for r in rows if not r['technical_duplicate'] and
                                 r['candidate_seed'] == technical['candidate_seed'] and
                                 r['continuation_seed'] == technical['continuation_seed']), None)
                if not original:
                    continue
                item = {'candidate_seed': technical['candidate_seed'], 'outcomes': [original['success'], technical['success']],
                        'action_counts': [original.get('actions'), technical.get('actions')],
                        'boundary32_physics_max_abs': None}
                if original['nominal32_image_available'] and technical['nominal32_image_available']:
                    left, _ = read_bundle(run / 'observations' / original['nominal_receipt']['observation'])
                    right, _ = read_bundle(run / 'observations' / technical['nominal_receipt']['observation'])
                    item['boundary32_rgb_max_abs'] = {k: int(np.abs(left[k].astype(np.int16) - right[k].astype(np.int16)).max()) for k in IMAGES}
                    if artifacts:
                        paths = [artifacts / r['sim_job'] / 'boundary32/initial-physics.json' for r in (original, technical)]
                        if all(p.is_file() for p in paths):
                            delta = max_numeric_difference(*(json.loads(p.read_text()) for p in paths))
                            item['boundary32_physics_max_abs'] = delta
                duplicates.append(item)
            summary['technical_duplicates'] = duplicates
            report['origins'][identity] = summary
    report['protocol_sha256'] = protocol_hash
    if reviewed_protocols - {protocol_hash} or all_scores.keys() - required_review_items:
        raise ValueError('Judgments include evidence from a different protocol or run')
    report['expected_origins'] = protocol['environment_seeds']
    report['missing_origins'] = [s for s in protocol['environment_seeds'] if str(s) not in report['origins']]
    report['paired_intervals'] = {}
    for split in ['development', 'held_out']:
        complete = [r for r in report['origins'].values() if r['split'] == split and r['complete_primary_panel']]
        report['paired_intervals'][split] = {
            'native_minus_uniform': paired_interval([r['native_mean'] - r['uniform_mean'] for r in complete], protocol['bootstrap_seed']),
            'native_minus_first': paired_interval([r['native_mean'] - r['first_mean'] for r in complete], protocol['bootstrap_seed'])}
        common = [r for r in complete if all('selected_outcome_mean' in a for a in r['visual_judge'].values())]
        report['paired_intervals'][split]['actual_visual_minus_predicted_visual'] = paired_interval(
            [r['visual_judge']['actual']['selected_outcome_mean'] - r['visual_judge']['predicted']['selected_outcome_mean'] for r in common],
            protocol['bootstrap_seed'])
    report['required_visual_items'] = len(required_review_items)
    report['returned_visual_items'] = len(all_scores)
    report['answered_or_explicitly_abstained_visual_items'] = len(completed_review_items)
    report['judge_ids'] = sorted(judge_ids)
    report['visual_review_complete'] = bool(required_review_items) and required_review_items == completed_review_items
    report['milestone_complete'] = (not report['missing_origins'] and completed_blocks == set(range(4)) and report['visual_review_complete'])
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs', type=Path, nargs='+', required=True)
    p.add_argument('--artifacts', type=Path)
    p.add_argument('--review', nargs=2, action='append', default=[], metavar=('PRIVATE_KEY', 'RESPONSE'))
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    report = analyze(args.runs, args.artifacts, args.review)
    publish(args.output, report)
    print(json.dumps({'origins': list(report['origins']), 'missing_origins': report['missing_origins'],
                      'visual_review_complete': report['visual_review_complete'], 'milestone_complete': report['milestone_complete']}))


if __name__ == '__main__':
    main()
