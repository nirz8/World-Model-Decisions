"""Paired cabinet pull and re-seat. No door state is used to build commands."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image
from wmd.targeted_grasp import pose_command
from worker import CASES, CAMS, directory, simulator, snapshot


def unit(v):
    return v/np.linalg.norm(v)


def observed_geometry(i,observations):
    """Triangulate a point on the visible bar from a pixel and its counterpart's vertical image line."""
    features=json.loads(Path("/code/landmarks.json").read_text())[str(i)]
    with np.load(observations/"observed.npz") as a:
        left,right=(a[cam+"_P"][:3] for cam in CAMS[:2])
        hand=a["robot0_eef_pos"]
    u,v=features["left_grip"]
    line=np.cross(*[np.r_[p,1.] for p in features["right_bar"]])
    eq=np.stack([u*left[2]-left[0],v*left[2]-left[1],line@right])
    center=np.linalg.solve(eq[:,:3],-eq[:,3])
    up=np.array([0.,0.,1.])
    edge=np.cross(*[np.r_[p,1.] for p in features["door_bottom_left"]])
    edge_world=unit(np.cross(up,left[:,:3].T@edge))
    # Both kitchens have axis-aligned cabinets. The measured door bottom selects the axis.
    along=np.zeros(3); along[np.argmax(abs(edge_world[:2]))]=1.
    projected=lambda x: (left@np.r_[x,1.])[:2]/(left@np.r_[x,1.])[2]
    if projected(center+.1*along)[0]<u:
        along=-along
    normal=unit(np.cross(up,along))
    if (hand-center)@normal<0:
        normal=-normal
    hinge=center+(.44 if i%2 else -.44)*along-.045*normal
    return center,hinge,normal,along


def array_hash(*arrays):
    digest=hashlib.sha256()
    for a in arrays:
        digest.update(np.ascontiguousarray(a).tobytes())
    return digest.hexdigest()


def plans(center,hinge,normal,frame,miss):
    up=np.array([0.,0.,1.])
    sign=np.sign(np.cross(up,center-hinge)@normal)
    def point(angle):
        return hinge+Rotation.from_rotvec(sign*up*angle).apply(center-hinge)
    def arc(lo,hi,n):
        angles=np.linspace(np.deg2rad(lo),np.deg2rad(hi),n+1)
        positions=np.stack([point(a) for a in angles])
        # Robot-relative commands. The 0.0125 m gain follows the measured open-loop position response.
        translation=(np.diff(positions,axis=0)@frame)/.0125
        angular=np.outer(np.diff(angles)*sign,up@frame)/.14
        return np.column_stack((translation,angular,np.ones(n)))
    def travel(delta,n,g):
        return np.tile(np.r_[delta@frame/(.0125*n),[0,0,0],g],(n,1))
    keep=arc(0,22,32)
    reseat=np.vstack((travel(.012*normal,5,-1),travel(-.013*normal-miss,7,-1),
                      travel(np.zeros(3),8,1),arc(0,22,12)))
    # Same 22-degree nominal branch endpoint, then one numerical continuation.
    tail=np.vstack((arc(22,99,112),travel(np.zeros(3),16,1)))
    full={k:np.vstack((v,tail)) for k,v in (("keep",keep),("reseat",reseat))}
    assert np.array_equal(full["keep"][32:],full["reseat"][32:])
    for a in full.values():
        assert a.shape==(160,7) and np.isfinite(a).all()
        # Re-seating can need more velocity than the allowed range near the end of the chunk.
        a[:,:6]=np.clip(a[:,:6],-.8,.8)
    return full


