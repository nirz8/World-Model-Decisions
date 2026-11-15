"""Frozen correction of the shared withdrawal, not of candidate release plans."""
import math
from wmd.mug_release_opportunity import require_protocol as old_protocol


def require_protocol(p):
    q=dict(p);q['schema']='wmd.mug-release-opportunity.v1';old_protocol(q)
    expected={'schema':'wmd.mug-release-servo.v1','translation_command_cap':.3,'rotation_command_cap':.3,
              'withdraw_lift_m':.045,'withdraw_outward_m':.34,'withdraw_lift_commands':32,
              'calibration_slots':[{'origin':218,'slot':0},{'origin':221,'slot':3}]}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Changed servo correction')


def withdraw_goal(anchor,outward,index):
    if len(anchor)!=3 or len(outward)!=3 or not 0<=index<184:raise ValueError('Invalid withdrawal')
    return [float(anchor[i])+(0.045 if i==2 else 0.)+(0.34*outward[i] if index>=32 else 0.) for i in range(3)]


def calibration_gate(rows,outward):
    start=rows[416]['gripper_site_position'];end=rows[-1]['gripper_site_position']
    delta=[end[i]-start[i] for i in range(3)];goal=withdraw_goal(start,outward,183)
    values={'outward_m':sum(delta[i]*outward[i] for i in range(3)),'rise_m':delta[2],
            'final_robot_target_error_m':math.dist(end,goal)}
    values['pass']=values['outward_m']>=.18 and values['rise_m']>=.025 and values['final_robot_target_error_m']<=.15
    return values
