"""Source-integrated joint proposal adapter; real inference still needs qualification."""
from pathlib import Path
from ..ports import COSMOS_ROBOCASA_V1


def sampling_profile(runtime_profile, steps):
    if type(steps) is not int or steps not in (5, 20):
        raise ValueError('Only the standard5 and frozen20-step profiles are allocated')
    # Preserve the existing default candidate identity and every continuation.
    if steps == 5:
        return runtime_profile
    return dict(runtime_profile, joint_denoising_steps=steps)


class CosmosCandidateModel:
    interface = COSMOS_ROBOCASA_V1

    def __init__(self, asset_root="/models", workspace="/opt/cosmos-policy", lock_path="/workspace/configs/assets.lock.json",
                 execution_profile="native", precision="bfloat16"):
        import os
        import pickle
        import torch
        import json
        if execution_profile not in {"native", "torch-reference"}:
            raise ValueError("Unknown model execution profile")
        patch_file = Path(workspace) / "wmd-patches.json"
        patch_record = json.loads(patch_file.read_text()) if patch_file.is_file() else None
        is_reference = patch_record and any(p["name"] == "0002-dgx-torch-reference.patch" for p in patch_record["patches"])
        overrides = []
        if execution_profile == "torch-reference":
            if not is_reference or precision not in {"bfloat16", "float16", "float32"} or os.environ.get("WMD_REFERENCE_DTYPE") != precision:
                raise ValueError("Reference source, explicit dtype and environment must agree")
            overrides = ["model.config.net.atten_backend=torch", f"model.config.precision={precision}"]
        elif is_reference or precision != "bfloat16":
            raise ValueError("Native profile cannot silently use reference patches or changed precision")
        self.runtime_profile = {"execution_profile": execution_profile, "precision": precision,
                                "patch_record": patch_record, "native_parity_qualified": False}
        from ..assets import verify_model_assets
        verify_model_assets(asset_root, lock_path)
        from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import PolicyEvalConfig
        from cosmos_policy.experiments.robot.cosmos_utils import load_dataset_stats, t5_text_embeddings_cache
        from cosmos_policy._src.predict2.utils.model_loader import load_model_from_checkpoint
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA unavailable")
        a = Path(asset_root)
        paths = {"checkpoint": a / "policy/Cosmos-Policy-RoboCasa-Predict2-2B.pt",
                 "stats": a / "policy/robocasa_dataset_statistics.json",
                 "embeddings": a / "policy/robocasa_t5_embeddings.pkl",
                 "tokenizer": a / "tokenizer/tokenizer.pth"}
        if any(not p.is_file() for p in paths.values()):
            raise FileNotFoundError("Provision and verify all locked model assets first")
        os.chdir(workspace)  # This adapter runs in its own worker process/container.
        self.cfg = PolicyEvalConfig(
            config="cosmos_predict2_2b_480p_robocasa_50_demos_per_task__inference",
            ckpt_path=str(paths["checkpoint"]), dataset_stats_path=str(paths["stats"]),
            t5_text_embeddings_path=str(paths["embeddings"]), randomize_seed=False,
        )
        # Match the official evaluator's deterministic-mode and initialization setup.
        from cosmos_policy.utils.utils import set_seed_everywhere
        if self.cfg.deterministic:
            os.environ["DETERMINISTIC"] = "True"
        set_seed_everywhere(self.cfg.seed)
        self.runtime_profile.update(initialization_seed=self.cfg.seed,
                                    deterministic=self.cfg.deterministic,
                                    cudnn_deterministic=torch.backends.cudnn.deterministic,
                                    cudnn_benchmark=torch.backends.cudnn.benchmark)
        # Explicit override prevents tokenizer selection from a moving HF default revision.
        self.model, self.config = load_model_from_checkpoint(
            experiment_name=self.cfg.config, s3_checkpoint_dir=self.cfg.ckpt_path,
            config_file=self.cfg.config_file, load_ema_to_reg=False,
            experiment_opts=[f"model.config.tokenizer.vae_pth={paths['tokenizer']}", *overrides],
        )
        self.model.eval().to("cuda")
        self.stats = load_dataset_stats(str(paths["stats"]))
        # Public pinned/hash-verified pickle only. Avoid the upstream writable .lock
        # and online fallback in a read-only asset mount. Same tensor/device mapping.
        with paths["embeddings"].open("rb") as f:
            embeddings = pickle.load(f)
        if not isinstance(embeddings, dict) or not embeddings:
            raise ValueError("Invalid pinned embeddings dictionary")
        t5_text_embeddings_cache.clear()
        t5_text_embeddings_cache.update({k: v.to("cuda") if isinstance(v, torch.Tensor) else v
                                         for k, v in embeddings.items()})

    def generate(self, observation, instruction, seed, *, denoising_steps=5):
        profile = sampling_profile(self.runtime_profile, denoising_steps)
        import numpy as np
        import torch
        from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
        from cosmos_policy.experiments.robot.cosmos_utils import get_action, t5_text_embeddings_cache
        if instruction not in t5_text_embeddings_cache:
            raise ValueError("Instruction missing from pinned embeddings; no online text-encoder fallback")
        obs = prepare_observation(observation, flip_images=self.cfg.flip_images)
        with torch.inference_mode():
            result = get_action(self.cfg, self.model, self.stats, obs, instruction,
                                seed=seed, randomize_seed=False,
                                num_denoising_steps_action=denoising_steps,
                                generate_future_state_and_value_in_parallel=True)
        actions = np.asarray(result["actions"])
        if actions.shape != (32, 7) or not np.isfinite(actions).all():
            raise ValueError(f"Unexpected complete action chunk {actions.shape}")
        # No truncation here. Preserve native future/value slots for qualified decoding later.
        return {"actions": actions, "future_image_predictions": result["future_image_predictions"],
                "value_prediction": result["value_prediction"], "seed": seed, "runtime_profile": profile}
