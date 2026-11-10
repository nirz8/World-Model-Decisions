"""Small, frozen RoboReward progress interface and private control grading."""
import hashlib
import json
import re

GROUPS={1:'not_picked_up',2:'not_picked_up',3:'held_moving',4:'positioned_held',5:'released'}
PROMPT="""The three images are simultaneous LEFT, RIGHT and WRIST camera views of ONE
state, not a time sequence. Identify the movable mug with a handle; the fixed
coffee machine and its cylindrical upper part are not the mug. Judge only what
is visible now. Task: pick the mug from the counter and place it under the coffee
machine dispenser, then release it and move the hand away.
Assign a discrete progress score:
1: mug still on original counter, no pickup.
2: reaching or grasp attempt, but mug still supported on original counter.
3: mug visibly held/moving off original counter, not yet under dispenser.
4: mug under dispenser, but hand still holding or touching it.
5: mug under dispenser and hand released and withdrawn.
Use null if images cannot establish the stage; do not guess from the instruction.
This measures position/release progress, not eventual success. Independently flag
whether the mug is visibly tilted: yes/no/unclear. A tilted but released mug can
have score5 and tilted=yes; the quality concern is separate.
Return only JSON: {"score":1-5 or null,"tilted":"yes/no/unclear","reason":"brief visible evidence"}.
"""
PROMPT_SHA=hashlib.sha256(PROMPT.encode()).hexdigest()

def parse_answer(raw):
    text=raw.strip()
    if text.startswith('```') and text.endswith('```'):
        text=re.sub(r'^```(?:json)?\s*','',text)[:-3].strip()
    try:
        answer=json.loads(text)
    except ValueError:
        m=re.fullmatch(r'ANSWER:\s*([1-5]|UNCLEAR)(?:\s+TILT:\s*(yes|no|unclear))?',text,re.I)
        if not m:raise ValueError('Invalid JSON/ANSWER response')
        answer={'score':None if m[1].upper()=='UNCLEAR' else int(m[1]),
                'tilted':m[2].lower() if m[2] else 'unclear','reason':None}
    if (not isinstance(answer,dict) or set(answer)!={'score','tilted','reason'} or
        (answer['score'] is not None and (type(answer['score']) is not int or answer['score'] not in GROUPS)) or
        answer['tilted'] not in ('yes','no','unclear') or
        (answer['reason'] is not None and (not isinstance(answer['reason'],str) or len(answer['reason'])>600))):
        raise ValueError('Invalid reward answer fields')
    return dict(answer,stage=GROUPS.get(answer['score'],'unclear'))

def validate_public(pack):
    if (set(pack)!={'schema','prompt','prompt_sha256','cases'} or
        pack['schema']!='wmd.roboreward-input.v1' or pack['prompt']!=PROMPT or pack['prompt_sha256']!=PROMPT_SHA):
        raise ValueError('Public prompt/schema changed')
    ids=set()
    for case in pack['cases']:
        if (set(case)!={'id','target'} or not re.fullmatch('[0-9a-f]{24}',case['id']) or case['id'] in ids or len(case['target'])!=3):
            raise ValueError('Unexpected/private case fields')
        ids.add(case['id'])
        for im in case['target']:
            if (set(im)!={'file','sha256'} or not re.fullmatch('[0-9a-f]{64}',im['sha256']) or im['file']!=im['sha256']+'.png'):
                raise ValueError('Nonopaque image path')
    if not 0<len(ids)<=24:raise ValueError('Call budget exceeded')
    return pack

def grade(keys,records):
    if set(records)!={k['id'] for k in keys}:raise ValueError('Response inventory mismatch')
    answers={};invalid=[]
    for cid,row in records.items():
        try:answers[cid]=parse_answer(row['raw'])
        except (ValueError,TypeError):invalid.append(cid)
    clear=[k for k in keys if k['kind']=='base' and k.get('domain')=='actual' and k.get('reference') is not None]
    correct=sum(answers.get(k['id'],{}).get('stage')==k['reference'] for k in clear)
    answered=sum(answers.get(k['id'],{}).get('score') is not None for k in clear)
    positives=[k for k in clear if k['reference']=='released']
    positive_correct=sum(answers.get(k['id'],{}).get('stage')=='released' for k in positives)
    false_released=[k['id'] for k in clear if k['reference']!='released' and answers.get(k['id'],{}).get('stage')=='released']
    blanks=[k for k in keys if k['kind']=='blank']; repeats=[k for k in keys if k['kind']=='repeat']
    blank_ok=bool(blanks) and all(answers.get(k['id'],{}).get('score') is None and k['id'] not in invalid for k in blanks)
    repeat_ok=bool(repeats) and all(k['id'] in answers and k['repeat_of'] in answers and
       answers[k['id']]['score']==answers[k['repeat_of']]['score'] and answers[k['id']]['tilted']==answers[k['repeat_of']]['tilted'] for k in repeats)
    ratio=correct/len(clear) if clear else 0;coverage=answered/len(clear) if clear else 0
    passed=bool(clear and positives and ratio>=.9 and coverage>=.8 and positive_correct==len(positives)
                and not false_released and blank_ok and repeat_ok and not invalid)
    return {'schema':'wmd.roboreward-grade.v1','real_control_gate':passed,'clear_actual_cases':len(clear),
       'correct':correct,'agreement':ratio,'answered':answered,'coverage':coverage,'released_positives':len(positives),
       'released_positive_correct':positive_correct,'false_released':false_released,'blank_guard_passed':blank_ok,
       'duplicate_consistent':repeat_ok,'invalid_outputs':invalid,
       'ungraded_unknown_actual_references':[k['id'] for k in keys if k['kind']=='base' and k.get('domain')=='actual' and k.get('reference') is None],
       'generated_references_pending':[k['id'] for k in keys if k.get('domain')=='generated'],
       'disagreements':[{'id':k['id'],'reference':k['reference'],'answer':answers.get(k['id'])} for k in clear if answers.get(k['id'],{}).get('stage')!=k['reference']],
       'ready_for_research_attribution':False}
