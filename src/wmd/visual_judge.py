"""Outcome-blinded requests and strict responses for a separately configured visual judge."""
import hashlib
import json

RUBRIC = (
    'Given the task instruction, three current views and three future views, judge how promising '
    'the future is for eventually completing the task. Views are left, right, wrist in that order. '
    'The future follows a short 32-action plan; the same fixed robot policy can then keep acting '
    'up to 500 total actions. An unfinished task may still show useful progress. '
    'Use the same ordinal scale for every item: 0 very unlikely, 1 unlikely, 2 uncertain, '
    '3 likely, 4 very likely. Abstain when these pictures cannot support a judgment. '
    'Do not infer a final outcome or assume the task is complete merely because the image looks plausible. '
    'Return only score (integer0–4 or null), abstain (boolean), and reason (at most600 characters).'
)


def public_pack(document):
    marker = '<script>const cards='
    if document.count(marker) != 1:
        raise ValueError('Expected one public review payload')
    payload = document.split(marker, 1)[1]
    cards, end = json.JSONDecoder().raw_decode(payload)
    rest = payload[end:]
    if not rest.startswith(',hash='):
        raise ValueError('Missing review identity')
    pack_hash, _ = json.JSONDecoder().raw_decode(rest[len(',hash='):])
    canonical = json.dumps(cards, sort_keys=True, separators=(',', ':'))
    if hashlib.sha256(canonical.encode()).hexdigest() != pack_hash:
        raise ValueError('Public review payload hash mismatch')
    if not isinstance(cards, list) or not 0 < len(cards) <= 96:
        raise ValueError('Review exceeds the fixed item cap')
    identities = set()
    for card in cards:
        if set(card) != {'id', 'instruction', 'current', 'future'}:
            raise ValueError('Unexpected/private judge input')
        if (not isinstance(card['id'], str) or card['id'] in identities or
                not isinstance(card['instruction'], str) or not card['instruction'].strip()):
            raise ValueError('Invalid item identity/instruction')
        identities.add(card['id'])
        for source in ('current', 'future'):
            if not isinstance(card[source], list) or len(card[source]) != 3 or any(
                    not isinstance(uri, str) or not uri.startswith('data:image/png;base64,') or len(uri) > 600000
                    for uri in card[source]):
                raise ValueError('Expected three encoded legal views per observation')
    return cards, pack_hash


def request(card, pack_hash, judge_id, model_id, parameters):
    if set(card) != {'id', 'instruction', 'current', 'future'}:
        raise ValueError('Unexpected/private judge input')
    return {'schema_version': 'wmd.visual-judge-request.v1', 'pack_sha256': pack_hash,
            'item_id': card['id'], 'judge_id': judge_id, 'configured_model_id': model_id,
            'rubric': RUBRIC, 'instruction': card['instruction'],
            'current_images_left_right_wrist': card['current'],
            'future_images_left_right_wrist': card['future'], 'parameters': parameters}


def answer(value):
    if (not isinstance(value, dict) or set(value) != {'score', 'abstain', 'reason'} or
            type(value['abstain']) is not bool or not isinstance(value['reason'], str) or len(value['reason']) > 600 or
            not (value['score'] is None or type(value['score']) is int and 0 <= value['score'] <= 4) or
            (value['score'] is None) != value['abstain']):
        raise ValueError('Judge must return one valid score or explicit abstention')
    return value
