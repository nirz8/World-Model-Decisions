"""On archived development views, translate block and post together and inspect frozen rankings."""
import numpy as np

from forecast import (HERE, OLD, PLANS, TRAIN, before_action, best, command_pair,
                      freeze, initial, parts, read, restore, score)


def main():
    model=read(HERE/"model.json")
    grid_mm=np.arange(0,52.01,.25)
    rows=[]
    for i in TRAIN:
        dirs=[OLD/"pilot01/results"/f"{i}-{p}-0" for p in PLANS]
        marks,sign,_,x,_=initial(dirs[0],[np.load(d/"commands.npy")[:32] for d in dirs])
        starts=np.array(marks)
        switches={"command":[],"command_fit":[]}
        prior={}
        disagreements=[]
        for offset in grid_mm:
            moved=starts.copy()
            moved[:,1]+=sign*offset/1000-starts[:2,1].mean()
            features=x.copy()
            features[1]=offset/50
            recipe=before_action(moved,"left" if sign==1 else "right")
            cmd=command_pair(recipe)
            corrected=restore(parts(cmd,sign)+features@model["command_residual"],sign)
            winners=dict(command=recipe["choices"]["command"],
                         command_fit=best({p:score(m,moved[2]) for p,m in zip(PLANS,corrected)}))
            for key,v in winners.items():
                if v!=prior.get(key):
                    switches[key].append([float(offset),v])
            prior=winners
            if len(set(winners.values()))>1:
                disagreements.append(float(offset))
        rows.append(dict(development_origin=i, grid_transitions_mm=switches,disagreement_offsets_mm=disagreements))
    freeze(HERE/"boundary.json",rows)
    for r in rows:
        d=r["disagreement_offsets_mm"]
        print(r["development_origin"],r["grid_transitions_mm"],(min(d),max(d)) if d else None)


if __name__=="__main__":
    main()
