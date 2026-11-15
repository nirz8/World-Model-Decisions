"""Package exact saved prefixes/states and freeze all three physical alternatives."""
import gzip,json,shutil,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.mug_release_opportunity import ORIGINS,GRASPS,PLANS,case_id,action_arrays,require_protocol

cfg=json.loads((ROOT/'configs/mug-release-opportunity-2026-11-16.json').read_text());require_protocol(cfg)
base=ROOT/'outputs/mug_release_opportunity_2026-11-16';incoming=base/'input';incoming.mkdir()
(incoming/'protocol.json').write_text(json.dumps(cfg,indent=2)+'\n');rows=[]
for o in ORIGINS:
    for grasp in GRASPS:
        cid=case_id(o,grasp);src=ROOT/'outputs/placement_repair_2026-11-15/mirror/artifacts'/f'pr01-{cid}-r0'
        ep=json.loads((src/'episode.json').read_text());assert ep['completed']
        steps=[json.loads(x) for x in (src/'steps.jsonl').read_text().splitlines()]
        actions=np.array([x['actual_action'][:7] for x in steps[:384]],dtype=np.float64);assert actions.shape==(384,7)
        dest=incoming/'cases'/cid;dest.mkdir(parents=True)
        for count in (0,96,192,384):
            ref=dest/'references'/str(count);ref.mkdir(parents=True)
            shutil.copytree(src/'states'/str(count),ref/'state')
            shutil.copytree(src/ep['observations'][str(count)]['folder'],ref/'observation')
        with gzip.open(src/'states/384/initial-private-state.json.gz','rt') as f:state=json.load(f)
        frame=state['controllers']['0:right']['origin_ori'];outward=ep['frozen_geometry']['outward']
        np.savez_compressed(dest/'prefix.npz',actions=actions)
        digests={};tails=[]
        for plan in PLANS:
            decision,tail=action_arrays(plan,outward,frame)
            np.savez_compressed(dest/('decision-'+plan+'.npz'),actions=np.asarray(decision,dtype=np.float64))
            digests[plan]=sha256_file(dest/('decision-'+plan+'.npz'));tails.append(tail)
        assert tails[0]==tails[1]==tails[2];np.savez_compressed(dest/'tail.npz',actions=np.asarray(tails[0],dtype=np.float64))
        manifest={'id':cid,'origin':o,'grasp':grasp,'source_job':src.name,'source_episode_sha256':sha256_file(src/'episode.json'),
            'source_steps_sha256':sha256_file(src/'steps.jsonl'),'prefix_sha256':sha256_file(dest/'prefix.npz'),'tail_sha256':sha256_file(dest/'tail.npz'),
            'decision_sha256':digests,'outward':outward,'frame':frame,'decision_input_digest':ep['observations']['384']['manifest']['digest']}
        (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');rows.append(manifest)
(base/'source-ledger.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps({'states':len(rows),'new_primary_branches':24,'exact_replays':2,'new_model_calls':0,'input_bytes':sum(p.stat().st_size for p in incoming.rglob('*') if p.is_file())}))
