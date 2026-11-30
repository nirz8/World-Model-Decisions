"""Verify paired timing interventions and quantify handle contact on case 6101."""
import json

import numpy as np

from audit import HERE, NEW, OUTPUTS, read


def main():
    closure = OUTPUTS / "cabinet_closure_2026-11-29"
    assert (closure / "batch.status").read_text().strip() == "0"
    target = np.array(read(NEW / "results/6101-wrist_staged/before.json")["wrist"]["target"])
    report = []
    for route in ("wrist_staged", "fixed_staged"):
        old = NEW / "results" / ("6101-" + route)
        reference = read(old / "result.json")
        commands = np.load(old / "actions.npy")
        for timing, cut in (("before_pull", 20), ("after_pull", 160)):
            dest = closure / "results" / ("6101-" + route + "-" + timing)
            result = read(dest / "result.json")
            assert result["original_decision_sha"] == reference["original_decision_sha"]
            actions = np.load(dest / "actions.npy")
            stop = cut + 12
            np.testing.assert_array_equal(actions[cut:stop], np.tile(np.r_[np.zeros(6), 1.], (12, 1)))
            np.testing.assert_array_equal(np.concatenate([actions[:cut], actions[stop:]]), commands)
            trace = result["trace"]
            assert len(trace) == 173 and [r["t"] for r in trace] == list(range(173))
            assert trace[:cut+1] == reference["trace"][:cut+1]
            opening = np.array([r["hinge"] for r in trace]) / (np.pi / 2)
            np.testing.assert_allclose(opening, [r["opening"] for r in trace], rtol=0, atol=1e-9)
            assert (opening >= .9).tolist() == [r["success"] for r in trace]
            hits = np.flatnonzero(opening >= .9).tolist()
            assert result["first_success"] == next(iter(hits), None)
            def both(row):
                return all(any(f"finger{j}_" in geom for geom in row["contacts"]) for j in (1, 2))
            start = 32 if timing == "before_pull" else 20
            contacts = [r["t"] for r in trace if r["contacts"]]
            bilateral = [r["t"] for r in trace if both(r)]
            fridge = [r for r in trace if any("robot0_link7_collision/fridge" in pair
                                               for pair in r["robot_environment_contacts"])]
            with np.load(dest / f"step{start}/observed.npz") as obs:
                closure_at_pull = 1000 * abs(obs["robot0_gripper_qpos"]).sum()
            report.append(dict(route=route, timing=timing, pull_starts_at=start+1,
                               max_open_160=float(opening[:161].max()), max_open_172=float(opening.max()),
                               final_open=float(opening[-1]), first_success=next(iter(hits), None),
                               first_touch=next(iter(contacts), None), last_touch=contacts[-1] if contacts else None,
                               first_bilateral=next(iter(bilateral), None), both_fingers_before_pull=both(trace[start]),
                               both_fingers_at_end=both(trace[-1]), contact_steps=len(contacts),
                               first_arm_fridge_step=fridge[0]["t"] if fridge else None,
                               opening_at_first_arm_fridge=fridge[0]["opening"] if fridge else None,
                               arm_fridge_steps=len(fridge),
                               jaw_joint_span_before_pull_mm=closure_at_pull,
                               pad_to_visual_target_before_pull_mm=1000*np.linalg.norm(target-trace[start]["pad"])))
    (HERE / "closure-results.json").write_text(json.dumps(report, indent=2)+"\n")
    for r in report:
        print(r["route"], r["timing"], round(100*r["max_open_172"], 2), r["first_touch"], r["last_touch"],
              r["first_bilateral"], round(r["jaw_joint_span_before_pull_mm"], 1))


if __name__ == "__main__":
    main()