def run(i,route,repeat):
    base=directory(i)
    dest=base/f"{route}-{repeat}"
    if (dest/"result.json").exists():
        return
    dest.mkdir(exist_ok=True)
    sim=simulator(i)
    try:
        sim.reset(i)
        e=sim.env; m=e.sim.model; d=e.sim.data
        expected=json.loads((base/"reset/reset.json").read_text())
        reset_image_sha=snapshot(sim,dest/"reset-used")
        differences={}
        for cam in CAMS:
            ref=np.array(Image.open(base/"reset"/(cam+".png"))).astype(float)
            new=np.array(Image.open(dest/"reset-used"/(cam+".png"))).astype(float)
            differences[cam]=float(np.mean(abs(new-ref)))
        # The initial survey supplied bar-line annotations, and is separate from the two actual paired trials.
        # Check the annotated bar patches against the current views before using them.
        anchors=json.loads(Path("/code/landmarks.json").read_text())[str(i)]
        for cam,pixel in zip(CAMS[:2],(anchors["left_grip"],np.mean(anchors["right_bar"],axis=0))):
            u,v=np.round(pixel).astype(int)
            ref=np.array(Image.open(base/"reset"/(cam+".png"))).astype(float)
            new=np.array(Image.open(dest/"reset-used"/(cam+".png"))).astype(float)
            patch=abs(new-ref)[v-4:v+5,u-4:u+5]
            assert patch.mean()<4,(i,cam,patch.mean())
        initial_physics_sha=array_hash(d.qpos,d.qvel,d.ctrl)
        reset_check=dict(survey_sha=expected["images_sha"],actual_sha=reset_image_sha,
                         physics_sha=initial_physics_sha,mean_pixel_difference=differences)
        (dest/"reset-check.json").write_text(json.dumps(reset_check,indent=2))
        if route=="reseat" or repeat:
            reference=base/"keep-0/reset-check.json"
            if reference.exists():
                canon=json.loads(reference.read_text())
                assert canon["physics_sha"]==initial_physics_sha
            else:
                assert i==6100
        robot=e.robots[0]; site=robot.eef_site_id["right"]
        controller=robot.part_controllers["right"]
        frame=controller.origin_ori.copy()
        pads=[j for j in range(m.ngeom) if "pad_collision" in (m.geom_id2name(j) or "") and
              "finger" in (m.geom_id2name(j) or "")]
        assert len(pads)==2
        def pad():return d.geom_xpos[pads].mean(axis=0)
        def rot():return d.site_xmat[site].reshape(3,3).copy()
        center,hinge,normal,along=observed_geometry(i,dest/"reset-used")
        jaw_local=rot().T@unit(d.geom_xpos[pads[0]]-d.geom_xpos[pads[1]])
        jaw_local=unit(np.r_[jaw_local[:2],0.])
        z=np.array([0.,0.,1.])
        basis=np.column_stack((jaw_local,np.cross(z,jaw_local),z))
        approach=-normal
        options=[np.column_stack((v,np.cross(approach,v),approach))@basis.T for v in (along,-along)]
        desired=min(options,key=lambda mat:Rotation.from_matrix(mat@rot().T).magnitude())
        miss=(.006 if i in (6100,6103) else -.006)*along
        commands=plans(center,hinge,normal,frame,miss)
        traces=[]; prep=[]; hits=[]; branch_rgb={}
        hinge_name=e.door_fxtr.name+"_doorhinge"
        gid_names=[m.geom_id2name(j) or "" for j in range(m.ngeom)]
        handle={j for j,name in enumerate(gid_names) if e.door_fxtr.name in name and "handle" in name}
        assert handle
        def record(t):
            joint=float(d.get_joint_qpos(hinge_name))
            opening=float(next(iter(e.door_fxtr.get_door_state(env=e).values())))
            native=bool(e._check_success())
            direction=-1 if e.door_fxtr.orientation=="left" else 1
            assert np.isclose(opening,direction*joint/(np.pi/2),atol=1e-9)
            fingers=set()
            for c in d.contact[:d.ncon]:
                a,b=int(c.geom1),int(c.geom2)
                other=b if a in handle else a if b in handle else -1
                if other>=0 and "finger" in gid_names[other]:
                    fingers.add(gid_names[other])
            return dict(t=t,opening=opening,hinge=joint,success=native,pad=pad().tolist(),
                        hand_to_target_mm=float(1000*np.linalg.norm(pad()-center)),contacts=sorted(fingers))
        for t in range(128):
            # Open well outside the panel, approach normally, then close without moving the hand target.
            target=center+miss+normal*(.105 if t<54 else .105*(1-np.clip((t-54)/42,0,1)))
            action=pose_command(d.site_xpos[site]+target-pad(),desired,d.site_xpos[site],rot(),frame,
                                -1 if t<105 else 1)
            prep.append(action.copy()); sim.step(action)
            traces.append(record(t-127))
            if t in (53,104,127):snapshot(sim,dest/f"prefix{t+1}")
        raw_prefix_hash=array_hash(d.qpos,d.qvel,d.ctrl,*[sim._last[c+"_image"] for c in CAMS],
                                   np.asarray(prep),*commands.values())
        canonical=base/"keep-0/prefix128"
        shared_rgb=[np.array(Image.open(canonical/(c+".png")))[::-1] for c in CAMS]
        reset_hash=array_hash(d.qpos,d.qvel,d.ctrl,*shared_rgb,np.asarray(prep),*commands.values())
        if route=="reseat" or repeat:
            assert reset_hash==json.loads((base/"keep-0/before.json").read_text())["prefix_and_plans_sha"]
        np.savez_compressed(dest/"plans.npz",common=np.array(prep),keep=commands["keep"],reseat=commands["reseat"])
        before=dict(prefix_and_plans_sha=reset_hash,raw_prefix_sha=raw_prefix_hash,route=route,seed=i,
                    step32=32,common_steps=128,continuation_steps=128,
                    target_world=center.tolist(),hinge_estimate=hinge.tolist(),normal=normal.tolist(),
                    prefix_end=traces[-1],native_at_branch=bool(e._check_success()))
        (dest/"before.json").write_text(json.dumps(before,indent=2))
        for t,a in enumerate(commands[route],1):
            sim.step(a)
            row=record(t)
            if row["success"]:hits.append(t)
            traces.append(row)
            if t in (16,32,96,160):
                branch_rgb[t]=snapshot(sim,dest/f"step{t}")
        result=dict(seed=i,route=route,repeat=repeat,prefix_and_plans_sha=reset_hash,
                    success=bool(hits),first_success=hits[0] if hits else None,
                    max_open=max(r["opening"] for r in traces if r["t"]>0),branch_rgb=branch_rgb,trace=traces)
        tmp=dest/"result.partial"
        tmp.write_text(json.dumps(result))
        tmp.rename(dest/"result.json")
        print(i,route,repeat,before["prefix_end"],result["max_open"],result["success"],flush=True)
    finally:
        sim.close()


def main(args):
    if args:
        run(int(args[0]),args[1],int(args[2]))
    else:
        for i in CASES:
            for route in ("keep","reseat"):
                run(i,route,0)
        for route in ("keep","reseat"):
            run(CASES[0],route,1)
