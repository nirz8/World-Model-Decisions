"""Rescore saved futures while choosing the source of each future channel."""
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.candidate_bundle import CAMERAS, read_candidate
from wmd.endpoint_oracle import clone
from wmd.observation_bundle import read_bundle

INPUT = Path('/inputs')
OUT = Path('/out')
PLANS = (195, 196, 197)
SEEDS = (405, 406, 407)


def get_context(adapter, current, instruction, candidate, manifest, base):
    from cosmos_policy.experiments.robot.cosmos_utils import get_action
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    model = adapter.model
    generate = model.generate_samples_from_batch
    calls = []

    def replay(batch, **kwargs):
        assert not calls and kwargs['return_orig_clean_latent_frames'] and int(batch['num_conditional_frames']) == 5
        model._normalize_video_databatch_inplace(batch)
        model._augment_image_dim_inplace(batch)
        _, clean = model.get_x0_fn_from_batch(batch, 1.5, is_negative_prompt=False, skip_vae_encoding=False,
                                              return_orig_clean_latent_frames=True)
        calls.append(True)
        return base.clone(), clean

    model.generate_samples_from_batch = replay
    try:
        context = get_action(adapter.cfg, model, adapter.stats, prepare_observation(current, flip_images=adapter.cfg.flip_images),
                             instruction, seed=manifest['seed'], randomize_seed=False, num_denoising_steps_action=5,
                             generate_future_state_and_value_in_parallel=True)
    finally:
        model.generate_samples_from_batch = generate
    assert len(calls) == 1 and torch.equal(context['generated_latent'], base)
    np.testing.assert_array_equal(context['actions'], candidate['actions'])
    assert context['value_prediction'] == manifest['value']
    for camera in CAMERAS:
        np.testing.assert_array_equal(context['future_image_predictions'][camera], candidate[camera])
    return context['data_batch']


def score(adapter, context, latent, seed):
    from cosmos_policy.experiments.robot.cosmos_utils import get_value_prediction
    model = adapter.model
    generate = model.generate_samples_from_batch
    outputs = []
    source = latent.clone()

    def trace(batch, **kwargs):
        assert int(batch['num_conditional_frames']) == 10 and kwargs['num_steps'] == 5 and kwargs['seed'] == seed
        assert torch.equal(kwargs['previous_generated_latent'], source)
        output = generate(batch, **kwargs)
        assert torch.equal(output[:, :, :10], source[:, :, :10]) and torch.isfinite(output).all()
        outputs.append(output.detach().float().cpu().numpy())
        return output

    model.generate_samples_from_batch = trace
    try:
        value = get_value_prediction(adapter.cfg, model, clone(context), [latent], seed=seed,
                                     randomize_seed=False, num_denoising_steps_value=5)['value_prediction']
    finally:
        model.generate_samples_from_batch = generate
    assert len(outputs) == 1 and torch.equal(source, latent)
    return value, outputs[0]


@torch.inference_mode()
def main():
    adapter = CosmosCandidateModel(execution_profile='torch-reference', precision='bfloat16')
    assert not adapter.cfg.mask_current_state_action_for_value_prediction and adapter.model.config.state_t == 11
    current, manifest = read_bundle(INPUT/'current')
    anchors = json.loads((INPUT/'anchors.json').read_text())
    sources = {}
    contexts = {}
    for plan in PLANS:
        for name in ('bridge', 'actual', 'native'):
            sources[plan, name] = torch.from_numpy(np.load(INPUT/f'{plan}-{name}.npy')).cuda()
        base = sources[plan, 'native']
        candidate, cm = read_candidate(INPUT/str(plan), manifest['digest'])
        contexts[plan] = get_context(adapter, current, manifest['instruction'], candidate, cm, base)
        for name in ('bridge', 'actual'):
            assert torch.equal(base[:, :, :6], sources[plan, name][:, :, :6])
            assert torch.equal(base[:, :, 10:], sources[plan, name][:, :, 10:])

    results = []
    # Replay both historical anchors across all plans before supplying any hybrids.
    conditions = ('bridge', 'actual', 'camera_only', 'state_only', 'exchange_camera', 'exchange_state', 'exchange_both')
    for condition in conditions:
        for plan in PLANS:
            peer = {195:197, 196:196, 197:195}[plan]
            if condition.startswith('exchange') and peer == plan:
                continue
            camera_plan = peer if condition in ('exchange_camera','exchange_both') else plan
            state_plan = peer if condition in ('exchange_state','exchange_both') else plan
            camera_source = 'bridge' if condition in ('bridge','state_only') else 'actual'
            state_source = 'bridge' if condition in ('bridge','camera_only') else 'actual'
            latent = sources[plan, 'bridge'].clone()
            latent[:, :, 6] = sources[state_plan, state_source][:, :, 6]
            latent[:, :, 7:10] = sources[camera_plan, camera_source][:, :, 7:10]
            for repeat, seed in enumerate(SEEDS):
                value, output = score(adapter, contexts[plan], latent, seed)
                if condition in ('bridge','actual'):
                    earlier = anchors[f'{plan}-joint-r{repeat}-{condition}']
                    assert value == earlier['value'] and hashlib.sha256(output.tobytes()).hexdigest() == earlier['output']
                tag = f'{condition}-{plan}-{seed}'
                np.savez_compressed(OUT/(tag+'.npz'), input=latent.float().cpu().numpy(), output=output)
                row = dict(plan=plan, seed=seed, condition=condition, value=value, tag=tag)
                (OUT/(tag+'.json')).write_text(json.dumps(row))
                results.append(row)
    assert len(results) == 54
    (OUT/'completed.json').write_text(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
