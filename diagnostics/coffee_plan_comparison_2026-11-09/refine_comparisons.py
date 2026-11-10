"""Legible post-outcome captions; preserve all primary review pixels and labels."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_evidence import read
from wmd.pilot_exchange import publish


def main():
    from PIL import Image,ImageDraw
    output=ROOT/'outputs/coffee_plan_final_2026-11-09/grasp-01'
    completed=read(output/'completed-comparison.json');records=[]
    for origin in [210,211,212,213]:
        old=output/f'origin{origin}-wrist-comparison.png'
        with Image.open(old) as source:
            im=source.copy();draw=ImageDraw.Draw(im);draw.rectangle((0,0,672,99),fill='white')
            draw.text((8,6),f'Start {origin}: current / predicted +32 / actual +32 wrist views',fill='black')
            draw.text((8,24),'Post-outcome illustration. Measurements below are private analyst diagnostics.',fill='black')
            for column,candidate in enumerate([195,196,197]):
                outcomes=completed['analysis']['summary']['origins'][str(origin)]['candidate_outcomes'][str(candidate)]
                draw.text((column*224+8,50),f'Plan {candidate}',fill='black')
                draw.text((column*224+8,70),f'Task successes: {sum(outcomes)}/3',fill='black')
            new=output/f'origin{origin}-comparison.png'
            if new.exists():raise FileExistsError(new)
            im.save(new)
        records.append({'path':str(new.relative_to(ROOT)),'sha256':sha256_file(new),'original_sha256':sha256_file(old),
                        'same_image_panels':True,'only_header_captions_changed':True})
    publish(output/'wrist-comparison-illustrations.json',{'figures':records,'primary_judgments_changed':False})
    print(json.dumps({'figures':records}))


if __name__=='__main__':main()
