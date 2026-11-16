"""Outcome accounting and the prospective release qualification gate."""
import math
from numbers import Real
PLANS=('here','lower15','inward30')
def summarize(rows,origins,cfg):
    lookup={(r['origin'],r['plan']):r for r in rows}
    if len(lookup)!=len(rows):raise ValueError('Technical replays must not enter primary panel')
    panels=[]
    for origin in origins:
        group={p:lookup.get((origin,p)) for p in PLANS}
        complete=all(r is not None and r.get('valid') and type(r.get('success')) is bool for r in group.values())
        panels.append({'origin':origin,'complete':complete,'held':complete and all(r['held'] for r in group.values()),
          'outcomes':{p:None if r is None else r.get('success') for p,r in group.items()}})
    def accounting(selected):
        n=len(selected);fixed={p:sum(c['outcomes'][p] for c in selected) for p in PLANS};best=max(PLANS,key=fixed.__getitem__)
        ceiling=sum(any(c['outcomes'].values()) for c in selected)
        rescue=[c['origin'] for c in selected if any(c['outcomes'].values()) and not c['outcomes'][best]]
        result={'states':n,'fixed_successes':fixed,'best_fixed_plan':best,'best_fixed_successes':fixed[best],'ceiling_successes':ceiling,
          'uniform_success_rate':sum(fixed.values())/(3*n) if n else None,'rescues_above_best_fixed':len(rescue),'rescue_origins':rescue}
        for field,label in [('static_geometry_score','privileged_current_geometry'),('actual416_score','actual32_future'),('actual448_score','actual64_future')]:
            choices=[]
            for c in selected:
                group={p:lookup[c['origin'],p] for p in PLANS}
                if all(isinstance(r.get(field),Real) and not isinstance(r[field],bool) and math.isfinite(r[field]) for r in group.values()):
                    plan=max(PLANS,key=lambda p:group[p][field]);choices.append({'origin':c['origin'],'plan':plan,'success':group[plan]['success']})
            result[label]={'states':len(choices),'successes':sum(c['success'] for c in choices),'choices':choices,'privileged_analyst_only':True}
        return result
    all_bank=accounting([c for c in panels if c['complete']]);held=accounting([c for c in panels if c['held']])
    moving=[r for r in rows if r['plan']!='here'];known_motion=[r for r in moving if r.get('motion_error_m') is not None and r.get('motion_angle_deg') is not None]
    attained=sum(r['motion_error_m']<=cfg['motion_position_tolerance_m'] and r['motion_angle_deg']<=cfg['motion_rotation_tolerance_deg'] for r in known_motion)
    checks={'enough_held_origins':held['states']>=cfg['minimum_held_origins'],'enough_attained_motions':attained>=cfg['minimum_attained_moving_decisions'],
      'state_dependent_headroom':held['rescues_above_best_fixed']>=cfg['minimum_rescues_above_best_fixed'] and len(set(held['rescue_origins']))>=cfg['minimum_headroom_origins'],
      'actual_future_readout_gain':held['actual64_future']['states']==held['states'] and held['actual64_future']['successes']-held['best_fixed_successes']>=cfg['minimum_rescues_above_best_fixed'],
      'static_geometry_leaves_headroom':held['privileged_current_geometry']['states']==held['states'] and held['privileged_current_geometry']['successes']<held['ceiling_successes']}
    return {'panels':panels,'all_complete_origins':all_bank,'held_release_origins':held,'moving_decisions':len(moving),'known_motion_endpoints':len(known_motion),'attained_moving_decisions':attained,'checks':checks,'learning_gate_pass':all(checks.values())}
