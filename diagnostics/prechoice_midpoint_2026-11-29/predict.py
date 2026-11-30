"""Fit and seal finish predictions using the common prefix and development labels."""
import argparse
import itertools
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
CONTACT = HERE.with_name("contact_observation_2026-11-26")
sys.path.insert(0, str(CONTACT))
import experiment as study
from evidence import views

BASE = {k: study.LIVE[k] for k in ("forecast_contact", "direct_contact", "forecast_start", "direct_start")}
FAMILIES = ("geometry", "geometry_hand", "geometry_camera", "geometry_camera_hand")
RIDGES = [(f, lam, gen) for gen in (False, True) for f in FAMILIES for lam in (1, 10)]
SPECS = [("mean_travel", 0, False), ("two_neighbours", 0, False), *RIDGES]


def prepare():
    sealed = study.read(study.SEAL)
    entries = study.archive_rows()
    design = study.read(study.SHIFT / "development.json")
    rows = []
    for i in (*study.DEV, *study.TEST):
        e = entries[i]
        r = study.read_case(i, e, design)
        d = study.probe_dir(i)
        if i in study.TEST:
            expected = sealed["test"][str(i)]
            for key in ("input_hashes", "external_hashes"):
                assert r[key] == expected[key]
        assert np.all(r["readable"]["16"]) and np.all(r["readable"]["0"])
        cal = study.read(d / "calibration.json")
        table = np.array(cal["frame"])
        wide, tight = (np.load(d / f"plan-{p}.npy") for p in ("wide", "tight"))
        np.testing.assert_array_equal(wide[:16], tight[:16])
        side = int(np.sign(wide[8, 1]))
        assert side == e["sign"] and abs(side) == 1
        # Two known directions in the already-available plan express commands in the table frame.
        forward = wide[32:80, :3].sum(axis=0) * .0125 / .145
        up = wide[80:88, :3].sum(axis=0) * .0125 / .04
        command_basis = np.column_stack((forward, np.cross(up, forward), up))
        np.testing.assert_allclose(command_basis.T@command_basis, np.eye(3), atol=1e-8)
        np.testing.assert_allclose(command_basis.T@wide[8:26,:3].sum(axis=0)*.0125,
                                   [.043, side*.055, 0], atol=1e-8)
        initial = views(d, 0, cal, side)
        observed = views(d, 16, cal, side)
        measured = observed - initial
        measured[2] = np.degrees(np.arctan2(np.sin(measured[2]), np.cos(measured[2])))
        measured[:2] *= 1000
        hand = {}
        for step in (0, 12, 16):
            with np.load(d / f"obs{step}.npz") as obs:
                hand[step] = table.T @ obs["robot0_eef_pos"]
        error = hand[16] - hand[0] - .0125 * (command_basis.T @ wide[:16, :3].sum(axis=0))
        reflect = np.array([1000., 1000.*side, 1000.])
        hand_features = np.r_[error * reflect, (hand[16]-hand[12]) * reflect]
        initial_y = 1000 * initial[1]
        np.testing.assert_allclose(initial_y, 50*e["features"][1], atol=1e-7)
        initial_angle, separation = r["x"][1:3]
        geometry = np.r_[initial_y, r["x"][1:]]
        poses = r["anchors"]["16"][:, :, 2]
        rows.append(dict(origin=i, side=side, initial_y=initial_y, observed_y=1000*observed[1],
                         geometry=geometry.tolist(), neighbour=[initial_y, initial_angle, separation],
                         camera=measured.tolist(), hand=hand_features.tolist(),
                         generated=[float(poses.mean()-1000*observed[1]), float(np.diff(poses, axis=1).mean())],
                         x=r["x"].tolist(), history=r["history"].tolist(),
                         anchors={k: a.tolist() for k, a in r["anchors"].items()}))
    study.freeze(HERE / "observations.json", rows)


def standardize(train, test):
    mean = train.mean(axis=0)
    scale = train.std(axis=0)
    scale[scale < 1e-8] = 1
    return (train-mean)/scale, (test-mean)/scale


def design(rows, family, generated):
    fields = ["geometry"]
    if "camera" in family:
        fields.append("camera")
    if "hand" in family:
        fields.append("hand")
    if generated:
        fields.append("generated")
    return np.array([np.concatenate([r[k] for k in fields]) for r in rows])


