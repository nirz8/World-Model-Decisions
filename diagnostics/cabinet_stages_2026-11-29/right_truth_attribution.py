"""Locate failures between predicting physical effects, reading the images and ranking the wrists."""
import numpy as np
from evaluate import HERE,read,dump
from late_evaluate import FIT,OPTIONS,current,score,truth
from right_challenge import PHASE
from right_grid_augment import base

def grade():
    ids,items,grid,grid_records=base()
    labels,physics,_=map(np.stack,zip(*(truth(s) for s in ids)))
    vals=read(HERE/(PHASE+"-results.json"))
    assert [v["seed"] for v in vals["rows"]]==ids
    real=np.array([r["measured"] for r in vals["rows"]]);records=read(HERE/(PHASE+"-forecast-choices.json"))
    direct=read(HERE/(PHASE+"-choices.json"))
    corrected=np.array([records[str(s)]["corrected"]["properties"] for s in ids])
    fixture=np.array([s["fixture"] for s in items])
    broad=np.array([direct[str(s)]["direct_scores"] for s in ids]);idx=np.arange(len(ids))
    raw=np.array([records[str(s)]["five"]["properties"] for s in ids])
    true_mean=physics.mean(1,keepdims=True)
    raw_mean=raw.mean(1,keepdims=True)
    scenarios={"exact":physics,"recorded":real,"calibrated":corrected,
               "raw_mean_of_seeds":raw,"raw_action_difference_removed":np.repeat(raw_mean,2,axis=1),
               "raw_with_true_shared_mean":raw-raw_mean+true_mean,
               "raw_with_true_action_difference":raw_mean+physics-true_mean}
    for source,props in (("calibrated",corrected),("recorded",real)):
        for j,feature in enumerate(("opening","grip","fridge")):
            x=props.copy();x[:,:,j]=physics[:,:,j];scenarios[source+"_with_exact_"+feature]=x
    summaries={};winners={}
    with np.load(FIT) as f:
        for name,ds in (("original_direct",broad),("depth_direct",grid)):
            methods={}
            for m,props in scenarios.items():
                margins=score(f["w_recorded"],ds,props,fixture);choose=(margins<0).astype(int)
                methods[m]=int(labels[idx,choose].sum());winners[(name,m)]=choose
            summaries[name]=methods
    rows=[]
    for i,s in enumerate(ids):
        if labels[i].sum()!=1:continue
        rows.append(dict(seed=s,half=grid_records[str(s)]["half"],winner=OPTIONS[labels[i].argmax()],
                         direct=direct[str(s)]["direct"],depth_direct=grid_records[str(s)]["grid_direct"],
                         measured=real[i].tolist(),exact=physics[i].tolist(),calibrated=corrected[i].tolist(),
                         choices={a:{m:OPTIONS[winners[(a,m)][i]] for m in scenarios} for a in summaries}))
    out=dict(n=len(ids),attainable=int(labels.max(1).sum()),completions=summaries,sole_winners=rows)
    dump(HERE/(PHASE+"-truth-attribution.json"),out)
    print(summaries)
if __name__=="__main__":grade()
