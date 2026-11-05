import copy
import unittest

from wmd.comparison import admit_start, choose, paired_interval, summarize_origin


class ComparisonContracts(unittest.TestCase):
    def test_development_image_allowance_never_upgrades_strict_equality_or_bad_physics(self):
        private = {'controllers': {'arm': [1.]}, 'legal_hashes': {'left_image': 'a', 'eef': 'b'}}
        current = copy.deepcopy(private)
        current['legal_hashes']['left_image'] = 'changed'
        physics = {'qpos': [0.]}
        images = {'max_abs': 1, 'changed_channels': 3, 'proprio_exact': True, 'views_distinct': True}
        protocol = {'development_start_rgb_max_abs': 1, 'development_start_rgb_max_changed_channels': 300,
                    'physics_max_abs_tolerance': 1e-10}
        result = admit_start(private, physics, current, physics, images, protocol)
        self.assertTrue(result['development_admitted'])
        self.assertFalse(result['strict_legal_equality'])
        for changes in ({'max_abs': 2}, {'changed_channels': 301}, {'proprio_exact': False}, {'views_distinct': False}):
            self.assertFalse(admit_start(private, physics, current, physics, {**images, **changes}, protocol)['development_admitted'])
        current['controllers']['arm'] = [2.]
        self.assertFalse(admit_start(private, physics, current, physics, images, protocol)['development_admitted'])
        mismatch = admit_start(private, physics, private, {'missing': [0.]}, images, protocol)
        self.assertFalse(mismatch['development_admitted'])
        self.assertIsNone(mismatch['physics_max_abs'])

    def rows(self):
        return [{'candidate_seed': c, 'continuation_seed': s, 'technical_duplicate': False,
                 'valid_start': True, 'completed': True, 'success': c == s}
                for c in (195, 196, 197) for s in (195, 196, 197)]

    def test_outcome_selector_cannot_use_its_held_out_seed(self):
        result = summarize_origin(self.rows(), [195, 196, 197], [195, 196, 197], {195: .2, 196: .3, 197: .1})
        self.assertTrue(result['complete_primary_panel'])
        self.assertEqual(result['native_selected'], 196)
        self.assertEqual(result['leave_one_seed_out_mean'], 0.)
        self.assertEqual(result['uniform_mean'], 1 / 3)

    def test_unknowns_duplicates_and_all_success_states_are_preserved(self):
        rows = self.rows()
        rows.append({**rows[0], 'technical_duplicate': True, 'success': False})
        result = summarize_origin(rows, [195, 196, 197], [195, 196, 197], {195: 1., 196: 1., 197: 1.})
        self.assertEqual(result['technical_duplicates_not_counted'], 1)
        self.assertEqual(result['native_selected'], 195)
        rows[0]['success'] = None
        self.assertFalse(summarize_origin(rows, [195, 196, 197], [195, 196, 197], {195: 1., 196: 1., 197: 1.})['complete_primary_panel'])
        rows = self.rows()
        for row in rows:
            row['success'] = True
        result = summarize_origin(rows, [195, 196, 197], [195, 196, 197], {195: 1., 196: 1., 197: 1.})
        self.assertFalse(result['mixed_observed_outcomes'])
        self.assertEqual(result['uniform_mean'], 1.)

    def test_ties_missing_scores_and_state_level_intervals(self):
        self.assertEqual(choose({1: 2., 2: 2.}, [1, 2]), 1)
        with self.assertRaises(ValueError):
            choose({1: 2.}, [1, 2])
        self.assertIsNone(paired_interval([.5], 1)['interval95'])
        self.assertEqual(paired_interval([.5, .5], 1)['interval95'], [.5, .5])

    def test_visual_review_is_bound_to_its_pack_and_abstention_is_not_failure(self):
        from scripts.analyze_comparison_bank import review_scores
        key = {'pack_sha256': 'abc', 'items': {'item0001': {'origin': 198, 'candidate_seed': 195,
                                                        'source': 'actual', 'continuation_seed': 195}}}
        response = {'schema_version': 'wmd.visual-review.v1', 'pack_sha256': 'abc', 'judge_id': 'reviewer',
                    'answers': {'item0001': {'score': None, 'abstain': True, 'reason': 'Occluded'}}}
        self.assertIsNone(review_scores(key, response)[198, 195, 'actual', 195])
        changed = copy.deepcopy(response)
        changed['pack_sha256'] = 'other'
        with self.assertRaises(ValueError):
            review_scores(key, changed)
        changed = copy.deepcopy(response)
        changed['answers']['item0001']['success'] = True
        with self.assertRaises(ValueError):
            review_scores(key, changed)


if __name__ == '__main__':
    unittest.main()
