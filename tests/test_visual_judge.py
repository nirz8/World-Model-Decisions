import hashlib
import json
import sys
import unittest

from wmd.visual_judge import answer, public_pack, request


class VisualJudge(unittest.TestCase):
    def card(self):
        return {'id': 'item0001', 'instruction': 'Turn off the microwave',
                'current': ['data:image/png;base64,AA=='] * 3,
                'future': ['data:image/png;base64,AA=='] * 3}

    def page(self, cards):
        raw = json.dumps(cards, sort_keys=True, separators=(',', ':'))
        identity = hashlib.sha256(raw.encode()).hexdigest()
        return '<script>const cards=' + raw + ',hash=' + json.dumps(identity) + ',answers={};</script>'

    def test_public_inputs_are_identity_bound_and_exclude_private_metadata(self):
        cards, identity = public_pack(self.page([self.card()]))
        payload = request(cards[0], identity, 'test-judge', 'synthetic-fixture', {})
        self.assertNotIn('success', payload)
        self.assertNotIn('source', payload)
        self.assertNotIn('candidate_seed', payload)
        self.assertEqual(len(payload['future_images_left_right_wrist']), 3)
        with self.assertRaises(ValueError):
            public_pack(self.page([{**self.card(), 'native_value': .9}]))
        with self.assertRaises(ValueError):
            public_pack(self.page([self.card()]).replace('Turn off', 'Turn on'))

    def test_abstention_is_explicit_and_no_unknown_is_converted_to_failure(self):
        self.assertIsNone(answer({'score': None, 'abstain': True, 'reason': 'Cannot see the button'})['score'])
        for value in ({'score': None, 'abstain': False, 'reason': ''},
                      {'score': True, 'abstain': False, 'reason': ''},
                      {'score': 5, 'abstain': False, 'reason': ''}):
            with self.assertRaises(ValueError):
                answer(value)

    def test_adapter_receives_only_legal_request_and_has_a_bounded_owned_process(self):
        from scripts.run_visual_judge import invoke
        code = "import json,sys;p=json.load(sys.stdin);assert 'success' not in p;print(json.dumps({'score':3,'abstain':False,'reason':'unit fixture'}))"
        payload = request(self.card(), 'fixture', 'fixture', 'synthetic-fixture', {})
        status, stdout, _ = invoke([sys.executable, '-c', code], payload, 2)
        self.assertEqual(status, 0)
        self.assertEqual(answer(json.loads(stdout))['score'], 3)


if __name__ == '__main__':
    unittest.main()
