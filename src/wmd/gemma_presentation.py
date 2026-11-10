"""Saved-data presentation diagnostic; no private labels in model inputs."""
import hashlib
from pathlib import Path
import re

import numpy as np
from PIL import Image

from wmd.gemma_judge import FACTS, PROMPT

STILL_PROMPT = '''The six pictures are labelled INITIAL LEFT, INITIAL RIGHT, INITIAL WRIST,
then FINAL LEFT, FINAL RIGHT, FINAL WRIST views of one scene.
Identify the movable mug with a handle; the coffee machine and its fixed
cylindrical parts are not the mug. Use the INITIAL pictures to identify the
mug's original counter position. Judge only its CURRENT state in the FINAL
pictures; the INITIAL pictures provide context.
''' + PROMPT[PROMPT.index('Answer three questions'):]

def read_rgb(root, descriptor):
    if descriptor is None:
        return None
    if set(descriptor) != {'file', 'sha256'} or descriptor['file'] != descriptor['sha256'] + '.png':
        raise ValueError('Nonopaque image descriptor')
    path = Path(root) / descriptor['file']
    if not path.exists():
        return None
    if hashlib.sha256(path.read_bytes()).hexdigest() != descriptor['sha256']:
        raise ValueError('Image checksum mismatch')
    with Image.open(path) as im:
        rgb = np.asarray(im.convert('RGB')).copy()
    if rgb.shape != (224, 224, 3):
        raise ValueError('Wrong RGB shape')
    return rgb

def final_guard(views, image_root):
    if len(views) != 3 or any(len(v) != 8 for v in views):
        raise ValueError('Expected three eight-frame views')
    reasons = []
    for i, view in enumerate(views):
        rgb = read_rgb(image_root, view[-1])
        if rgb is None:
            reasons.append({'view': i, 'reason': 'missing_final'})
        elif not np.any(rgb):
            reasons.append({'view': i, 'reason': 'exact_black_final'})
    return {'blocked': bool(reasons), 'reasons': reasons,
            'model_invoked': False,
            'answer': dict.fromkeys(FACTS, 'unclear') | {'evidence': 'Final image unavailable.'} if reasons else None}

def payload(processor, case, root):
    """Return exact native-processor tensors and public trace, without a model."""
    condition = case['condition']
    if condition not in ('video280', 'stills70', 'stills280'):
        raise ValueError('Unfrozen condition')
    guard = final_guard(case['views'], root)
    if guard['blocked']:
        return None, {'id': case['id'], 'guard': guard}
    frames = [[read_rgb(root, d) for d in v] for v in case['views']]
    if any(f is None for v in frames for f in v):
        raise ValueError('Missing context image')
    budget = 70 if condition == 'stills70' else 280
    if condition == 'video280':
        content = [{'type': 'video'} for _ in range(3)] + [{'type': 'text', 'text': PROMPT}]
        indices = case['frame_indices']; fps = 20.; total = indices[-1] + 1
        media = {'videos': [np.stack(v) for v in frames], 'videos_kwargs': {
            'max_soft_tokens': budget, 'do_sample_frames': False, 'video_metadata': [
            {'fps': fps, 'total_num_frames': total, 'duration': total/fps, 'frames_indices': indices}
            for _ in range(3)]}}
        pixel_key, pos_key = 'pixel_values_videos', 'video_position_ids'
        order = [f'{view}:{i}' for view in ('LEFT','RIGHT','WRIST') for i in indices]
    else:
        content = []; images = []; order = []
        for moment, index in (('INITIAL',0), ('FINAL',7)):
            for camera, view in zip(('LEFT','RIGHT','WRIST'), frames):
                label = moment + ' ' + camera
                content += [{'type': 'text', 'text': label}, {'type': 'image'}]
                images.append(view[index]); order.append(label)
        content.append({'type': 'text', 'text': STILL_PROMPT})
        media = {'images': [images], 'images_kwargs': {'max_soft_tokens': budget}}
        pixel_key, pos_key = 'pixel_values', 'image_position_ids'
    text = processor.apply_chat_template([{'role': 'user', 'content': content}], tokenize=False,
                                         add_generation_prompt=True, enable_thinking=False)
    tensors = processor(text=[text], **media, padding=True, return_mm_token_type_ids=True, return_tensors='pt')
    import torch
    pixels, positions = tensors[pixel_key], tensors[pos_key]
    assert torch.isfinite(pixels).all()
    valid = (positions[...,0] >= 0) & (positions[...,1] >= 0)
    patches = valid.sum(dim=-1)
    tokens = int((patches // 9).sum())
    token_id = processor.video_token_id if condition == 'video280' else processor.image_token_id
    assert int((tensors['input_ids'] == token_id).sum()) == tokens
    assert list(pixels.shape[:2]) == ([3,8] if condition == 'video280' else [6,budget*9])
    decoded = processor.tokenizer.decode(tensors['input_ids'][0], skip_special_tokens=False)
    timestamps = re.findall(r'\b\d\d:\d\d\b', decoded)
    if condition == 'video280':
        assert timestamps == [f'{int(i/fps//60):02d}:{int(i/fps%60):02d}' for i in indices]*3
    else:
        assert not timestamps
        assert all(decoded.index(a) < decoded.index(b) for a,b in zip(order,order[1:]))
    trace = {'id': case['id'], 'condition': condition, 'guard': guard, 'media_order': order,
             'max_soft_tokens': budget, 'visual_tokens': tokens, 'input_tokens': int(tensors['input_ids'].shape[1]),
             'pixel_shape': list(pixels.shape), 'valid_patches': patches.tolist(), 'timestamps': timestamps,
             'pixel_range': [float(pixels.min()),float(pixels.max())],
             'input_tensor_sha256': {k:hashlib.sha256(v.numpy().tobytes()).hexdigest() for k,v in tensors.items()}}
    return tensors, trace
