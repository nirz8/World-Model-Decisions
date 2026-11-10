"""Transfer fixed judgments by identical picture pixels, without opening private mappings."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_review import answer,validate_public
from wmd.core import digest
from wmd.pilot_exchange import publish
from review_origin import fingerprint


def main():
    by_picture={};sources=[]
    for o in [210,211,212,213]:
        base=ROOT/'outputs/coffee_plan_interim_2026-11-09'/f'origin{o}-geometry'
        public=json.loads((base/'public-pack.json').read_text());judged=json.loads((base/'assistant-judgments.json').read_text())
        if (digest({k:v for k,v in public.items() if k!='digest'})!=public['digest'] or
                judged['pack_sha256']!=public['digest'] or set(judged['items'])!={i['id'] for i in public['items']}):
            raise ValueError('Interim judgment/pack identity mismatch')
        for item in public['items']:
            path=base/item['image'];value=answer(judged['items'][item['id']])
            if sha256_file(path)!=item['sha256'] or fingerprint(path)!=item['visual_fingerprint']:
                raise ValueError('Interim picture changed')
            existing=by_picture.get(item['visual_fingerprint'])
            if existing is not None and existing['label']!=value['label']:
                raise ValueError('Identical pictures received conflicting labels')
            by_picture[item['visual_fingerprint']]=value
        sources.append({'origin':o,'judgments_sha256':sha256_file(base/'assistant-judgments.json'),
                        'public_pack_sha256':public['digest'],'fixed_at_utc':judged['fixed_at_utc']})
    review=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/geometry-review'
    public=json.loads((review/'public-pack.json').read_text());validate_public(public,review)
    items={}
    for item in public['items']:
        key=fingerprint(review/item['image'])
        if key not in by_picture:raise ValueError('Final public picture has no identical reviewed image')
        items[item['id']]=by_picture[key]
    result={'schema_version':'wmd.coffee-event-judgments.v1','pack_sha256':public['digest'],
            'reviewer':'assistant-vision-exploratory','items':items,'source_interim_judgments':sources,
            'transfer_rule':'exact RGB pixels of current and future panels; only anonymous text header differs',
            'private_mapping_used_for_transfer':False,'terminal_outcome_fields_read_before_fixing_judgments':False,
            'baseline_familiarity_and_operational_timing_exposure':True,'independent_blind_review_claimed':False}
    publish(review/'assistant-judgments.json',result)
    print(json.dumps({'fixed_items':len(items),'pack_sha256':public['digest']}))


if __name__=='__main__':main()
