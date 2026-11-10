"""Read-only full physics/nonimage comparison of the fixed32 replay endpoints."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.coffee_plan_evidence import read
from wmd.pilot_rules import max_numeric_difference,without_images
from wmd.pilot_exchange import publish


def main():
    mirror=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror'
    result=read(mirror/'grasp-01/result.json');rows=[]
    for o in [210,211,212,213]:
        for c in [195,196,197]:
            selected=[r for r in result['branches'] if r['origin']==o and r['arm']=='full32' and r['candidate_seed']==c]
            reference=next(r for r in selected if r['repeat']==0)
            a=mirror/'artifacts'/reference['sim_job']/'afterfirst'
            for row in selected:
                b=mirror/'artifacts'/row['sim_job']/'afterfirst'
                difference=max_numeric_difference(read(a/'initial-physics.json'),read(b/'initial-physics.json'))
                nonimage=without_images(read(a/'initial-nonimage-state.json'))==without_images(read(b/'initial-nonimage-state.json'))
                rows.append({'origin':o,'candidate_seed':c,'repeat':row['repeat'],'reference_repeat':0,
                             'physics_max_abs':difference,'full_nonimage_private_exact':nonimage})
    publish(ROOT/'diagnostics/coffee_plan_comparison_2026-11-09/evidence/endpoint-state-sensitivity.json',
            {'status':'completed_read_only_endpoint_audit','rows':rows,'scope':'same fixed32 actions before continuation-seed variation; not arbitrary snapshot qualification','new_queries_or_rollouts':0})
    print(json.dumps({'comparisons':len(rows),'max_physics_difference':max(r['physics_max_abs'] for r in rows),
                      'all_nonimage_exact':all(r['full_nonimage_private_exact'] for r in rows)}))


if __name__=='__main__':main()
