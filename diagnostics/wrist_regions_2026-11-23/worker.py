"""Change only selected regions of the saved endpoint wrist images before encoding."""
import json
import os

import numpy as np
import torch

from view_helpers import (
    INPUT, OUT, FIELDS, CosmosCandidateModel, array, capture_encoding, digest,
    encode_evidence, get_context, read_bundle, read_candidate, repeated_vector_mean, score,
)


def blend(base, donor, mask):
    assert base.shape == donor.shape == (224, 224, 3)
    assert base.dtype == donor.dtype == np.uint8
    positions = np.arange(224)
    weights = np.zeros((3, 224), dtype=np.int32)
    weights[0] = 256
    for index, cut in enumerate((75, 149)):
        ramp = np.clip((positions - cut + 8) * 16 + 8, 0, 256)
        weights[index] -= ramp
        weights[index + 1] += ramp
    assert np.all(weights.sum(axis=0) == 256) and weights.min() == 0
    selected = [bool(mask & bit) for bit in (1, 2, 4)]
    alpha = weights[selected].sum(axis=0, dtype=np.int32)[:, None, None]
    return (((256 - alpha) * base + alpha * donor + 128) // 256).astype(np.uint8)


@torch.inference_mode()
def main():
    gpu = int(os.environ['CUDA_VISIBLE_DEVICES'])
    assigned = {2: 195, 3: 197}[gpu]
    adapter = CosmosCandidateModel(execution_profile='torch-reference', precision='bfloat16')
    model = adapter.model
    assert model.config.state_t == 11 and not adapter.cfg.mask_current_state_action_for_value_prediction
    current, manifest = read_bundle(INPUT / 'current')
    checks = json.loads((INPUT / 'region_controls.json').read_text())
    recorded = {}
    for plan in (195, 196, 197):
        with np.load(INPUT / f'{plan}-actual.npz') as saved:
            recorded[plan] = {key: saved[key] for key in FIELDS}
    results = []
    wrist = FIELDS[0]
    for plan in (assigned, 196):
        prediction, cm = read_candidate(INPUT / str(plan), manifest['digest'])
        native = torch.from_numpy(np.load(INPUT / f'{plan}-native.npy')).cuda()
        actual = torch.from_numpy(np.load(INPUT / f'{plan}-actual.npy')).cuda()
        norm = repeated_vector_mean(array(actual[0, :, 6]))
        context, (video, clean) = capture_encoding(model, lambda: get_context(
            adapter, current, manifest['instruction'], prediction, cm, native))
        np.savez_compressed(OUT / f'context-{plan}.npz', video=array(video))
        masks = (0, 7, 1, 2, 4, 3, 5, 6) if plan == assigned else (
            (0, 1, 2, 3) if gpu == 2 else (7, 4, 5, 6))
        conditions = [('correct', mask) for mask in masks]
        if plan == assigned:
            conditions.extend(('exchange', mask) for mask in (7, 1, 2, 4, 3, 5, 6))
        for family, mask in conditions:
            images = recorded[plan].copy()
            if family == 'correct':
                base, donor = prediction[wrist], recorded[plan][wrist]
            else:
                base, donor = recorded[plan][wrist], recorded[392 - plan][wrist]
            images[wrist] = blend(base, donor, mask)
            (latent, encoded, _), (modified, _) = capture_encoding(model, lambda: encode_evidence(
                model, video, clean, actual, images, norm))
            assert torch.equal(latent[:, :, :7], actual[:, :, :7])
            assert torch.equal(latent[:, :, 10:], actual[:, :, 10:])
            prefix = f'{family}-{mask}-{plan}'
            np.savez_compressed(OUT / (prefix + '.npz'), input=array(latent), encoded_cameras=array(encoded[:, :, 7:10]))
            video_hash = digest(array(modified))
            for seed in (405, 406, 407):
                value, output = score(adapter, context, latent, seed)
                tag = f'{prefix}-{seed}'
                if tag in checks:
                    assert checks[tag] == dict(value=value, output=digest(output))
                np.savez_compressed(OUT / (tag + '.npz'), value_frame=output[:, :, 10])
                row = dict(family=family, mask=mask, plan=plan, seed=seed, value=value, tag=tag,
                           input_file=prefix + '.npz', video_sha256=video_hash)
                (OUT / (tag + '.json')).write_text(json.dumps(row))
                results.append(row)
    assert len(results) == 57
    (OUT / 'completed.json').write_text(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
