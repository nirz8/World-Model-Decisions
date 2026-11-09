import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from wmd.candidate_bundle import CAMERAS, write_candidate
from wmd.coffee_evidence import verify_episodes
from wmd.coffee_qualification import CASES, INSTRUCTION, summarize, validate_trace
from wmd.observation_bundle import IMAGES, PROPRIO, write_bundle

ROOT = Path(__file__).resolve().parents[1]


class CoffeeEvidenceTests(unittest.TestCase):
    def test_independent_audit_rejects_consistently_corrupted_receipt_and_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = root / 'run'; run.mkdir()
            def save(path, value):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            obs = {k: np.zeros((224, 224, 3), np.uint8) for k in IMAGES}
            obs.update({k: np.zeros(shape, np.float64) for k, shape in PROPRIO.items()})
            hashes = {k: hashlib.sha256(v.tobytes()).hexdigest() for k, v in obs.items()}
            arrays = {'actions': np.arange(224, dtype=np.float32).reshape(32, 7),
                      **{k: np.zeros((224, 224, 3), np.uint8) for k in CAMERAS}}
            rows, calls, episodes = [], [], []
            for seed, layout, style in CASES:
                job = f'e{seed}'
                manifests = {}
                for count in [0, 2]:
                    manifests[count] = write_bundle(run / f'observations/e{seed}-{count}', obs, INSTRUCTION,
                        {'task': 'CoffeeSetupMug', 'seed': seed, 'layout': layout, 'style': style,
                         'boundary': 'initial' if count == 0 else 'after2', 'settling_steps': 10})
                m = write_candidate(run / f'candidates/e{seed}', arrays, manifests[0]['digest'], 195, .5, {})
                calls.append({'candidate': job, 'phase': job, 'observation': f'e{seed}-0', 'manifest': m})
                steps = [{'episode_action_index': i, 'step': 10+i, 'sim_time': 1+i/20,
                          'actual_action': arrays['actions'][i-1].tolist()+[0., 0., 0., 0., -1.],
                          'success': i == 2, 'done': False} for i in [1, 2]]
                task = [{'episode_action_index': i, 'native_success': i == 2, 'target_xy_distance': .02 if i == 2 else .2,
                         'target_abs_z_distance': .02, 'gripper_object_distance': .3,
                         'object_position': [0., 0., .9+i*.01], 'both_finger_contact_proxy': i == 1,
                         'coffee_machine_contact': i == 2} for i in range(3)]
                references = [{'episode_action_index': i, 'legal_hashes': hashes} for i in [0, 2]]
                chunk = {'candidate': job, 'candidate_digest': m['digest'], 'requested_steps': 16, 'steps_executed': 2,
                         'steps': steps, 'total_actions': 2, 'success': True, 'terminal': True,
                         'observation': f'e{seed}-2', 'observation_manifest': manifests[2], 'reference': references[1]}
                ep = {'environment_seed': seed, 'layout': layout, 'style': style, 'completed': True, 'success': True,
                      'actions_executed': 2, 'initial_time': 1., 'initial_step': 10, 'references': references, 'chunks': [chunk]}
                row = {'environment_seed': seed, 'layout': layout, 'style': style, 'status': 'finished', 'completed': True,
                       'success': True, 'sim_job': job, 'actions': 2, 'model_queries': 1,
                       'trace_audit': validate_trace(steps, task, True, True, 1., 10)}
                base = root / 'artifacts' / job
                save(base / 'episode.json', ep)
                (base / 'steps.jsonl').write_text(''.join(json.dumps(s)+'\n' for s in steps))
                (base / 'task-trace.jsonl').write_text(''.join(json.dumps(t)+'\n' for t in task))
                rows.append(row); episodes.append(ep)
            save(run / 'run.json', {'protocol': json.loads((ROOT / 'configs/coffee-qualification-2026-11-09.json').read_text()),
                                    'source_commit': 'test'})
            save(run / 'result.json', {'status': 'completed', 'episodes': rows, 'model_calls': calls, 'summary': summarize(rows)})
            result = verify_episodes(run, root / 'artifacts', arrays=True)
            self.assertEqual(result['array_commands_checked'], 16)
            self.assertEqual(result['legal_boundaries_checked'], 16)
            ep = episodes[0]; ep['chunks'][0]['steps'][0]['actual_action'][0] = -999.
            base = root / 'artifacts/e210'
            save(base / 'episode.json', ep)
            (base / 'steps.jsonl').write_text(''.join(json.dumps(s)+'\n' for s in ep['chunks'][0]['steps']))
            with self.assertRaisesRegex(ValueError, 'source arrays'):
                verify_episodes(run, root / 'artifacts', arrays=True)


if __name__ == '__main__':
    unittest.main()
