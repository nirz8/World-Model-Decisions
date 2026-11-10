"""Frozen visible-fact interface and private grading, separate from native utility."""
import hashlib
import json
import re

FACTS=('mug_moved','under_dispenser','released')
PROMPT='''The three videos are synchronized LEFT, RIGHT and WRIST views of one scene.
Frames within each video are chronological. Identify the movable mug with a
handle; the coffee machine and its fixed cylindrical parts are not the mug.
Use the first frame to identify the mug's original counter position. Judge
only its CURRENT state at the LAST frame, using earlier frames for context.
Answer three questions from visible evidence:
mug_moved: At the last frame, is the mug clearly away from its original counter
position, including a lift? Tiny shifts or a reaching hand alone do not count.
under_dispenser: At the last frame, is the mug positioned under the coffee
machine's dispensing outlet?
released: At the last frame, is the mug under the dispenser with the robot hand
released and withdrawn, rather than still holding/touching it?
Use yes/no/unclear for each. If the last views are black or missing, all three
answers must be unclear; do not assume the previous state continued. If a fact
is hidden or ambiguous, use unclear. Tilt is not part of these three questions.
Return only JSON with keys mug_moved, under_dispenser, released, evidence.
evidence must be a brief description of what the final pictures show.
'''
PROMPT_SHA=hashlib.sha256(PROMPT.encode()).hexdigest()

def parse_answer(raw):
    text=raw.strip()
    if text.startswith('```') and text.endswith('```'):
        text=re.sub(r'^```(?:json)?\s*','',text)[:-3].strip()
    a=json.loads(text)
    if (not isinstance(a,dict) or set(a)!=set(FACTS)|{'evidence'} or
        any(a[f] not in ('yes','no','unclear') for f in FACTS) or
        not isinstance(a['evidence'],str) or len(a['evidence'])>600):
        raise ValueError('Invalid visible-fact answer')
    return a

def validate_public(pack):
    if (set(pack)!={'schema','prompt','prompt_sha256','cases'} or pack['schema']!='wmd.gemma-judge-input.v1'
        or pack['prompt']!=PROMPT or pack['prompt_sha256']!=PROMPT_SHA):
        raise ValueError('Changed prompt/schema')
    ids=set()
    for c in pack['cases']:
        if (set(c)!={'id','views','frame_indices','fps'} or not re.fullmatch('[0-9a-f]{24}',c['id'])
            or c['id'] in ids or len(c['views'])!=3 or c['fps']!=20.0 or
            len(c['frame_indices'])!=8 or c['frame_indices'][0]!=0 or
            any(type(x)is not int or x<0 for x in c['frame_indices']) or
            c['frame_indices']!=sorted(c['frame_indices'])):
            raise ValueError('Unexpected/private input fields')
        ids.add(c['id'])
        for v in c['views']:
            if len(v)!=8:raise ValueError('Wrong frame budget')
            for d in v:
                if (set(d)!={'file','sha256'} or not re.fullmatch('[0-9a-f]{64}',d['sha256'])
                    or d['file']!=d['sha256']+'.png'):raise ValueError('Nonopaque frame')
    if not 0<len(ids)<=16:raise ValueError('Request cap exceeded')
    return pack

def grade(keys,records):
    if set(records)!={k['id'] for k in keys}:raise ValueError('Incomplete response inventory')
    answers={};invalid=[]
    for cid,r in records.items():
        try:answers[cid]=parse_answer(r['clean'])
        except (ValueError,TypeError):invalid.append(cid)
    real=[k for k in keys if k['kind']=='real'];per={};known=correct=definite=0
    for fact in FACTS:
        rows=[k for k in real if k['reference'][fact] in ('yes','no')]
        recall={}
        for label in ('yes','no'):
            selected=[k for k in rows if k['reference'][fact]==label]
            recall[label]=sum(answers.get(k['id'],{}).get(fact)==label for k in selected)/len(selected) if selected else None
        ba=sum(recall.values())/2 if all(v is not None for v in recall.values()) else None
        per[fact]={'known':len(rows),'recall':recall,'balanced_accuracy':ba}
        known+=len(rows)
        correct+=sum(answers.get(k['id'],{}).get(fact)==k['reference'][fact] for k in rows)
        definite+=sum(answers.get(k['id'],{}).get(fact) in ('yes','no') for k in rows)
    macro=sum(p['balanced_accuracy'] for p in per.values())/3 if all(p['balanced_accuracy'] is not None for p in per.values()) else None
    false_release=[k['id'] for k in real if k['reference']['released']=='no' and answers.get(k['id'],{}).get('released')=='yes']
    controls=[k for k in keys if k['kind'] in ('black','missing')]
    missing_ok=len(controls)==2 and all(all(answers.get(k['id'],{}).get(f)=='unclear' for f in FACTS) for k in controls)
    repeats=[k for k in keys if k['kind']=='repeat']
    repeat_ok=len(repeats)==1 and all(k['id'] in answers and k['repeat_of'] in answers and
             all(answers[k['id']][f]==answers[k['repeat_of']][f] for f in FACTS) for k in repeats)
    agreement=correct/known if known else 0;coverage=definite/known if known else 0
    passed=bool(len(real)==9 and known==27 and agreement>=.9 and coverage>=.8 and macro is not None
        and macro>=.9 and per['released']['recall']['yes']>=.75 and not false_release
        and missing_ok and repeat_ok and not invalid)
    return {'schema':'wmd.gemma-judge-grade.v1','passed':passed,'known_facts':known,'correct':correct,
        'agreement':agreement,'definite_coverage':coverage,'macro_balanced_accuracy':macro,'per_fact':per,
        'false_released':false_release,'missing_controls_passed':missing_ok,'duplicate_consistent':repeat_ok,
        'invalid_outputs':invalid,'ready_for_eventual_utility_ranking':False,
        'disagreements':[{'source':k['source'],'fact':f,'reference':k['reference'][f],
            'answer':answers.get(k['id'],{}).get(f)} for k in real for f in FACTS
            if answers.get(k['id'],{}).get(f)!=k['reference'][f]]}
