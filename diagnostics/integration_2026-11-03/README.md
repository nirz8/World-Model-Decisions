# Integration qualification, 3 November 2026

Small executed engineering checks. See results.json for scope, hashes and unresolved boundaries. The GPU arithmetic check used an existing read-only PandaVLA image; no PandaSim project was mounted or changed. Simulator checks used the new wmd-sim image.

- 8 core tests and 13 earlier candidate-record tests passed inside the new CPU container.
- Source arm-controller config matched the official data-only pickle exactly.
- RoboCasa/robosuite package imports and source controller composition passed; no kitchen environment was instantiated.
- MuJoCo 3.2.6 rendered a primitive known scene using NVIDIA EGL. Three fresh contexts agreed; a known geometry move changed pixels; restoration recovered the original image and integration state exactly.
- Local BF16 matrix multiplication passed with Torch2.11.0/CUDA13.0. This does not qualify the model's Torch2.7/CUDA12.8 profile.

No Cosmos checkpoint loaded, model prediction, kitchen rollout, task outcome, policy training or hardware experiment. The scene is synthetic engineering geometry, not a research dataset. Exact package freeze and image identities are included; full build logs remain in ignored outputs/. Model assets are not in Git. Tokenizer access was granted after an initial denial and the metadata check then passed. Remote 5090 reachability remains unresolved until the user-authenticated connection is available.
