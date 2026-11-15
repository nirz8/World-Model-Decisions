"""Prospectively frozen hover-release gate; unchanged parent motion targets."""
import math
from .placement_repair import Controller

class ReleaseController(Controller):
    def inside_release_gate(self, mug):
        desired=self.frozen['desired_object_position'];out=self.frozen['outward']
        xy=math.hypot(*(mug[i]-(desired[i]-.015*out[i]) for i in (0,1)))
        return xy<=.035 and abs(mug[2]-desired[2])<=.04


def require_protocol(p):
    from wmd.placement_repair import require_protocol
    assert p['schema']=='wmd.placement-release.v1' and p['simulator_jobs_maximum']==9 and p['coordinator_timeout_seconds']==2500
    assert p['release_gate_xy_m']==.035 and p['release_gate_height_error_m']==.04 and p['repeats']==1
    assert p['predeclared_exact_replay']=={'origin':218,'plan':'body_target'}
    old=dict(p);old.update(schema='wmd.placement-repair.v1',simulator_jobs_maximum=16,coordinator_timeout_seconds=4500,repeats=2);require_protocol(old)

