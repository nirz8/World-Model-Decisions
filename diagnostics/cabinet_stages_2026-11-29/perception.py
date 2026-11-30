"""Localize the cabinet bar in the wrist RGB using the original stereo estimate."""
import numpy as np


def bar_target(rgb, projection, center, normal, wooden):
    projected = projection @ np.r_[center, 1.]
    predicted_u = projected[0] / projected[2]
    image = rgb.astype(int)
    red, green, blue = image.transpose(2, 0, 1)
    if wooden:
        mask = (red - blue > 45) & (red > 90)
    else:
        mask = (red >= 80) & (red < 208) & (abs(red - blue) < 18)
    midpoints = []
    for y in range(90, 161):
        boundaries = np.flatnonzero(np.diff(np.r_[False, mask[y], False].astype(int)))
        runs = boundaries.reshape(-1, 2)
        candidates = [(lo + hi - 1) / 2 for lo, hi in runs if 12 <= hi - lo <= 70]
        if candidates:
            u = min(candidates, key=lambda x: abs(x - predicted_u))
            if abs(u - predicted_u) < 40:
                midpoints.append((y, u))
    if len(midpoints) >= 24:
        y, u = np.array(midpoints).T
        slope, intercept = np.polyfit(y, u, 1)
        residual = abs(u - (slope * y + intercept))
        good = residual < 3
        if good.sum() >= 24 and np.ptp(y[good]) >= 30:
            slope, intercept = np.polyfit(y[good], u[good], 1)
            plane = np.array([1., -slope, -intercept]) @ projection
            system = np.stack([plane[:3], normal, [0., 0., 1.]])
            if np.linalg.cond(system) < 1e5:
                measured = np.linalg.solve(system, [-plane[3], normal @ center, center[2]])
                if np.linalg.norm(measured - center) < .065:
                    return measured, dict(readable=True, u125=float(slope*125+intercept),
                                          rows=int(good.sum()))
    return center.copy(), dict(readable=False, u125=float(predicted_u), rows=len(midpoints))
