"""CPU negative controls for bookkeeping; no Cosmos, torch or simulator imports."""
from copy import deepcopy
import unittest
import json
from pathlib import Path
from contract import (CAMERAS, collect_candidates, digest, forecast_comparison_status,
                      scorer_view, select, training_target, validate_candidate, validate_splits)


def branch():
    return {'id': 'branch-a', 'origin_episode_id': 'episode-a', 'start_step': 5,
            'split': 'development', 'snapshot_sha256': digest('private-snapshot'),
            'conditioning': {k: digest(k) for k in ('raw_sha256', 'preprocessed_sha256', 'instruction_sha256')}}


def frames(seed):
    return [{'camera': c, 'image_sha256': digest([seed, c]), 'preprocess_id': 'fixture-image-v0'} for c in CAMERAS]


def sample(seed, conditioning):
    return {'actions': [[seed / 100] * 7 for _ in range(32)], 'future': frames(seed), 'native_value': 0.5}


def execution(candidate, b):
    return {'candidate_id': candidate['id'], 'branch_id': b['id'], 'pair_sha256': candidate['pair_sha256'],
            'executed_steps': 32, 'executed_proposal_sha256': candidate['actions_sha256'],
            'observed_step': b['start_step'] + 32, 'continuation_id': 'none_before_forecast',
            'termination': 'none', 'validity': 'valid', 'utility': 1, 'realized_future': frames('actual')}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.b = branch()
        self.bank = collect_candidates(self.b, [10, 20], sample, lambda: digest('unchanged-state'))

    def test_target_against_independently_constructed_pre_action_timeline(self):
        for length in (1, 2, 20, 32, 33, 40, 100):
            timeline = list(range(length))  # snapshots before each action; no final successor row
            for start in range(length):
                expected_observation = timeline[start:][32:33] or [timeline[-1]]
                self.assertEqual(training_target(start, length)['observation_index'], expected_observation[0])
        self.assertEqual(training_target(8, 40), {'observation_index': 39, 'actions_available': 32, 'padding_actions': 0})
        self.assertEqual(training_target(19, 20), {'observation_index': 19, 'actions_available': 1, 'padding_actions': 31})
        with self.assertRaises(ValueError): training_target(20, 20)

    def test_serialized_fixture_round_trip(self):
        saved = json.loads(Path(__file__).with_name('fixture.json').read_text())
        for candidate, outcome, view in zip(saved['candidates'], saved['outcomes_private'], saved['scorer_inputs']):
            validate_candidate(candidate, saved['branch'])
            self.assertEqual(scorer_view(candidate, saved['branch']), view)
            self.assertEqual(forecast_comparison_status(candidate, saved['branch'], outcome), 'matched_nominal_horizon')

    def test_sampler_cannot_step_environment(self):
        state = {'steps': 0}
        def bad(seed, conditioning):
            state['steps'] += 1
            return sample(seed, conditioning)
        with self.assertRaisesRegex(ValueError, 'advanced branch'):
            collect_candidates(self.b, [1], bad, lambda: digest(state))

    def test_sampler_cannot_change_conditioning(self):
        def bad(seed, conditioning):
            conditioning['raw_sha256'] = digest('changed')
            return sample(seed, conditioning)
        with self.assertRaisesRegex(ValueError, 'mutated conditioning'):
            collect_candidates(self.b, [1], bad, lambda: 'fixed')

    def test_full_action_and_future_pair_are_preserved(self):
        c = deepcopy(self.bank[0]); c['future'] = self.bank[1]['future']
        c['future_sha256'] = digest(c['future'])
        with self.assertRaisesRegex(ValueError, 'pairing changed'): validate_candidate(c, self.b)
        c = deepcopy(self.bank[0]); c['actions'] = c['actions'][:16]
        with self.assertRaisesRegex(ValueError, 'full action chunk'): validate_candidate(c, self.b)

    def test_outcome_fields_rejected_at_candidate_boundary(self):
        c = deepcopy(self.bank[0]); c['success'] = True
        with self.assertRaises(ValueError): validate_candidate(c, self.b)
        view = scorer_view(self.bank[0], self.b)
        self.assertEqual(set(view), {'current_image_sha256', 'instruction_sha256', 'future'})
        self.assertNotIn(self.b['snapshot_sha256'], str(view))
        self.assertNotIn('native_value', view)

    def test_nonfinite_actions_and_duplicate_seeds_rejected(self):
        c = deepcopy(self.bank[0]); c['actions'][0][0] = float('nan')
        with self.assertRaises(ValueError): validate_candidate(c, self.b)
        with self.assertRaises(ValueError): collect_candidates(self.b, [1, 1], sample, lambda: 'fixed')

    def test_selection_ties_and_invalid_scores(self):
        ids = [c['id'] for c in self.bank]
        self.assertEqual(select(ids, dict.fromkeys(ids, 0.5)), ids[0])
        for scores in ({ids[0]: 1}, {ids[0]: 1, ids[1]: float('nan')}, {ids[0]: True, ids[1]: 0}):
            with self.assertRaises(ValueError): select(ids, scores)

    def test_episode_grouping_rejects_split_leakage(self):
        other = deepcopy(self.b); other['id'] = 'another-state'; other['split'] = 'confirmation'
        with self.assertRaisesRegex(ValueError, 'crosses split'): validate_splits([self.b, other])
        other['origin_episode_id'] = 'independent-episode'
        validate_splits([self.b, other])

    def test_matched_future_and_wrong_join(self):
        c = self.bank[0]; e = execution(c, self.b)
        self.assertEqual(forecast_comparison_status(c, self.b, e), 'matched_nominal_horizon')
        e['pair_sha256'] = self.bank[1]['pair_sha256']
        with self.assertRaises(ValueError): forecast_comparison_status(c, self.b, e)

    def test_prefix_and_replanning_are_not_full_chunk_future(self):
        c = self.bank[0]; e = execution(c, self.b)
        e.update(executed_steps=16, executed_proposal_sha256=digest(c['actions'][:16]), continuation_id='base-policy')
        self.assertEqual(forecast_comparison_status(c, self.b, e), 'different_execution_contract')

    def test_early_success_kept_without_imputed_future(self):
        c = self.bank[0]; e = execution(c, self.b)
        e.update(executed_steps=7, executed_proposal_sha256=digest(c['actions'][:7]), termination='success',
                 observed_step=12, realized_future=None)
        self.assertEqual(forecast_comparison_status(c, self.b, e), 'early_termination')
        self.assertEqual(e['utility'], 1)
        e['validity'] = 'setup_invalid'
        with self.assertRaises(ValueError): forecast_comparison_status(c, self.b, e)
        e['utility'] = None
        self.assertEqual(forecast_comparison_status(c, self.b, e), 'setup_invalid')

    def test_timestamp_and_camera_mismatches(self):
        c = self.bank[0]; e = execution(c, self.b)
        e['observed_step'] -= 1
        self.assertEqual(forecast_comparison_status(c, self.b, e), 'wrong_observation_time')
        e = execution(c, self.b); e['observed_step'] = 37.0
        with self.assertRaises(ValueError): forecast_comparison_status(c, self.b, e)
        e = execution(c, self.b); e['realized_future'][0]['preprocess_id'] = 'different-crop'
        self.assertEqual(forecast_comparison_status(c, self.b, e), 'different_image_contract')
        e['realized_future'].reverse()
        with self.assertRaises(ValueError): forecast_comparison_status(c, self.b, e)


if __name__ == '__main__':
    unittest.main()
