"""Compare actual and pre-action predicted bypass-relative motion on the eight mirrors."""
import json
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/"outputs"/HERE.name


def extract(entry,p):
    d=OUT/"rollouts/results"/f"{entry['origin']}-{p}-0"
    result=json.loads((d/"result.json").read_text())
    s=entry["sign"]
    reflect=np.array([1,s,1])
    commands=np.load(d/"commands.npy")[:,:3]
    forward=commands[32]/np.linalg.norm(commands[32])
    up=commands[80]/np.linalg.norm(commands[80])
    frame=np.stack([forward,np.cross(up,forward),up],axis=1)
    commands=(commands@frame)*reflect*12.5
    predicted_y=s*1000*np.mean([np.array(v["poses"]["both"][0 if p=="tight" else 1]).mean(axis=0)[1] for v in entry["samples"]])
    actual_y=s*1000*np.array(result["endpoint"]["truth"]).mean(axis=0)[1]
    block_y=s*1000*np.array([t["block"][1] for t in result["trace"]])
    pad_y=s*1000*np.array([t["pad"][1] for t in result["trace"]])
    return commands,predicted_y,actual_y,block_y,pad_y,result["first_touch"]


def main():
    rows=json.loads((OUT/"sealed-choices.json").read_text())["rows"]
    pairs=[]
    for a,b in zip(rows[::2],rows[1::2]):
        item={"origins":[a["origin"],b["origin"]]}
        for p in ("tight","wide"):
            c,y,h,block,pad,t=extract(a,p)
            cc,yy,hh,other_block,other_pad,tt=extract(b,p)
            delta=abs(block-other_block)
            item[p]=dict(predicted_endpoint_y_mm=[y,yy],real_endpoint_y_mm=[h,hh],first_contacts=[t,tt],
                         initial_eight_command_difference_mm=(c[:8]-cc[:8]).sum(axis=0).tolist(),
                         max_command_difference_after_eight_mm=float(np.max(abs(c[8:]-cc[8:]))),
                         first_pad_gap_over_one_mm=next((i for i,v in enumerate(abs(pad-other_pad),1) if v>1),None),
                         first_block_gap_over_five_mm=next((i for i,v in enumerate(delta,1) if v>5),None))
        pairs.append(item)
    (HERE/"mirrors.json").write_text(json.dumps(pairs,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main()