def midpoints(train, test, y, spec):
    family, penalty, generated = spec
    anchor = "observed_y" if "camera" in family else "initial_y"
    residual = y - np.array([r[anchor] for r in train])
    start = np.array([r[anchor] for r in test])
    if family == "mean_travel":
        return start + residual.mean()
    if family == "two_neighbours":
        a, b = standardize(*[np.array([r["neighbour"] for r in rows]) for rows in (train,test)])
        side = np.array([r["side"] for r in train])
        estimates = []
        for row, val in zip(test,b,strict=True):
            indices = np.flatnonzero(side == row["side"])
            closest = indices[np.argsort(np.linalg.norm(a[indices]-val, axis=1), kind="stable")[:2]]
            assert len(closest) == 2
            estimates.append(residual[closest].mean())
        return start + estimates
    a, b = standardize(design(train,family,generated), design(test,family,generated))
    coef = np.linalg.solve(a.T@a + penalty*np.eye(a.shape[1]), a.T@(residual-residual.mean()))
    return start + residual.mean() + b @ coef


def group(row):
    return row["origin"] // 2


def select(train, labels):
    errors = {s: [] for s in SPECS}
    for pair in sorted(set(map(group,train))):
        fit = [r for r in train if group(r) != pair]
        held = [r for r in train if group(r) == pair]
        target = np.array([labels[r["origin"]][:,2].mean() for r in fit])
        truth = np.array([labels[r["origin"]][:,2].mean() for r in held])
        for spec in SPECS:
            errors[spec].extend(abs(midpoints(fit,held,target,spec)-truth))
    maes = {s: float(np.mean(err)) for s,err in errors.items()}
    return {name: min(pool, key=maes.get) for name,pool in (
        ("direct", [s for s in SPECS if not s[2]]), ("forecast", SPECS),
        ("with_images", [s for s in SPECS if s[2]]))}, maes


def original_predictions(train, test, y):
    def convert(r):
        return dict(x=np.array(r["x"]), history=np.array(r["history"]),
                    anchors={k:np.array(a) for k,a in r["anchors"].items()})
    a, b = ([convert(r) for r in rows] for rows in (train,test))
    zt,zv,_=study.standardized(a,b)
    return study.fit_apply(BASE,a,b,y,zt,zv)[0]


def predict(train, test, labels):
    selected, maes = select(train, labels)
    targets = np.stack([labels[r["origin"]] for r in train])
    mid = targets[:, :, 2].mean(axis=1)
    candidates = {name: midpoints(train,test,mid,spec) for name,spec in selected.items()}
    candidates["mean_travel"] = midpoints(train,test,mid,SPECS[0])
    base = original_predictions(train,test,targets)
    rows = []
    for j,(row,old) in enumerate(zip(test,base,strict=True)):
        preds = dict(old)
        for dest, src in itertools.product(("forecast", "direct"), ("contact", "start")):
            key = dest + "_" + src
            choices = [("updated",dest)]
            if src == "contact":
                choices.extend([("simple","mean_travel")])
                if dest == "forecast":
                    choices.extend([("direct_mid","direct"), ("image_mid","with_images")])
            for label, predictor in choices:
                arr = old[key].copy()
                before = arr[:, :, 2].copy()
                arr[:, :, 2] += candidates[predictor][j] - before.mean()
                np.testing.assert_allclose(np.diff(arr[:,:,2],axis=1),np.diff(before,axis=1),atol=1e-10)
                np.testing.assert_array_equal(arr[:,:,:2], old[key][:,:,:2])
                preds[key+"_"+label] = arr
        rows.append(dict(origin=row["origin"], predictions_mm={k:a.tolist() for k,a in preds.items()},
                         goals=study.choices(preds)))
    return dict(selected=selected, development_mae_mm=[dict(spec=s,mae=maes[s]) for s in SPECS],
                training_origins=[r["origin"] for r in train],rows=rows)


def label_map(ids):
    return {i: study.physical(i, exact=False)[0] for i in ids}


def seal():
    data = study.read(HERE / "observations.json")
    assert [r["origin"] for r in data] == list(study.DEV + study.TEST)
    train = [r for r in data if r["origin"] in study.DEV]
    test = [r for r in data if r["origin"] in study.TEST]
    result = predict(train, test, label_map(study.DEV))
    archived = study.read(study.SEAL)
    for r in result["rows"]:
        old = archived["test"][str(r["origin"])]["live"]
        for goal, scores in r["goals"].items():
            for m in BASE:
                np.testing.assert_allclose(scores["scores_mm"][m], old[goal]["scores_mm"][m], rtol=0,atol=1e-9)
                assert scores["choices"][m] == old[goal]["choices"][m]
    result["digests"] = {p:study.sha(HERE/p) for p in ("protocol.md","predict.py","observations.json")}
    study.freeze(HERE / "sealed.json", result)
    print("Sealed choices for",len(test),"starts. Development selected",result["selected"],flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("prepare","seal"))
    phase = parser.parse_args().phase
    (prepare if phase=="prepare" else seal)()
