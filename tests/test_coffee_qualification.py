import copy
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from wmd.coffee_qualification import INSTRUCTION, native_predicate, require_protocol, require_observation, request_steps, validate_trace

ROOT = Path(__file__).resolve().parents[1]


class CoffeeQualificationTests(unittest.TestCase):
    def test_frozen_allocation_and_native_horizon(self):
        p = json.loads((ROOT / 'configs/coffee-qualification-2026-11-09.json').read_text())
        require_protocol(p)
        counts = list(range(0, 600, 16))
        self.assertEqual(len(counts), 38)
        self.assertEqual(sum(request_steps(c) for c in counts), 600)
        self.assertEqual(request_steps(592), 8)
        for bad in [600, 608, -16, 1, True]:
            with self.assertRaises(ValueError):
                request_steps(bad)
        for field, value in [('max_episode_actions', 500), ('policy_seed', 196), ('new_candidate_branches', 1)]:
            q = copy.deepcopy(p); q[field] = value
            with self.assertRaises(ValueError):
                require_protocol(q)
        p['cases'][0]['environment_seed'] = 218
        with self.assertRaises(ValueError):
            require_protocol(p)

    def test_native_placement_and_hand_withdrawal_are_strict(self):
        t = {'target_xy_distance': .039, 'target_abs_z_distance': .099, 'gripper_object_distance': .251}
        self.assertTrue(native_predicate(t))
        for key, value in [('target_xy_distance', .04), ('target_abs_z_distance', .10), ('gripper_object_distance', .25),
                           ('gripper_object_distance', .16)]:
            self.assertFalse(native_predicate({**t, key: value}))
        with self.assertRaises(ValueError):
            native_predicate({**t, 'target_xy_distance': float('nan')})

    def test_observation_must_be_this_task_scene_and_time(self):
        m = {'instruction': INSTRUCTION, 'provenance': {'task': 'CoffeeSetupMug', 'seed': 214,
             'layout': 2, 'style': 2, 'boundary': 'after16', 'settling_steps': 10}}
        require_observation(m, 214, 2, 2, 16)
        for args in [(214, 1, 1, 16), (214, 2, 2, 32), (215, 2, 2, 16)]:
            with self.assertRaises(ValueError):
                require_observation(m, *args)

    def test_trace_uses_recorded_reset_clock_stops_at_first_success_and_keeps_unknown(self):
        steps = [{'actual_action': [0.] * 11 + [-1.], 'episode_action_index': i,
                  'step': 10+i, 'sim_time': 1.+i/20, 'success': i == 17, 'done': False} for i in range(1, 18)]
        task = [{'episode_action_index': i, 'target_xy_distance': .02 if i == 17 else .2,
                 'target_abs_z_distance': .02, 'gripper_object_distance': .3, 'native_success': i == 17}
                for i in range(18)]
        self.assertEqual(validate_trace(steps, task, True, True, 1., 10)['first_success'], 17)
        for done, outcome, clock in [(False, None, 1.), (True, False, 1.), (True, True, .5)]:
            with self.assertRaises(ValueError):
                validate_trace(steps, task, done, outcome, clock, 10)
        with self.assertRaises(ValueError):
            validate_trace(steps, task[:-1], True, True, 1., 10)
        changed = copy.deepcopy(steps); changed[5]['success'] = True
        with self.assertRaises(ValueError):
            validate_trace(changed, task, True, True, 1., 10)

    def test_owned_reference_compression_preserves_content_identity(self):
        spec = importlib.util.spec_from_file_location('coffee_worker', ROOT / 'diagnostics/coffee_qualification_2026-11-09/worker.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            module.OUT = Path(tmp)
            path = module.OUT / 'state.json'
            data = b'{"state":[1,2,3]}\n' * 50
            path.write_bytes(data)
            result = module.compress_new_file(path)
            self.assertFalse(path.exists())
            self.assertEqual(gzip.decompress((module.OUT / result['file']).read_bytes()), data)
            self.assertEqual(result['uncompressed_bytes'], len(data))
            # A preexisting target must never be overwritten or cause source removal.
            path.write_bytes(data)
            with self.assertRaises(FileExistsError):
                module.compress_new_file(path)
            self.assertEqual(path.read_bytes(), data)


if __name__ == '__main__':
    unittest.main()
