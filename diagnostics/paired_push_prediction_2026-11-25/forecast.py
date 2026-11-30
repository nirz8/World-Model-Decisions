"""Fit endpoint residuals on the original starts and seal choices using only pre-action inputs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "outputs" / HERE.name
OLD = ROOT / "outputs/same_side_push_2026-11-24"
COSMOS = HERE.with_name("cosmos_push_2026-11-24")
sys.path[:0] = [str(OLD / "source"), str(COSMOS)]
from route import PLANS, before_action, best
from wide_route import REAR_MARK, read_front, as_pose
from choice import score
from box_reader import fit_box

TRAIN = range(4500, 4508)
TEST = range(4600, 4616)
SEEDS = (305, 306, 307)
FRONT = ("robot0_agentview_left", "robot0_agentview_right")
CROP = np.array([[224/212, 0, -6*224/212], [0, 224/212, -6*224/212], [0, 0, 1]])
METHODS = ("raw", "shared", "difference", "both", "command", "command_fit")
ALL = (*METHODS, "tight", "wide", "direct")


def read(path):
    return json.loads(path.read_text())


def freeze(path, data):
    payload = json.dumps(data, indent=2, allow_nan=False) + "\n"
    if path.exists():
        assert path.read_text() == payload, path
    else:
        with path.open("x") as out:
            out.write(payload)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def initial(directory, commands):
    cal = read(directory / "calibration.json")
    origin, frame = np.array(cal["origin"]), np.array(cal["frame"])
    with np.load(directory / "obs0.npz") as obs:
        matrices = [obs[k] for k in ("projection", "projection_right")]
        marks = as_pose(read_front(obs, dict(zip(FRONT, matrices)), origin, frame))
    signs = []
    for cmd in commands:
        assert cmd.shape == (32, 7) and np.isfinite(cmd).all()
        signs.append(int(np.sign(cmd[8, 1])))
    assert signs[0] == signs[1] and abs(signs[0]) == 1
    sign = signs[0]
    recipe = before_action(marks, "left" if sign == 1 else "right")
    x = None
    if recipe["readable"]:
        _, center_y, yaw = block(marks[:2], sign)
        separation = center_y - sign * marks[2][1]
        x = np.array([1, center_y/.050, yaw/np.deg2rad(20), (separation-.020)/.008])
    return marks, sign, recipe, x, ([CROP @ m[:3] for m in matrices], origin, frame)


def block(marks, sign):
    a, b = np.asarray(marks)
    center = (a+b)/2
    dx, dy = b-a
    return np.array([center[0], sign*center[1], np.arctan2(sign*dy, dx)])


def parts(pair, sign):
    a, b = [block(marks, sign) for marks in pair]
    delta = b-a
    delta[2] = np.arctan2(np.sin(delta[2]), np.cos(delta[2]))
    return np.r_[a+delta/2, delta]


def restore(components, sign):
    shared, diff = components[:3], components[3:]
    result = []
    for pose in (shared-diff/2, shared+diff/2):
        center = pose[:2] * [1, sign]
        axis = REAR_MARK * np.array([np.cos(pose[2]), sign*np.sin(pose[2])])
        result.append([center-axis, center+axis])
    return np.array(result)


def command_pair(recipe):
    return np.array([recipe["forecasts"][plan] for plan in PLANS])


def fit():
    archive = read(COSMOS / "results.json")
    rows = {r["origin"]: r for r in archive["rows"]}
    X, raw_targets, command_targets, direct_targets = [], [], [], []
    for i in TRAIN:
        dirs = [OLD / "pilot01/results" / f"{i}-{p}-0" for p in PLANS]
        obs, sign, recipe, x, _ = initial(dirs[0], [np.load(d/"commands.npy")[:32] for d in dirs])
        labels = [read(d/"result.json") for d in dirs]
        np.testing.assert_allclose(obs, labels[0]["initial"]["found"], atol=1e-12, rtol=0)
        assert x is not None
        reality = parts([r["endpoint"]["truth"] for r in labels], sign)
        endpoints = {(e["plan"], e["seed"]):e for e in rows[i]["endpoints"]}
        samples = []
        for s in SEEDS:
            pair = np.array([endpoints[p, s]["marks"] for p in PLANS])
            for p, marks in zip(PLANS, pair):
                assert abs(score(marks, obs[2]) - endpoints[p,s]["score"]) < 1e-12
            sample = parts(pair, sign)
            np.testing.assert_allclose(restore(sample, sign), pair, atol=1e-12, rtol=0)
            samples.append(sample)
        X.append(x)
        raw_targets.append(reality-np.mean(samples, axis=0))
        command_targets.append(reality-parts(command_pair(recipe), sign))
        direct_targets.append(int(labels[1]["success"])-int(labels[0]["success"]))
    X = np.array(X)
    def ridge(y):
        return np.linalg.solve(X.T @ X + np.diag([0.,2.,2.,2.]), X.T @ y).tolist()
    return dict(development=list(TRAIN), raw_residual=ridge(raw_targets),
                command_residual=ridge(command_targets), direct=ridge(direct_targets))


def predict(i, model):
    start = OUT / "stage/results" / f"{i}-start-0"
    commands = [np.load(start/f"{p}.npy") for p in PLANS]
    obs, sign, recipe, x, calibration = initial(start, commands)
    row = dict(origin=i, sign=sign, initial=[None if m is None else np.asarray(m).tolist() for m in obs],
               inputs={k:sha(start/k) for k in ("obs0.npz","calibration.json","tight.npy","wide.npy")},
               samples=[], scores={}, choices={"tight":"tight", "wide":"wide"})
    if x is None:
        row["choices"].update({k:"tight" for k in (*METHODS,"direct")})
        return row
    direct = float(x @ model["direct"])
    row.update(features=x.tolist(), direct_margin=direct)
    row["choices"]["direct"] = "wide" if direct>0 else "tight"
    common_delta = x @ model["raw_residual"]
    command = command_pair(recipe)
    command_fit = restore(parts(command, sign) + x @ model["command_residual"], sign)
    for s in SEEDS:
        pair, readable, files = [], [], []
        for plan, proposed in zip(PLANS, commands):
            path = OUT / f"predict{2+i%2}" / f"{i}-{plan}-{s}.npz"
            with np.load(path) as z:
                np.testing.assert_array_equal(z["commands"], proposed)
                assert int(z["sample_seed"]) == s and int(z["steps"]) == 5 and float(z["command_error"]) <= 1e-6
                assert all(z[k].dtype == np.uint8 and z[k].shape == (224,224,3)
                           for k in ("future_wrist_image","future_image","future_image2"))
                images = [z[k] for k in ("future_image","future_image2")]
                marks, _ = fit_box(images, *calibration)
            files.append(sha(path))
            readable.append(marks is not None)
            pair.append(marks if marks is not None else recipe["fallback"])
        base = parts(pair, sign)
        poses = dict(raw=np.array(pair), command=command, command_fit=command_fit)
        for name, mask in (("both", [1]*6), ("shared", [1]*3+[0]*3), ("difference", [0]*3+[1]*3)):
            corrected = restore(base+common_delta*mask, sign)
            for idx, valid in enumerate(readable):
                if not valid:
                    corrected[idx] = recipe["fallback"]
            poses[name] = corrected
        sample_scores = {k:[score(m, obs[2]) for m in v] for k,v in poses.items()}
        row["samples"].append(dict(seed=s, readable=readable, image_hashes=files,
                                   poses={k:v.tolist() for k,v in poses.items()}, scores=sample_scores))
    for method in METHODS:
        scores = np.mean([r["scores"][method] for r in row["samples"]], axis=0)
        row["scores"][method] = scores.tolist()
        row["choices"][method] = best(dict(zip(PLANS,scores)))
    return row


def main(mode):
    model = fit()
    freeze(HERE/"model.json", model)
    if mode=="fit":
        return
    rows = [predict(i, model) for i in TEST]
    files = [HERE/"model.json", HERE/"forecast.py", HERE/"evaluate.py", HERE/"run_outcomes.py",
             HERE/"protocol.md", COSMOS/"box_reader.py",
             *[OLD/"source"/k for k in ("choice.py","route.py","tight_route.py","wide_route.py","measure.py")],
             OUT/"stage/source.json", OUT/"rollouts/source.json", OUT/"code/predict.py"]
    freeze(OUT/"sealed-choices.json", dict(frozen={str(f.relative_to(ROOT)):sha(f) for f in files}, rows=rows))
    print("sealed", len(rows), "starts", sha(OUT/"sealed-choices.json"), flush=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["fit","seal"])
    main(p.parse_args().mode)
