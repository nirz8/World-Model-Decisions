import json
from pathlib import Path
import tempfile
import unittest

from wmd.pilot_exchange import label, publish, receive
from wmd.pilot_rules import held_out_repeat, next_prefix, valid_start, require_observation_origin


class PilotContracts(unittest.TestCase):
    def test_image_identity_does_not_excuse_a_mislabeled_environment_seed(self):
        manifest = {'provenance': {'task': 'TurnOffMicrowave', 'layout': 1, 'style': 1,
                                  'seed': 195, 'boundary': 'initial', 'settling_steps': 10}}
        require_observation_origin(manifest, 195)
        with self.assertRaises(ValueError):
            require_observation_origin(manifest, 197)
        manifest['provenance']['seed'] = 197
        require_observation_origin(manifest, 197)

    def test_atomic_publication_never_replaces_a_completed_message(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'reply.json'
            publish(path, {'status': 'ready', 'value': 1})
            with self.assertRaises(FileExistsError):
                publish(path, {'status': 'ready', 'value': 2})
            self.assertEqual(receive(path)['value'], 1)
            self.assertFalse(path.with_name('reply.json.pending').exists())

    def test_unknown_and_failed_workers_are_not_success_outcomes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'reply.json'
            with self.assertRaises(TimeoutError):
                receive(path, timeout=0)
            publish(path, {'status': 'error', 'error': 'lost observation'})
            with self.assertRaises(RuntimeError):
                receive(path)
        for value in ['../private', '/outputs/outcome', 'space here', '']:
            with self.assertRaises(ValueError):
                label(value)

    def test_strict_image_gate_is_separate_from_physics_tolerance(self):
        private = {'controllers': {'arm': [1.]}, 'legal_hashes': {'left_image': 'a', 'eef': 'b'}}
        reference = {'private': private, 'physics': {'qpos': [0.]}}
        self.assertTrue(valid_start(reference, private, {'qpos': [5e-11]})['valid'])
        changed_image = json.loads(json.dumps(private))
        changed_image['legal_hashes']['left_image'] = 'different'
        result = valid_start(reference, changed_image, reference['physics'])
        self.assertTrue(result['nonimage_private_exact'])
        self.assertFalse(result['valid'])
        self.assertFalse(valid_start(reference, private, {'qpos': [2e-10]})['valid'])

    def test_final_prefix_cannot_overrun_the_fixed_episode_horizon(self):
        self.assertEqual(next_prefix(0), 16)
        self.assertEqual(next_prefix(496), 4)
        for count in [-1, 500, True]:
            with self.assertRaises(ValueError):
                next_prefix(count)

    def test_opportunity_choice_uses_a_different_repeat_and_keeps_unknowns(self):
        rows = [{'candidate_seed': seed, 'repeat': repeat, 'valid_start': True,
                 'success': seed == 196 if repeat == 0 else seed == 195}
                for repeat in (0, 1) for seed in (195, 196)]
        result = held_out_repeat(rows)
        self.assertEqual(result['selected_seed_on_repeat0'], 196)
        self.assertFalse(result['success_on_repeat1'])
        rows[0]['success'] = None
        self.assertFalse(held_out_repeat(rows)['resolved'])
        self.assertFalse(held_out_repeat(rows[:3])['resolved'])


if __name__ == '__main__':
    unittest.main()
