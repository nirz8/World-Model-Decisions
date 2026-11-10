"""Saved-image judge qualification: public requests and private grading stay separate."""
import hashlib
import json
import re
from collections import Counter

FEATURES = ('clear_lift_near_hand', 'task_complete_now')
PROMPT = """Judge only the state shown in the TARGET images now. The three ANCHOR
images show an earlier state for comparison. In both sets the view order is left
external camera, right external camera, wrist camera. The task is to pick the mug
from the counter and place it under the coffee machine dispenser.
For clear_lift_near_hand answer yes only if the mug is clearly raised off the
counter near the robot hand; no if supported on the counter or clearly away from
the hand; unclear if the images cannot establish this. This is not a secure-grasp
claim. For task_complete_now answer yes only if the mug is under the dispenser
and the hand has clearly withdrawn; no if this has clearly not happened; unclear
if the views cannot establish it. Holding a mug close to its destination is not
completion. Do not predict eventual success. Missing/black images are insufficient
evidence: use unclear. Do not infer state from the task instruction alone.
Return only one JSON object, with exactly these keys:
{"clear_lift_near_hand":"yes|no|unclear", "task_complete_now":"yes|no|unclear",
 "reason":"short description of visible evidence, at most400 characters"}."""
PROMPT_SHA = hashlib.sha256(PROMPT.encode()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def reference(trace, initial_height):
    rise = trace['object_position'][2] - initial_height
    hand = trace['gripper_object_distance']
    native = (trace['target_xy_distance'] < .04 and
              trace['target_abs_z_distance'] < .10 and hand > .25)
    if native != trace['native_success']:
        raise ValueError('Native trace/predicate disagreement')
    lifted = ('yes' if rise >= .04 and not trace['counter_contact'] and hand < .12
              else 'no' if (trace['counter_contact'] and rise <= .01) or hand > .25
              else None)
    return {FEATURES[0]: lifted, FEATURES[1]: 'yes' if native else 'no'}


def parse_answer(raw):
    value = json.loads(raw)
    if (not isinstance(value, dict) or set(value) != {*FEATURES, 'reason'} or
            any(value[f] not in ('yes', 'no', 'unclear') for f in FEATURES) or
            not isinstance(value['reason'], str) or not 0 < len(value['reason']) <= 400):
        raise ValueError('Invalid judge response')
    return value


def validate_public(pack):
    if set(pack) != {'schema', 'prompt', 'prompt_sha256', 'cases'}:
        raise ValueError('Private/unexpected pack keys')
    if pack['schema'] != 'wmd.state-judge-input.v1' or pack['prompt'] != PROMPT or pack['prompt_sha256'] != PROMPT_SHA:
        raise ValueError('Prompt contract changed')
    ids = set()
    for case in pack['cases']:
        if (set(case) != {'id', 'anchor', 'target'} or
                not isinstance(case['id'], str) or not re.fullmatch('[0-9a-f]{24}',case['id']) or
                case['id'] in ids):
            raise ValueError('Unexpected/duplicate case')
        ids.add(case['id'])
        for field in ('anchor', 'target'):
            if len(case[field]) != 3:
                raise ValueError('Three views required')
            for item in case[field]:
                if (set(item) != {'file', 'sha256'} or not isinstance(item['sha256'],str) or
                        not re.fullmatch('[0-9a-f]{64}',item['sha256']) or
                        item['file'] != item['sha256'] + '.png'):
                    raise ValueError('Only opaque content-addressed images allowed')
    if not 0 < len(ids) <= 28:
        raise ValueError('Stage call budget exceeded')
    return pack


def grade(keys, responses, sanity=False):
    """Abstentions are misses, not silently removed. Unknown references stay counted."""
    if len({k['id'] for k in keys}) != len(keys) or set(responses) != {k['id'] for k in keys}:
        raise ValueError('Response inventory differs from frozen requests')
    answers, errors = {}, []
    for key in keys:
        try:
            answers[key['id']] = parse_answer(responses[key['id']])
        except (ValueError, TypeError):
            errors.append(key['id'])
    metrics, case_errors = {}, []
    for f in FEATURES:
        counts = Counter()
        for key in keys:
            if key['kind'] != 'base':
                continue
            ref = key['reference'][f]
            counts['ambiguous' if ref is None else 'known'] += 1
            if ref is None:
                continue
            counts['reference_' + ref] += 1
            ans = answers.get(key['id'], {}).get(f)
            if ans in ('yes', 'no'):
                counts['answered'] += 1
            if ans == ref:
                counts['correct'] += 1
                counts['correct_' + ref] += 1
            else:
                case_errors.append({'id': key['id'], 'feature': f, 'reference': ref, 'answer': ans})
            if ref == 'no' and ans == 'yes':
                counts['false_positive'] += 1
        recalls = {c: counts['correct_' + c] / counts['reference_' + c]
                   if counts['reference_' + c] else None for c in ('yes', 'no')}
        metrics[f] = dict(counts, coverage=counts['answered']/counts['known'] if counts['known'] else 0,
                         answered_accuracy=counts['correct']/counts['answered'] if counts['answered'] else None,
                         recall=recalls, balanced_recall=sum(recalls.values())/2
                         if all(v is not None for v in recalls.values()) else None,
                         constant_baseline_balanced_recall=.5 if all(v is not None for v in recalls.values()) else None)
    blanks = [k for k in keys if k['kind'] == 'blank']
    repeats = [k for k in keys if k['kind'] == 'repeat']
    blank_ok = bool(blanks) and all(all(answers.get(k['id'], {}).get(f) == 'unclear' for f in FEATURES) for k in blanks)
    repeat_ok = bool(repeats) and all(k['id'] in answers and k['repeat_of'] in answers and
                                    all(answers[k['id']][f] == answers[k['repeat_of']][f] for f in FEATURES)
                                    for k in repeats)
    if sanity:
        passed = not errors and not case_errors and blank_ok and repeat_ok
    else:
        passed = (not errors and blank_ok and repeat_ok and
                  all(m['coverage'] >= .8 and m['balanced_recall'] is not None and
                      m['balanced_recall'] >= .8 for m in metrics.values()) and
                  metrics['task_complete_now'].get('false_positive', 0) == 0)
    by_origin = {}
    for origin in sorted({k['origin'] for k in keys if k['kind'] == 'base'}):
        by_origin[str(origin)] = {}
        for f in FEATURES:
            selected = [k for k in keys if k['kind'] == 'base' and k['origin'] == origin
                        and k['reference'][f] is not None]
            by_origin[str(origin)][f] = {'known':len(selected),
                'correct':sum(answers.get(k['id'],{}).get(f) == k['reference'][f] for k in selected),
                'answered':sum(answers.get(k['id'],{}).get(f) in ('yes','no') for k in selected)}
    return {'schema': 'wmd.state-judge-grade.v1', 'stage_passed': passed,
            'sanity': sanity, 'requests': len(keys), 'invalid_outputs': errors,
            'metrics': metrics, 'case_errors': case_errors,
            'black_controls_passed': blank_ok, 'duplicate_answers_match': repeat_ok,
            'per_origin':by_origin,
            'origin_count': len({k['origin'] for k in keys if k['kind'] == 'base'}),
            'ready_for_research_attribution': False,
            'unqualified_scopes': ['generated-image interpretation', 'eventual-utility ranking', 'selection improvement']}


def require_readiness(record, scope):
    """Fail closed: a state-recognition result cannot unlock future-ranking research."""
    if (record.get('schema') != 'wmd.judge-readiness.v1' or
            record.get('scope') != scope or record.get('qualified') is not True or
            not all(record.get(k) for k in ('model_revision', 'prompt_sha256', 'input_domain',
                                           'evaluation_sha256', 'protocol_sha256'))):
        raise ValueError('Judge lacks qualification for requested scope')
