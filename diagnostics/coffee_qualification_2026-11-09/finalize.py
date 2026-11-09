"""Read-only local actual-trajectory inspection, after independent collection audit."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.coffee_evidence import audit_arrays, lines, read
from wmd.observation_bundle import IMAGES, read_bundle
from wmd.pilot_exchange import publish


def main():
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from PIL import Image, ImageDraw
    run_id = 'coffee-01'
    source = ROOT / 'outputs/coffee_followup_2026-11-09' / run_id
    if read(source / 'result.json')['status'] != 'completed_audit_and_analysis':
        raise ValueError('Collection and independent audit must finish before inspection')
    mirror = source / 'mirror'
    analysis = audit_arrays(mirror, run_id)
    if analysis != read(source / 'analysis.json'):
        raise ValueError('Saved independent analysis no longer recomputes exactly')
    run = mirror / run_id
    result = read(run / 'result.json')
    output = ROOT / 'outputs/coffee_final_2026-11-09' / run_id
    output.mkdir(parents=True, exist_ok=False)
    fig, axes = plt.subplots(4, 2, figsize=(14, 14))
    inspections = []
    for row, ax in zip(result['episodes'], axes.flat):
        seed = row['environment_seed']
        base = mirror / 'artifacts' / row['sim_job']
        episode = read(base / 'episode.json')
        task = lines(base / 'task-trace.jsonl')
        legal = [(0, f'e{seed}-obs0000')] + [(c['total_actions'], c['observation']) for c in episode['chunks']]
        count = np.array([t['episode_action_index'] for t in task])
        target = np.array([t['target_xy_distance'] for t in task]) * 100
        height = (np.array([t['object_position'][2] for t in task]) - task[0]['object_position'][2]) * 100
        contact = np.array([t['both_finger_contact_proxy'] for t in task])
        ax.plot(count, target, label='Mug to dispenser, XY cm', color='#1754a6')
        ax.plot(count, height, label='Mug height above start, cm', color='#b65b00')
        ax.axhline(4, color='#1754a6', linestyle=':', alpha=.5)
        ax.fill_between(count, 0, 1, where=contact, transform=ax.get_xaxis_transform(), color='green', alpha=.12,
                        label='Both fingerpad groups touch mug')
        ax.set_title(f'{seed}, scene {row["layout"]}/{row["style"]}: ' + ('success' if row['success'] else 'failure'))
        ax.set_xlabel('Executed policy commands (20 Hz)'); ax.set_ylabel('cm'); ax.grid(alpha=.2)
        ax.legend(fontsize=7)
        first_contact = next((t['episode_action_index'] for t in task if t['both_finger_contact_proxy']), None)
        first_place = next((t['episode_action_index'] for t in task if t['target_xy_distance'] < .04 and t['target_abs_z_distance'] < .10), None)
        peak = int(np.argmax(height))
        wanted = [0, first_contact, peak, first_place, row['actions']]
        chosen = {min(range(len(legal)), key=lambda i: abs(legal[i][0]-t)) for t in wanted if t is not None}
        for i in np.linspace(0, len(legal)-1, 6).round().astype(int):
            if len(chosen) >= 6:
                break
            chosen.add(int(i))
        chosen = sorted(chosen)
        strip = Image.new('RGB', (224*len(chosen), 224*3+70), 'white')
        draw = ImageDraw.Draw(strip)
        draw.text((8, 6), f'Actual episode {seed}, scene {row["layout"]}/{row["style"]}, ' +
                  ('native success' if row['success'] else 'no native success by600'), fill='black')
        draw.text((8, 23), 'Left / right / wrist. Event-nearest saved boundaries; analyst inspection, not blind ratings.', fill='black')
        frames, selected = [], []
        for index, (boundary, name) in enumerate(legal):
            obs, _ = read_bundle(run / 'observations' / name)
            frame = Image.new('RGB', (672, 260), 'white')
            text = ImageDraw.Draw(frame)
            text.text((8, 5), f'Actual episode {seed}, command {boundary}/{row["actions"]}', fill='black')
            text.text((8, 20), 'Three legal camera views; 16-command feedback. No prediction/error rating.', fill='black')
            for camera, key in enumerate(IMAGES):
                im = Image.fromarray(np.flipud(obs[key]))
                frame.paste(im, (224*camera, 36))
                if index in chosen:
                    column = chosen.index(index)
                    strip.paste(im, (224*column, 70+224*camera))
            frames.append(frame)
            if index in chosen:
                column = chosen.index(index)
                draw.text((224*column+5, 50), f'Command {boundary}', fill='black')
                selected.append({'command': boundary, 'observation': name})
        strip.save(output / f'e{seed}-actual.png')
        frames[0].save(output / f'e{seed}-actual.gif', save_all=True, append_images=frames[1:], duration=220, loop=0)
        inspections.append({'environment_seed': seed, 'actual_filmstrip': f'e{seed}-actual.png',
                            'actual_animation': f'e{seed}-actual.gif', 'selected_boundaries': selected,
                            'first_contact_proxy_command': first_contact, 'first_placement_tolerance_command': first_place,
                            'peak_height_command': peak,
                            'predicted32_is_not_a_matched16_feedback_future': True})
    fig.suptitle('Actual mug task traces, all eight fixed development episodes\nNative success also requires Z tolerance and hand withdrawal; contact shading is a proxy')
    fig.tight_layout(rect=[0, 0, 1, .96]); fig.savefig(output / 'task-traces.png', dpi=150); plt.close(fig)
    terminal = read(source / 'coordinator-terminal.json')
    evidence = {'status': 'completed', 'run_id': run_id, 'analysis': analysis,
                'coordinator_terminal': terminal, 'export': read(source / 'export.json'),
                'result_sha256': sha256_file(run / 'result.json'),
                'inspection_artifacts': inspections,
                'actual_futures_under_replanning_are_not_nominal32_matches': True,
                'human_blind_ratings': 0, 'automated_visual_judge_ratings': 0}
    publish(output / 'completed-qualification.json', evidence)
    print(json.dumps({'output': str(output), 'summary': analysis['summary']}))


if __name__ == '__main__':
    main()
