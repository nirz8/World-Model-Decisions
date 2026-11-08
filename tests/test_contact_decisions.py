import copy
import unittest

from wmd.contact_decisions import actions_digest, require_boundary, step_contract, validate_prefix, validate_trace


class ContactDecisionsTests(unittest.TestCase):
    def command(self, count=32, source='anchor', current='current'):
        return {'kind': 'step', 'candidate': 'frozen', 'candidate_input_digest': source,
                'current_input_digest': current, 'steps': count}

    def test_prefix_integrity_and_origin_are_required(self):
        actions = [[0.] * 7 for _ in range(240)]
        prefix = {'origin': 206, 'decision_action_index': 240, 'actions': actions,
                  'actions_sha256': actions_digest(actions)}
        self.assertEqual(len(validate_prefix(prefix, 206)), 240)
        for mutate in [lambda p: p.update(origin=207), lambda p: p['actions'][239].__setitem__(0, .1),
                       lambda p: p.update(actions=p['actions'][:-1])]:
            changed = copy.deepcopy(prefix)
            mutate(changed)
            with self.assertRaises(ValueError):
                validate_prefix(changed, 206)

    def test_first_full_plan_is_allowed_only_at_frozen_later_boundary(self):
        step_contract('branch', 240, False, self.command(), 'current', 'anchor', False)
        for total, command in [(0, self.command()), (224, self.command()), (240, self.command(count=16)),
                               (240, self.command(source='another-anchor')), (240, self.command(current='stale'))]:
            with self.assertRaises(ValueError):
                step_contract('branch', total, False, command, 'current', 'anchor', False)

    def test_continuation_uses_current_input_and_original_total_budget(self):
        step_contract('branch', 496, True, self.command(4, 'current'), 'current', 'anchor', False)
        for command in [self.command(16, 'current'), self.command(4, 'anchor')]:
            with self.assertRaises(ValueError):
                step_contract('branch', 496, True, command, 'current', 'anchor', False)
        with self.assertRaises(ValueError):
            step_contract('branch', 272, True, self.command(16, 'current'), 'current', 'anchor', True)

    def test_anchor_cannot_extend_prefix_or_use_another_observation(self):
        step_contract('anchor', 224, False, self.command(16, 'current'), 'current', None, False)
        for total, source in [(240, 'current'), (224, 'anchor')]:
            with self.assertRaises(ValueError):
                step_contract('anchor', total, False, self.command(16, source), 'current', None, False)

    def test_trace_detects_replay_drift_and_past_success_execution(self):
        prefix = [[0.] * 7 for _ in range(240)]
        steps = [{'actual_action': [0.] * 11 + [-1.], 'episode_action_index': i + 1,
                  'step': i + 11, 'sim_time': (i + 11) / 20, 'success': i == 262, 'done': False}
                 for i in range(263)]
        self.assertEqual(validate_trace(steps, prefix, True, True)['prefix_commands_checked'], 240)
        for mutate in [lambda s: s[239]['actual_action'].__setitem__(0, .1),
                       lambda s: s[200].update(success=True), lambda s: s[240].update(sim_time=100.)]:
            changed = copy.deepcopy(steps)
            mutate(changed)
            with self.assertRaises(ValueError):
                validate_trace(changed, prefix, True, True)

    def test_boundary_provenance_must_include_executed_prefix(self):
        manifest = {'provenance': {'task': 'TurnOffMicrowave', 'layout': 1, 'style': 1, 'seed': 206,
                                  'boundary': 'after240', 'settling_steps': 10}}
        require_boundary(manifest, 206, 240)
        with self.assertRaises(ValueError):
            require_boundary(manifest, 206, 0)

    def test_clock_uses_captured_initial_time_instead_of_zero(self):
        step={'actual_action':[0.]*11+[-1.],'episode_action_index':1,'step':11,
              'sim_time':1.05,'success':False,'done':False}
        validate_trace([step],[[0.]*7],False,None,1.)
        with self.assertRaises(ValueError):
            validate_trace([step],[[0.]*7],False,None,.5)


if __name__ == '__main__':
    unittest.main()
