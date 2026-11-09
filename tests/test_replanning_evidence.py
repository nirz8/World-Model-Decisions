import json
from pathlib import Path
import tempfile
import unittest

try:
    import numpy as np
except ImportError:
    np = None

from wmd.candidate_bundle import CAMERAS, write_candidate
from wmd.contact_decisions import actions_digest
from wmd.core import digest
from wmd.observation_bundle import IMAGES, PROPRIO, write_bundle
from wmd.replanning import summarize
from wmd.replanning_evidence import audit_arrays


@unittest.skipIf(np is None, 'array verification runs in the array worker environment')
class ReplanningEvidenceTests(unittest.TestCase):
    def test_independent_audit_checks_the_unused_tail_not_the_first_sixteen_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / 'test'
            run.mkdir()
            def save(path, value):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            observation = {k: np.zeros((224, 224, 3), np.uint8) for k in IMAGES}
            observation.update({k: np.zeros(shape, np.float32) for k, shape in PROPRIO.items()})
            source = write_bundle(run / 'observations/source', observation, 'press stop',
                {'task': 'TurnOffMicrowave', 'layout': 1, 'style': 1, 'seed': 206, 'boundary': 'after224', 'settling_steps': 10})
            data = {'actions': np.arange(224, dtype=np.float32).reshape(32, 7),
                    **{c: np.zeros((224, 224, 3), np.uint8) for c in CAMERAS}}
            manifest = write_candidate(run / 'candidates/cached', data, source['digest'], 195, .5, {})
            fragment = {'schema_version': 'wmd.cached-fragment.v1', 'origin': 206, 'arm': 'old_tail',
                        'decision_action_index': 240, 'source_action_index': 224, 'offset': 16, 'steps': 16,
                        'candidate': 'cached', 'candidate_digest': manifest['digest'],
                        'candidate_input_digest': source['digest'], 'source_observation': 'source', 'source_result_sha256': 'a' * 64}
            fragment['digest'] = digest(fragment)
            save(run / 'fragments/origin206-old_tail.json', fragment)
            prefix = [[0.] * 7 for _ in range(240)]
            save(run / 'prefixes/origin206.json', {'origin': 206, 'decision_action_index': 240,
                 'actions': prefix, 'actions_sha256': actions_digest(prefix)})
            actions = prefix + data['actions'][16:].tolist()
            steps = [{'actual_action': action + [0., 0., 0., 0., -1.], 'episode_action_index': i + 1,
                      'step': i + 11, 'sim_time': 1. + (i + 1) / 20, 'done': False, 'success': i == 255}
                     for i, action in enumerate(actions)]
            chunk = {'candidate': 'cached', 'candidate_digest': manifest['digest'], 'candidate_offset': 16,
                     'steps_executed': 16, 'steps': steps[240:]}
            episode = {'completed': True, 'success': True, 'chunks': [chunk]}
            row = {'origin': 206, 'arm': 'old_tail', 'continuation_seed': 195, 'valid_start': True,
                   'completed': True, 'success': True, 'sim_job': 'sim'}
            save(run / 'result.json', {'status': 'completed', 'model_calls': [], 'branches': [row], 'summary': summarize([row])})
            save(root / 'audits/replanning.json', {'audited': True, 'summary': summarize([row])})
            save(root / 'artifacts/sim/initial-physics.json', {'time': 1.})
            save(root / 'artifacts/sim/episode.json', episode)
            trace = root / 'artifacts/sim/steps.jsonl'
            trace.write_text(''.join(json.dumps(s) + '\n' for s in steps))
            self.assertEqual(audit_arrays(root, 'test')['commands_checked'], 16)
            # Corrupt both copies of a receipt/trace so agreement between logs alone cannot pass.
            steps[240]['actual_action'][0] = 0.
            save(root / 'artifacts/sim/episode.json', episode)
            trace.write_text(''.join(json.dumps(s) + '\n' for s in steps))
            with self.assertRaisesRegex(ValueError, 'Array/source/actual'):
                audit_arrays(root, 'test')


if __name__ == '__main__':
    unittest.main()
