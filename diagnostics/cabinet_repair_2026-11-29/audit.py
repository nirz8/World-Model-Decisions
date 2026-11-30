"""Cross-check the development interventions against the original cabinet records."""
import json
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
OUTPUTS = HERE.parents[1] / "outputs"
NEW = OUTPUTS / HERE.name
OLD = OUTPUTS / "cabinet_choice_2026-11-29/results/cabinets"


def read(path):
    return json.loads(path.read_text())


def compare_rows(first, second):
    for key in ("t", "hinge", "success", "opening", "contacts", "pad"):
        assert first[key] == second[key], (key, first["t"], first[key], second[key])


def main():
    assert (NEW / "batch.status").read_text().strip() == "0"
    rows = []
    controls = {}
    for seed in (6102, 6101):
        source = OLD / str(seed) / "keep-0"
        routes = ("keep", "reseat") if seed == 6102 else ("keep", "reseat", "fixed_staged", "wrist_staged")
        for route in routes:
            slot = NEW / "results" / f"{seed}-{route}"
            result = read(slot / "result.json")
            info = read(slot / "before.json")
            assert info["original_decision_sha"] == read(source / "before.json")["prefix_and_plans_sha"]
            original = "keep" if route == "keep" else "reseat"
            historical = read(OLD / str(seed) / (original + "-0") / "result.json")
            archive_trace = historical["trace"][127:]
            trace = result["trace"]
            assert [r["t"] for r in trace] == list(range(161))
            signed_hinge = np.array([r["hinge"] for r in trace]) * (-1 if seed == 6102 else 1)
            opening = signed_hinge / (np.pi / 2)
            np.testing.assert_allclose(opening, [r["opening"] for r in trace], atol=1e-9, rtol=0)
            assert (opening >= .9).tolist() == [r["success"] for r in trace]
            first_success = next((r["t"] for r in trace if r["success"]), None)
            assert first_success == result["first_success"] and max(opening) == result["max_open"]
            actions = np.load(slot / "actions.npy")
            with np.load(source / "plans.npz") as bank:
                baseline = bank[original]
                if route in ("keep", "reseat"):
                    for row, old in zip(trace[:145], archive_trace[:145]):
                        compare_rows(row, old)
                    np.testing.assert_array_equal(actions[:144], baseline[:144])
                else:
                    compare_rows(trace[0], archive_trace[0])
                    np.testing.assert_array_equal(actions[20:144], baseline[20:144])
                np.testing.assert_array_equal(actions[156:], baseline[156:])
                assert np.any(actions[144:156] != baseline[144:156])
            if seed not in controls:
                controls[seed] = actions
            np.testing.assert_array_equal(actions[32:], controls[seed][32:])
            if route == "wrist_staged":
                fixed = np.load(NEW / "results" / f"{seed}-fixed_staged" / "actions.npy")
                np.testing.assert_array_equal(actions[:, 3:], fixed[:, 3:])
                np.testing.assert_array_equal(actions[:5], fixed[:5])
                np.testing.assert_array_equal(actions[15:], fixed[15:])
                assert np.any(actions[5:15] != fixed[5:15])
            touch = [r["t"] for r in trace if r["contacts"]]
            held = [r["t"] for r in trace if all(any(f"finger{j}_" in name for name in r["contacts"]) for j in (1, 2))]
            rows.append(dict(seed=seed, route=route, first_success=first_success,
                             max_open=float(opening.max()), final_open=float(opening[-1]),
                             max_step=int(opening.argmax()), baseline_max=historical["max_open"],
                             first_touch=min(touch, default=None), last_touch=max(touch, default=None),
                             both_fingers_at_20=20 in held, both_fingers_at_32=32 in held,
                             both_fingers_at_success=first_success in held,
                             both_fingers_at_end=160 in held, both_finger_steps=len(held),
                             any_contact_steps=len(touch), correction_world_m=info.get("correction_world_m")))
    (HERE / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
    for r in rows:
        print(r["seed"], r["route"], round(100*r["max_open"], 2), r["first_success"], r["first_touch"],
              r["both_fingers_at_20"], r["both_fingers_at_32"], r["last_touch"])


if __name__ == "__main__":
    main()
