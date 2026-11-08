"""Verify candidate commands and images in audited contact-pilot exports."""
import argparse
import html
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate
from wmd.comparison import paired_interval, summarize_origin
from wmd.contact_decisions import validate_prefix
from wmd.observation_bundle import IMAGES, KEYS, read_bundle
from wmd.pilot_exchange import publish
from analyze_comparison_bank import sensitivity


def read(path):
    return json.loads(Path(path).read_text())


def analyze_origin(run):
    import itertools
    import numpy as np
    result, specification = read(run / 'result.json'), read(run / 'run.json')
    protocol = specification['protocol']
    identity, origin = next(iter(result['origins'].items()))
    rows = result['branches']
    if len(result['origins']) != 1 or len(rows) != 9 or not read(run/'audit.json')['audited']:
        raise ValueError('Wrong or unaudited exported origin inventory')
    expected = {(int(identity), c, s) for c in [195,196,197] for s in [195,196,197]}
    addresses = [(r['origin'],r['candidate_seed'],r['continuation_seed']) for r in rows]
    if len(set(addresses)) != 9 or set(addresses) != expected:
        raise ValueError('Missing or substituted branch')
    verified = 0

    def commands(chunk):
        nonlocal verified
        path=run/'candidates'/chunk['candidate']
        arrays, manifest = read_candidate(path,read(path/'manifest.json')['input_digest'])
        if manifest['digest'] != chunk['candidate_digest']:
            raise ValueError('Receipt/candidate content identity mismatch')
        actual = np.asarray([s['actual_action'][:7] for s in chunk['steps']])
        if not np.array_equal(actual,arrays['actions'][:chunk['steps_executed']]):
            raise ValueError('Actual commands differ from saved model candidate')
        verified += len(actual)

    for chunk in origin['prefix_chunks']:
        commands(chunk['receipt'])
    values = {s: origin['proposals'][str(s)]['manifest']['value'] for s in [195,196,197]} if origin['proposals'] else {}
    summary = summarize_origin(rows,[195,196,197],[195,196,197],values)
    summary.update(origin=int(identity),status=origin['status'],declared_branch_slots=9,
                   valid_starts=sum(r['valid_start'] for r in rows),
                   successful=sum(r['success'] is True for r in rows),
                   failed_at_original_horizon=sum(r['success'] is False for r in rows),
                   unknown_or_unavailable=sum(r['success'] is None for r in rows),
                   nominal32_images=sum(r['nominal32_image_available'] for r in rows),
                   early_candidate_successes=sum(r.get('valid_start',False) and r.get('success') is True and
                                                r.get('actions',500)<272 for r in rows),
                   prefix_success=origin.get('prefix_success'),
                   source_result_sha256=sha256_file(run/'result.json'),
                   source_audit_sha256=sha256_file(run/'audit.json'))
    if not origin['proposals']:
        summary['actual_candidate_commands_checked']=verified
        return summary
    prefix = read(run/f'prefixes/origin{identity}.json')
    validate_prefix(prefix,int(identity))
    anchor_initial,_=read_bundle(run/'observations'/origin['initial']['observation'])
    anchor,anchor_manifest=read_bundle(run/'observations'/origin['anchor']['observation'])
    arrays = {}
    for seed,proposal in origin['proposals'].items():
        arrays[seed],_=read_candidate(run/'candidates'/proposal['candidate'],anchor_manifest['digest'])
    summary['candidate_diversity']={f'{a}_vs_{b}':{
        'action_max_abs_per_coordinate':np.abs(arrays[a]['actions']-arrays[b]['actions']).max(axis=0).tolist(),
        'future_rgb_mae':{k:float(np.abs(arrays[a][k].astype(float)-arrays[b][k].astype(float)).mean())
                          for k in arrays[a] if k!='actions'}} for a,b in itertools.combinations(arrays,2)}
    summary['native_values']=values
    summary['sensitivity']=sensitivity(run,origin,[195,196,197])
    details=[]
    for row in rows:
        base=run/'artifacts'/row['sim_job']
        episode=read(base/'episode.json')
        for chunk in episode['chunks']:
            commands(chunk)
        current,_=read_bundle(run/'observations'/row['decision_observation'])
        initial_name=f'e{identity}-c{row["candidate_seed"]}-r{row["repeat"]}-obs0000'
        initial,_=read_bundle(run/'observations'/initial_name)
        for left,right,recorded in [(anchor_initial,initial,row['reset_check']['image_comparison'])]+(
                [(anchor,current,row['initial_check']['image_comparison'])] if 'image_comparison' in row['initial_check'] else []):
            delta={k:np.abs(left[k].astype(np.int16)-right[k].astype(np.int16)) for k in IMAGES}
            actual={'max_abs':max(int(d.max()) for d in delta.values()),
                    'changed_channels':sum(int(np.count_nonzero(d)) for d in delta.values()),
                    'proprio_exact':all(np.array_equal(left[k],right[k]) for k in KEYS if k not in IMAGES),
                    'views_distinct':all(not np.array_equal(right[a],right[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}
            if actual!=recorded:
                raise ValueError('Recomputed legal image/proprioception admission differs')
        task=[json.loads(line) for line in (base/'task-trace.jsonl').read_text().splitlines()]
        later=[t for t in task if t['episode_action_index']>240]
        details.append({'candidate_seed':row['candidate_seed'],'continuation_seed':row['continuation_seed'],
                        'valid_start':row['valid_start'],'success':row['success'],'actions':row['actions'],
                        'microwave_on_at_decision':task[239]['microwave_on'] if len(task)>=240 else None,
                        'stop_contact_in_first32':any(t['stop_contact'] for t in later[:32]),
                        'door_open_in_first32':any(t['door_open'] for t in later[:32]),
                        'first32_minimum_button_distance':min((t['gripper_stop_button_distance'] for t in later[:32]),default=None),
                        'nominal32_image_available':row['nominal32_image_available']})
    summary['branch_details']=details
    summary['actual_candidate_commands_checked']=verified
    return summary


def gallery(run, destination):
    """Analyst inspection only. Does not solicit or fabricate numerical judgments."""
    import numpy as np
    from PIL import Image, ImageDraw
    result=read(run/'result.json')
    identity,origin=next(iter(result['origins'].items()))
    if not origin['proposals']:
        return None
    destination.mkdir(parents=True,exist_ok=False)
    current,manifest=read_bundle(run/'observations'/origin['anchor']['observation'])
    rows=[]
    def triplet(images):
        strip=Image.new('RGB',(672,224),'white')
        for index,array in enumerate(images):strip.paste(Image.fromarray(array),(224*index,0))
        return strip.resize((1008,336))
    rows.append(('Current views at action240 (12 seconds)',triplet([np.flipud(current[k]) for k in IMAGES])))
    for seed,proposal in origin['proposals'].items():
        arrays,_=read_candidate(run/'candidates'/proposal['candidate'],manifest['digest'])
        rows.append((f'Candidate {seed}: predicted nominal32 future',triplet([arrays[k] for k in ['future_image','future_image2','future_wrist_image']])))
        branch=next(r for r in result['branches'] if str(r['candidate_seed'])==seed and r['continuation_seed']==195)
        if branch['valid_start'] and branch['nominal32_image_available']:
            actual,_=read_bundle(run/'observations'/branch['nominal_receipt']['observation'])
            rows.append((f'Candidate {seed}: actual32 at action272 (13.6 seconds)',triplet([np.flipud(actual[k]) for k in IMAGES])))
        else:
            rows.append((f'Candidate {seed}: actual32 unavailable; retain early-success/invalid record',Image.new('RGB',(1008,336),'#eeeeee')))
    image=Image.new('RGB',(1032,len(rows)*374+12),'white')
    draw=ImageDraw.Draw(image)
    for i,(caption,strip) in enumerate(rows):
        draw.text((12,i*374+12),caption,fill='black')
        image.paste(strip,(12,i*374+38))
    path=destination/'comparison.png'
    image.save(path)
    return str(path)


def analyze(runs):
    summaries={run.name:analyze_origin(run) for run in runs}
    complete=[s for s in summaries.values() if s['complete_primary_panel']]
    return {'scope':'fixed four-origin DGX later-decision pilot; descriptive, not population/native equivalence',
            'origins':summaries,'known_branches':sum(s['successful']+s['failed_at_original_horizon'] for s in summaries.values()),
            'successful':sum(s['successful'] for s in summaries.values()),
            'failed_at_horizon':sum(s['failed_at_original_horizon'] for s in summaries.values()),
            'unknown_or_unavailable':sum(s['unknown_or_unavailable'] for s in summaries.values()),
            'origins_with_different_observed_candidate_means':sum(s.get('observed_candidate_means_differ',False) for s in complete),
            'native_minus_uniform':paired_interval([s['native_mean']-s['uniform_mean'] for s in complete],20261108),
            'native_equivalence_qualified':False,'visual_information_absence_proven':False,
            'human_or_automated_scores_produced':False,'four_origins_imported':len(summaries)==4}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs',type=Path,nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    report=analyze(a.runs)
    publish(a.output,report)
    print(json.dumps({k:v for k,v in report.items() if k!='origins'}))


if __name__=='__main__':main()
