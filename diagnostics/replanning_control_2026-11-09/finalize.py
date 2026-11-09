"""Summarize already collected control evidence; no model/simulator execution."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish


def read(path):
    return json.loads(path.read_text())


def check_images(mirror, result):
    import numpy as np
    from wmd.observation_bundle import IMAGES, KEYS, read_bundle
    run = mirror / 'replan-01'
    checked = 0
    for row in result['branches']:
        origin = result['origins'][str(row['origin'])]
        initial = f'e{row["origin"]}-{row["arm"]}-r{row["repeat"]}-obs0000'
        pairs = [(origin['initial']['observation'], initial, row['reset_check']['image_comparison'])]
        if 'image_comparison' in row['decision_check']:
            pairs.append((origin['anchor']['observation'], row['decision_observation'], row['decision_check']['image_comparison']))
        for ref, current, recorded in pairs:
            left, _ = read_bundle(run / 'observations' / ref)
            right, _ = read_bundle(run / 'observations' / current)
            delta = [np.abs(left[k].astype(np.int16) - right[k].astype(np.int16)) for k in IMAGES]
            actual = {'max_abs': max(int(d.max()) for d in delta), 'changed_channels': sum(int(np.count_nonzero(d)) for d in delta),
                      'proprio_exact': all(np.array_equal(left[k], right[k]) for k in KEYS if k not in IMAGES),
                      'views_distinct': all(not np.array_equal(right[a], right[b]) for i, a in enumerate(IMAGES) for b in IMAGES[i+1:])}
            if recorded != actual:
                raise ValueError('Independent reconstruction image/proprio check differs')
            checked += 1
    return checked


def plot(mirror, result, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=True)
    for axis, origin in zip(axes.flat, [206, 207, 208, 209]):
        axis.axvspan(0, .8, color='#f3f4f6')
        for arm, color, name in [('old_tail', '#157f75', 'Finish old plan'), ('fresh_plan', '#b65028', 'Fresh plan,16 commands')]:
            group = [r for r in result['branches'] if r['origin'] == origin and r['arm'] == arm]
            for i, row in enumerate(group):
                path = mirror / 'artifacts' / row['sim_job'] / 'task-trace.jsonl'
                records = [json.loads(line) for line in path.read_text().splitlines()]
                later = [t for t in records if t['episode_action_index'] >= 240]
                axis.plot([(t['episode_action_index'] - 240) / 20 for t in later],
                          [t['gripper_stop_button_distance'] for t in later], color=color, alpha=.7,
                          linewidth=1.4, label=name if i == 0 else None)
                off = next((t for t in later if not t['microwave_on']), None)
                if off:
                    axis.plot((off['episode_action_index'] - 240) / 20, off['gripper_stop_button_distance'],
                              'o', color=color, markersize=4)
        axis.set_title(f'Start {origin}')
        axis.grid(alpha=.15)
        axis.set_xlim(0, 13)
        axis.set_ylim(bottom=0)
    axes[0, 0].legend(frameon=False, fontsize=9)
    fig.supxlabel('Seconds after saved decision (20 commands per second)')
    fig.supylabel('Gripper reference distance to STOP (metres)')
    fig.suptitle('Actual motion: each line is one continuation seed; dot = microwave switches off', fontsize=12)
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--figure', type=Path)
    args = p.parse_args()
    base = ROOT / 'outputs/replanning_followup_2026-11-09/replan-01'
    mirror = base / 'mirror'
    run = mirror / 'replan-01'
    result = read(run / 'result.json')
    audit = read(mirror / 'audits/replanning.json')
    arrays = read(base / 'analysis.json')
    if (read(base / 'result.json')['status'] != 'completed_audit_and_analysis' or not audit['audited'] or
            not arrays['independently_verified_arrays'] or arrays['summary'] != result['summary']):
        raise ValueError('Require completed independent audits')
    previous = read(ROOT / 'outputs/contact_followup_2026-11-08/contact-02/remote-terminal.json')['run']
    report = {'scope': 'post-hoc descriptive summary of prospectively frozen24-branch development control',
              'finalizer_sha256': sha256_file(Path(__file__)),
              'source_commit': audit['source_commit'], 'branches': 24, 'originating_starts': 4,
              'model_calls': audit['model_calls'], 'successful': audit['successful'], 'failed': audit['failed'],
              'unknown': audit['unknown'], 'array_commands_checked': arrays['commands_checked'],
              'full_episode_commands_checked': sum(r['actions'] for r in audit['branches']),
              'frozen_prefix_commands_checked': sum(r['trace']['prefix_commands_checked'] for r in audit['branches']),
              'worker_jobs_checked': audit['worker_jobs_checked'], 'origins': {},
              'independent_image_boundary_checks': check_images(mirror, result),
              'source_files': {str(f.relative_to(ROOT)): sha256_file(f) for f in
                               [base / 'analysis.json', run / 'result.json', mirror / 'audits/replanning.json']},
              'interpretation_limits': ['four inspected development starts, not24 independent states',
                  'historical32-step comparison is descriptive; paired16-step arms are primary',
                  'old/fresh predictions have different source/target timestamps; no shared-horizon scoring claim',
                  'simulator contact diagnostics are analyst-only, never model/scorer inputs']}
    for origin in [206, 207, 208, 209]:
        entry = {'arms': {}, 'historical_fresh32': {}}
        historical = [r for r in previous['branches'] if r['origin'] == origin and r['candidate_seed'] == 195]
        entry['historical_fresh32'] = {'successes': sum(r['success'] is True for r in historical), 'trials': len(historical)}
        for arm in ['old_tail', 'fresh_plan']:
            rows = [r for r in result['branches'] if r['origin'] == origin and r['arm'] == arm]
            tasks = []
            for row in rows:
                records = [json.loads(line) for line in (mirror / 'artifacts' / row['sim_job'] / 'task-trace.jsonl').read_text().splitlines()]
                first = lambda key, value: next((x['episode_action_index'] for x in records if x[key] == value), None)
                tasks.append({'continuation_seed': row['continuation_seed'], 'success': row['success'], 'actions': row['actions'],
                              'first_stop_contact': first('stop_contact', True), 'first_microwave_off': first('microwave_on', False),
                              'distance_at240': records[239]['gripper_stop_button_distance'] if len(records) >= 240 else None,
                              'distance_at256': records[255]['gripper_stop_button_distance'] if len(records) >= 256 else None,
                              'final_microwave_on': records[-1]['microwave_on']})
            entry['arms'][arm] = {'successes': sum(r['success'] is True for r in rows), 'trials': len(rows), 'traces': tasks}
        entry['old_minus_fresh'] = result['summary']['origins'][str(origin)]['old_minus_fresh']
        report['origins'][str(origin)] = entry
    if args.figure:
        args.figure.parent.mkdir(parents=True, exist_ok=True)
        if args.figure.exists():
            raise ValueError('Refuse to replace an existing figure')
        plot(mirror, result, args.figure)
    publish(args.output, report)
    print(json.dumps({k: report[k] for k in ['successful', 'failed', 'unknown', 'model_calls', 'array_commands_checked']}))


if __name__ == '__main__':
    main()
