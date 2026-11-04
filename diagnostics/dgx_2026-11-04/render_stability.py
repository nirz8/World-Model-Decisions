"""Measure stationary/restore image differences; does not relax qualification."""
import argparse
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np
from OpenGL import GL
from PIL import Image


def difference(a, b):
    delta = np.abs(a.astype(np.int16) - b.astype(np.int16))
    pixels = np.any(delta != 0, axis=-1)
    coords = np.argwhere(pixels)
    return {"exact": bool(np.array_equal(a, b)), "maximum": int(delta.max()),
            "mean_absolute": float(delta.mean()), "changed_pixels": int(pixels.sum()),
            "changed_channels": int(np.count_nonzero(delta)),
            "bbox_yx": [coords.min(axis=0).tolist(), coords.max(axis=0).tolist()] if coords.size else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disable-dither', action='store_true')
    args = parser.parse_args()
    xml = '''<mujoco><visual><global offwidth="128" offheight="128"/></visual>
    <worldbody><light pos="0 0 3"/><camera name="test" pos="0 -2 1" xyaxes="1 0 0 0 .45 .9"/>
    <geom type="plane" size="2 2 .1" rgba=".2 .2 .2 1"/>
    <body pos="0 0 .25"><freejoint/><geom type="sphere" size=".18" rgba="1 0 0 1"/></body>
    </worldbody></mujoco>'''
    output = Path('/outputs')
    reports = []
    for repeat in range(3):
        model = mujoco.MjModel.from_xml_string(xml)
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        with mujoco.Renderer(model, 128, 128) as renderer:
            renderer._gl_context.make_current()  # Pinned MuJoCo diagnostic only.
            if args.disable_dither:
                GL.glDisable(GL.GL_DITHER)
            dither_enabled = bool(GL.glIsEnabled(GL.GL_DITHER))
            def render():
                renderer.update_scene(data, camera='test')
                return renderer.render().copy()
            first = render()
            stationary = render()
            stationary_again = render()
            vendor = GL.glGetString(GL.GL_VENDOR).decode()
            device = GL.glGetString(GL.GL_RENDERER).decode()
            state_type = mujoco.mjtState.mjSTATE_INTEGRATION
            before = np.empty(mujoco.mj_stateSize(model, state_type))
            mujoco.mj_getState(model, data, before, state_type)
            data.qpos[0] = .45
            mujoco.mj_forward(model, data)
            moved = render()
            mujoco.mj_setState(model, data, before, state_type)
            mujoco.mj_forward(model, data)
            restored = render()
            restored_again = render()
            after = np.empty_like(before)
            mujoco.mj_getState(model, data, after, state_type)
            frames = {'first':first,'stationary':stationary,'stationary_again':stationary_again,
                      'moved':moved,'restored':restored,'restored_again':restored_again}
            reports.append({'repeat':repeat,'vendor':vendor,'renderer':device,'dither_enabled':dither_enabled,
                'state_max_abs_error':float(np.max(np.abs(before-after))),
                'first_vs_stationary':difference(first,stationary),
                'stationary_vs_stationary_again':difference(stationary,stationary_again),
                'first_vs_restored':difference(first,restored),
                'stationary_vs_restored':difference(stationary,restored),
                'restored_vs_restored_again':difference(restored,restored_again),
                'stationary_vs_moved':difference(stationary,moved),
                'frame_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in frames.items()}})
            if repeat == 0:
                for name, frame in frames.items():
                    Image.fromarray(frame).save(output/(name+'.png'))
    result={'scope':'diagnostic only; original strict render probe failed; no tolerance changed',
            'mujoco':mujoco.__version__,'disable_dither_requested':args.disable_dither,'reports':reports}
    (output/'render-stability.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    main()
