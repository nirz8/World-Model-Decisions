"""Compare cached unfinished plans against fresh proposals; no action replay."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate
from wmd.pilot_exchange import publish


def main():
    import numpy as np
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    report={'scope':'post-hoc cached-command inspection; no new inference or replay',
            'checked_at_utc':datetime.now(timezone.utc).isoformat(),'origins':{},
            'old_tail_success_measured':False,
            'coordinate_note':'raw denormalized first translation command coordinate; sums are not measured TCP displacement',
            'hypothesis':'Replanning may replace an unfinished approach with withdrawal; a controlled execution comparison is needed.'}
    base=ROOT/'outputs/contact_followup_2026-11-08/contact-02/mirror'
    for run in sorted(base.glob('origin*')):
        result=json.loads((run/'result.json').read_text())
        identity,origin=next(iter(result['origins'].items()))
        prior=origin['prefix_chunks'][-1]
        assert prior['receipt']['total_actions']==240 and prior['receipt']['steps_executed']==16
        old,old_manifest=read_candidate(run/'candidates'/prior['candidate'],prior['manifest']['input_digest'])
        tail=old['actions'][16:32]
        row={'prior_query_action':224,'new_query_action':240,'comparison_execution_steps':16,
             'prior_candidate_digest':old_manifest['digest'],
             'old_tail_translation_command_sums':tail[:,:3].sum(axis=0).tolist(),'fresh_candidates':{},
             'source_result_sha256':sha256_file(run/'result.json')}
        for seed,proposal in origin['proposals'].items():
            fresh,manifest=read_candidate(run/'candidates'/proposal['candidate'],proposal['manifest']['input_digest'])
            head=fresh['actions'][:16]
            row['fresh_candidates'][seed]={
                'candidate_digest':manifest['digest'],'translation_command_sums':head[:,:3].sum(axis=0).tolist(),
                'maximum_action_difference_per_coordinate':np.abs(tail-head).max(axis=0).tolist(),
                'first_translation_coordinate_sum_changes_sign':bool(float(tail[:,0].sum())*float(head[:,0].sum())<0)}
        row['observed_fresh_branch_outcomes']={str(c):[b['success'] for b in result['branches'] if b['candidate_seed']==c] for c in [195,196,197]}
        report['origins'][identity]=row
    report['reversal_origins']=[int(o) for o,r in report['origins'].items() if all(c['first_translation_coordinate_sum_changes_sign'] for c in r['fresh_candidates'].values())]
    report['nonreversal_origins']=[int(o) for o,r in report['origins'].items() if not any(c['first_translation_coordinate_sum_changes_sign'] for c in r['fresh_candidates'].values())]
    publish(a.output,report)
    print(json.dumps({k:report[k] for k in ['reversal_origins','nonreversal_origins','old_tail_success_measured']}))


if __name__=='__main__':main()
