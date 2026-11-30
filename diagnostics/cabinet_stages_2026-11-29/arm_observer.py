"""Read robot configuration and collision identities without changing any command."""
import json
from pathlib import Path
import re

from wmd.adapters.robocasa import RoboCasaSimulator

def observing_simulator(path):
    class ObservedCabinet(RoboCasaSimulator):
        def reset(self,seed):
            result=super().reset(seed)
            self.elapsed=0;self.samples=[];self.collisions=[];self.previous_pairs=None
            model=self.env.sim.model
            self.joints=[model.joint_id2name(j) for j in range(model.njnt)]
            self.joints=[n for n in self.joints if n and n.startswith("robot0_")]
            self.links={model.body_id2name(j):j for j in range(model.nbody)
                        if re.search(r"robot0_(link|right_l)[0-9]",model.body_id2name(j) or "")}
            self.geom_names=[model.geom_id2name(j) or "" for j in range(model.ngeom)]
            self.measure()
            return result

        def measure(self):
            data=self.env.sim.data
            if self.elapsed in (0,128,212,228,244,276,294):
                joints={n:float(data.get_joint_qpos(n)) for n in self.joints
                        if getattr(data.get_joint_qpos(n),"ndim",0)==0}
                self.samples.append(dict(command=self.elapsed,arm_joints=joints,
                            link_xyz={n:data.body_xpos[j].tolist() for n,j in self.links.items()}))
            if self.elapsed>=212:
                pairs=set()
                for c in data.contact[:data.ncon]:
                    a,b=self.geom_names[int(c.geom1)],self.geom_names[int(c.geom2)]
                    for arm,fixture in ((a,b),(b,a)):
                        if arm.startswith(("robot0","gripper0")) and "fridge" in fixture:
                            pairs.add((arm,fixture))
                if pairs!=self.previous_pairs:
                    self.collisions.append(dict(wrist_command=self.elapsed-212,pairs=sorted(pairs)))
                    self.previous_pairs=pairs

        def step(self,action):
            result=super().step(action)
            self.elapsed+=1;self.measure()
            return result

        def close(self):
            if getattr(self,"elapsed",0)==294:
                temp=path.with_suffix(".partial")
                temp.write_text(json.dumps(dict(samples=self.samples,collisions=self.collisions)))
                temp.replace(path)
            super().close()
    return ObservedCabinet
