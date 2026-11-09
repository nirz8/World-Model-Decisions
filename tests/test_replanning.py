import unittest

from wmd.core import digest
from wmd.replanning import step_contract, summarize, validate_fragment


class ReplanningTests(unittest.TestCase):
    def fragment(self, arm='old_tail'):
        f = {'schema_version': 'wmd.cached-fragment.v1', 'origin': 206, 'arm': arm,
             'decision_action_index': 240, 'source_action_index': 224 if arm == 'old_tail' else 240,
             'offset': 16 if arm == 'old_tail' else 0, 'steps': 16, 'candidate': 'cached',
             'candidate_digest': 'a' * 64, 'candidate_input_digest': 'b' * 64,
             'source_observation': 'source', 'source_result_sha256': 'c' * 64}
        f['digest'] = digest(f)
        return f

    def test_fragment_identity_source_and_offset_cannot_be_silently_changed(self):
        manifest = {'digest': 'a' * 64, 'input_digest': 'b' * 64, 'seed': 195}
        self.assertEqual(validate_fragment(self.fragment(), 206, manifest), (16, 16))
        self.assertEqual(validate_fragment(self.fragment('fresh_plan'), 206, manifest), (0, 16))
        for key, value in [('offset', 0), ('source_action_index', 240), ('origin', 207), ('steps', 32)]:
            f = self.fragment()
            f[key] = value
            f['digest'] = digest({k: v for k, v in f.items() if k != 'digest'})
            with self.assertRaises(ValueError):
                validate_fragment(f, 206, manifest)
        for key in ['digest', 'input_digest', 'seed']:
            m = {**manifest, key: 'changed'}
            with self.assertRaises(ValueError):
                validate_fragment(self.fragment(), 206, m)

    def test_cached_source_can_differ_from_current_only_for_the_explicit_first_fragment(self):
        f = self.fragment()
        cmd = {'kind': 'fragment', 'current_input_digest': 'current', 'fragment_digest': f['digest']}
        self.assertEqual(step_contract(240, False, cmd, 'current', f, False), (16, 16))
        for total, command, success in [(224, cmd, False), (256, cmd, False), (240, cmd, True),
                                        (240, {**cmd, 'fragment_digest': 'wrong'}, False),
                                        (240, {**cmd, 'current_input_digest': 'stale'}, False)]:
            with self.assertRaises(ValueError):
                step_contract(total, False, command, 'current', f, success)

    def test_continuation_rejects_stale_inputs_repeated_fragments_and_budget_overrun(self):
        f = self.fragment()
        c = {'kind': 'step', 'candidate': 'new', 'candidate_input_digest': 'current',
             'current_input_digest': 'current', 'steps': 16}
        self.assertEqual(step_contract(256, True, c, 'current', f, False), (0, 16))
        self.assertEqual(step_contract(496, True, {**c, 'steps': 4}, 'current', f, False), (0, 4))
        for total, cmd in [(496, c), (500, {**c, 'steps': 0}), (256, {**c, 'candidate_input_digest': 'old'}),
                           (256, {'kind': 'fragment', 'current_input_digest': 'current', 'fragment_digest': f['digest']})]:
            with self.assertRaises(ValueError):
                step_contract(total, True, cmd, 'current', f, False)

    def test_missing_and_invalid_are_not_task_failures(self):
        rows = [{'origin': o, 'arm': a, 'continuation_seed': s, 'valid_start': True, 'completed': True,
                 'success': a == 'old_tail'} for o in [206, 207, 208, 209]
                for a in ['old_tail', 'fresh_plan'] for s in [195, 196, 197]]
        self.assertEqual(summarize(rows)['origins']['206']['old_minus_fresh'], 1.)
        rows[0].update(valid_start=False, completed=False, success=None)
        summary = summarize(rows)
        self.assertEqual(summary['known_outcomes'], 23)
        self.assertIsNone(summary['origins']['206']['old_minus_fresh'])


if __name__ == '__main__':
    unittest.main()
