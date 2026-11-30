"""Rebuild each three-view camera input on CPU and grade the saved scores."""
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]/'outputs/grasp_views_2026-11-22'
INPUT = BASE/'input'
PLANS = (195,196,197)
SEEDS = (405,406,407)
VIEWS = (('wrist', 'future_wrist_image'), ('left','future_image'), ('right','future_image2'))


def read(path):
    return json.loads(path.read_text())


def load(path):
    with np.load(path,allow_pickle=False) as z:
        return {k:z[k] for k in z.files}


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def bf16(a):
    raw = np.ascontiguousarray(a,dtype=np.float32).view(np.uint32)
    return ((raw + 0x7fff + ((raw>>16)&1)) & np.uint32(0xffff0000)).view(np.float32)


def reconstruct_video(plan, mask, family, video, predicted, recorded):
    modified = video.copy()
    for idx,(_,key) in enumerate(VIEWS):
        select = bool(mask & (1<<idx))
        if family=='exchange':
            donor = {195:197,197:195}[plan] if select else plan
            pixels = recorded[donor][key]
        else:
            pixels = recorded[plan][key] if select else predicted[plan][key]
        # Four temporal copies per named view, per the official 41-frame layout.
        start = (25,29,33)[idx]
        normalized = bf16(bf16(pixels.astype(np.float32)/127.5)-1.0)
        modified[:,:,start:start+4] = normalized.transpose(2,0,1)[None,:,None]
    return digest(modified)


def audit():
    for name,h in read(BASE/'freeze.json').items():
        assert hashlib.sha256((BASE/name).read_bytes()).hexdigest()==h
    actual = {p:load(INPUT/f'{p}-actual.npz') for p in PLANS}
    prediction = {p:load(INPUT/str(p)/'candidate.npz') for p in PLANS}
    reference = {p:np.load(INPUT/f'{p}-actual.npy') for p in PLANS}
    anchors = read(INPUT/'checks.json')
    table = {}
    replays = 0
    for gpu in (2,3):
        status = read(BASE/f'job-{gpu}.json')
        assert status['state']=='succeeded'
        out = BASE/f'result-{gpu}'
        rows = read(out/'completed.json')
        assert len(rows)==48
        views = {p:load(out/f'context-{p}.npz')['video'] for p in (196,{2:195,3:197}[gpu])}
        for row in rows:
            fam,mask,p,seed = (row[k] for k in ('family','mask','plan','seed'))
            key = fam,mask,p,seed
            assert key not in table
            assert row==read(out/(row['tag']+'.json'))
            assert row['video_sha256']==reconstruct_video(p,mask,fam,views[p],prediction,actual)
            artifact = load(out/row['input_file'])
            latent = artifact['input']
            expected = reference[p].copy()
            expected[:,:,7:10] = artifact['encoded_cameras']
            np.testing.assert_array_equal(expected,latent)
            value_frame = load(out/(row['tag']+'.npz'))['value_frame']
            assert np.isfinite(latent).all() and np.isfinite(value_frame).all()
            assert abs((value_frame.mean(dtype=float)+1)/2-row['value'])<1e-6
            if row['anchor']:
                saved=anchors[f"{row['anchor']}-{p}-{seed}"]
                output=np.concatenate((latent[:,:,:10],value_frame[:,:,None]),axis=2)
                assert row['value']==saved['value'] and digest(output)==saved['output']
                replays+=1
            table[key]=row['value']
    assert replays==24 and len(table)==96
    for mask in (1,2,4,7):
        for seed in SEEDS:
            table['exchange',mask,196,seed]=table['subset',7,196,seed]
    expected={(fam,m,p,s) for fam,masks in [('subset',range(8)),('exchange',(1,2,4,7))]
              for m in masks for p in PLANS for s in SEEDS}
    assert set(table)==expected
    return table


def summarize(table, family, mask):
    by_seed=[]
    for seed in SEEDS:
        scores={p:table[family,mask,p,seed] for p in PLANS}
        by_seed.append(dict(seed=seed,scores=scores,winner=max(PLANS,key=scores.get),gap=scores[197]-scores[195]))
    means={p:float(np.mean([r['scores'][p] for r in by_seed])) for p in PLANS}
    return dict(views=[v for i,(v,_) in enumerate(VIEWS) if mask&(1<<i)],by_seed=by_seed,
                means=means,winner=max(PLANS,key=means.get),gap=means[197]-means[195])


if __name__=='__main__':
    table=audit()
    subsets={m:summarize(table,'subset',m) for m in range(8)}
    swaps={m:summarize(table,'exchange',m) for m in (1,2,4,7)}
    effects={v:[dict(other_recorded=subsets[m]['views'],
                     margin_change=subsets[m|bit]['gap']-subsets[m]['gap'])
                for m in range(8) if not m&bit] for (v,_),bit in zip(VIEWS,(1,2,4))}
    report=dict(positive_gap='score(197 miss) minus score(195 pickup)',subsets=subsets,
                recorded_exchanges=swaps, effects=effects, value_calls=96, exact_anchor_outputs=24,
                new_task_trials=0, independent_starts=1, jobs={gpu:read(BASE/f'job-{gpu}.json') for gpu in (2,3)})
    (HERE/'results.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    for fam,cells in [('subset',subsets),('exchange',swaps)]:
        for m,x in cells.items():
            print(fam,m,x['views'],x['winner'],[r['winner'] for r in x['by_seed']],round(x['gap'],7))
