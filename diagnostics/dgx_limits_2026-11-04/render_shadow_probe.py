"""Predeclared shadow-only comparison; never changes production renderer settings."""
import hashlib,json,time
from pathlib import Path
import mujoco
import numpy as np
from OpenGL import GL

XML='''<mujoco><visual><global offwidth="128" offheight="128"/></visual>
<worldbody><light pos="0 0 3"/><camera name="test" pos="0 -2 1" xyaxes="1 0 0 0 .45 .9"/>
<geom type="plane" size="2 2 .1" rgba=".2 .2 .2 1"/>
<body pos="0 0 .25"><freejoint/><geom type="sphere" size=".18" rgba="1 0 0 1"/></body>
</worldbody></mujoco>'''

def diff(a,b):
 d=np.abs(a.astype(np.int16)-b.astype(np.int16))
 return {'max':int(d.max()),'mean':float(d.mean()),'pixels':int(np.any(d,axis=-1).sum())}

rows=[];began=time.monotonic()
for shadows in [True,False]:
 for repeat in range(3):
  model=mujoco.MjModel.from_xml_string(XML);data=mujoco.MjData(model);mujoco.mj_forward(model,data)
  with mujoco.Renderer(model,128,128) as renderer:
   def render():
    renderer.update_scene(data,camera='test')
    if not shadows:renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW]=0
    return renderer.render().copy()
   frames=[render() for _ in range(20)]
   typ=mujoco.mjtState.mjSTATE_INTEGRATION
   before=np.empty(mujoco.mj_stateSize(model,typ));mujoco.mj_getState(model,data,before,typ)
   data.qpos[0]=.45;mujoco.mj_forward(model,data);moved=render()
   mujoco.mj_setState(model,data,before,typ);mujoco.mj_forward(model,data)
   restored=[render() for _ in range(5)]
   after=np.empty_like(before);mujoco.mj_getState(model,data,after,typ)
   rows.append({'shadows':shadows,'repeat':repeat,'renderer':GL.glGetString(GL.GL_RENDERER).decode(),
      'state_max_error':float(np.abs(before-after).max()),'stationary':[diff(frames[0],x) for x in frames[1:]],
      'restored':[diff(frames[0],x) for x in restored],'moved':diff(frames[0],moved),
      'stationary_hashes':[hashlib.sha256(x.tobytes()).hexdigest() for x in frames],
      'restored_hashes':[hashlib.sha256(x.tobytes()).hexdigest() for x in restored]})
   np.savez_compressed(Path('/outputs')/f'frames-{int(shadows)}-{repeat}.npz',stationary=frames,restored=restored,moved=moved)
report={'scope':'shadow localization only; no production profile or tolerance changed','rows':rows,'elapsed_seconds':time.monotonic()-began}
Path('/outputs/render-shadow.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps([{'shadows':r['shadows'],'repeat':r['repeat'],'max_static':max(x['max'] for x in r['stationary']+r['restored']),'max_pixels':max(x['pixels'] for x in r['stationary']+r['restored']),'state':r['state_max_error']} for r in rows]))
