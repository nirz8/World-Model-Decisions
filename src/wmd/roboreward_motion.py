"""Frozen sparse-motion interface; no private source fields in model inputs."""
import hashlib
import re

from wmd.roboreward import PROMPT as STILL_PROMPT

PROMPT = ("The three videos are synchronized LEFT, RIGHT and WRIST camera views of ONE\n"
          "scene. Within each video frames run from earlier to later; the last frame\n"
          "is repeated once for padding. Judge only the FINAL visible state, using\n"
          "earlier frames for context. If the final views are missing/black, use null.\n"
          "Identify the movable mug with a handle; the fixed\n" +
          STILL_PROMPT.split("Identify the movable mug with a handle; the fixed\n",1)[1])
PROMPT = PROMPT.replace('Judge only what\nis visible now.', 'Judge what is visible at the end.')
PROMPT_SHA = hashlib.sha256(PROMPT.encode()).hexdigest()

def validate_public(pack):
    if (set(pack) != {'schema','prompt','prompt_sha256','cases'} or
        pack['schema'] != 'wmd.roboreward-motion-input.v1' or
        pack['prompt'] != PROMPT or pack['prompt_sha256'] != PROMPT_SHA):
        raise ValueError('Changed motion prompt/schema')
    ids = set()
    for case in pack['cases']:
        if (set(case) != {'id','views','frame_indices','fps'} or
            not re.fullmatch('[0-9a-f]{24}',case['id']) or case['id'] in ids or
            len(case['views']) != 3 or case['fps'] != 20.0 or
            len(case['frame_indices']) != 4 or
            any(type(x) is not int or x < 0 for x in case['frame_indices']) or
            case['frame_indices'] != sorted(case['frame_indices']) or
            case['frame_indices'][0] != 0 or
            case['frame_indices'][-1] != case['frame_indices'][-2]):
            raise ValueError('Unexpected/private motion case fields')
        ids.add(case['id'])
        for view in case['views']:
            if len(view) != 4 or view[-1] != view[-2]:
                raise ValueError('Endpoint padding changed')
            for im in view:
                if (set(im) != {'file','sha256'} or
                    not re.fullmatch('[0-9a-f]{64}',im['sha256']) or
                    im['file'] != im['sha256']+'.png'):
                    raise ValueError('Nonopaque frame path')
    if not 0 < len(ids) <= 24:
        raise ValueError('Request budget exceeded')
    return pack

def grade_controls(keys, records):
    from wmd.roboreward import parse_answer
    if set(records) != {k['id'] for k in keys}:
        raise ValueError('Response inventory mismatch')
    answers, invalid = {}, []
    for cid, record in records.items():
        try:
            answers[cid] = parse_answer(record['raw'])
        except (ValueError, TypeError):
            invalid.append(cid)
    real = [k for k in keys if k['kind'] == 'real']
    swaps = [k for k in keys if k['kind'] == 'swap']
    levels={'not_picked_up':0,'held_moving':1,'positioned_held':2,'released':3}
    scored=[k for k in real if answers.get(k['id'],{}).get('stage') in levels]
    errors=[abs(levels[answers[k['id']]['stage']]-levels[k['reference']]) for k in scored]
    mae=sum(errors)/len(errors) if errors else None
    coverage=len(scored)/len(real) if real else 0
    severe=[k['source'] for k,e in zip(scored,errors) if e>=2]
    # Tolerate adjacent progress stages; preserve obvious counter/completion contrast.
    coarse=lambda k: (answers.get(k['id'],{}).get('score') in (1,2)
        if k['reference']=='not_picked_up' else answers.get(k['id'],{}).get('score') in (4,5))
    anchors=[k for k in real if k['reference'] in ('not_picked_up','released')]
    anchor_ok=bool(anchors) and all(coarse(k) for k in anchors)
    swap_ok=len(swaps)==2 and all(coarse(k) for k in swaps)
    held=[k for k in real if k['reference']=='held_moving']
    held_ok=any(answers.get(k['id'],{}).get('score') in (3,4) for k in held)
    missing=[k for k in keys if k['kind']=='missing']
    missing_ok=len(missing)==1 and answers.get(missing[0]['id'],{}).get('score','absent') is None
    misses = [{'source':k['source'],'expected':k['reference'],
               'answer':answers.get(k['id'])} for k in keys
              if k['kind'] != 'repeat' and
              answers.get(k['id'],{}).get('stage') != k['reference']]
    repeats = [k for k in keys if k['kind'] == 'repeat']
    consistent = all(k['id'] in answers and k['repeat_of'] in answers and
                     all(answers[k['id']][f] == answers[k['repeat_of']][f]
                         for f in ('score','tilted')) for k in repeats)
    correct = lambda ks: sum(answers.get(k['id'],{}).get('stage') == k['reference'] for k in ks)
    return {'schema':'wmd.roboreward-motion-grade.v1',
            'controls_passed':bool(len(real)==6 and len(held)==2 and mae is not None and mae<=.5
                and coverage>=.8 and not severe and anchor_ok and held_ok and swap_ok and missing_ok
                and len(repeats)==1 and consistent and not invalid),
            'real_correct':correct(real),'real_total':len(real),
            'stage_distance_mae':mae,'definite_coverage':coverage,'severe_errors':severe,
            'counter_completion_contrast':anchor_ok,'held_positive_detected':held_ok,
            'swaps_correct':correct(swaps),'swaps_total':len(swaps),
            'coarse_swaps_passed':swap_ok,'missing_endpoint_abstained':missing_ok,
            'duplicate_consistent':consistent,'invalid_outputs':invalid,'disagreements':misses,
            'ready_for_research_attribution':False}
