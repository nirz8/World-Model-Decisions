"""CPU-only inverse-patch audit of the exact prior video processor inputs."""
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image
import torch
from transformers import AutoProcessor
from wmd.assets import sha256_file
from wmd.roboreward_motion import validate_public

pack=validate_public(json.loads(Path('/inputs/pack.json').read_text()))
processor=AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False,
                                      min_pixels=224*224,max_pixels=224*224)
p=processor.video_processor.patch_size
m=processor.video_processor.merge_size
t=processor.video_processor.temporal_patch_size
report={'schema':'wmd.roboreward-payload-forensics.v1',
        'pack_sha256':sha256_file(Path('/inputs/pack.json')),'cases':[],
        'method':'Invert the installed patch permutation and normalization; compare every RGB value to original PNG frames.'}
for case in pack['cases']:
    videos=[]
    for view in case['views']:
        frames=[]
        for d in view:
            path=Path('/inputs/images')/d['file'];assert sha256_file(path)==d['sha256']
            frames.append(np.asarray(Image.open(path).convert('RGB')))
        videos.append(np.stack(frames))
    content=[{'type':'video'} for _ in videos]+[{'type':'text','text':pack['prompt']}]
    text=processor.apply_chat_template([{'role':'user','content':content}],tokenize=False,add_generation_prompt=True)
    indices=case['frame_indices'];fps=case['fps'];total=indices[-1]+1
    inputs=processor(text=[text],videos=videos,
        video_metadata=[{'fps':fps,'total_num_frames':total,'duration':total/fps,'frames_indices':indices} for _ in videos],
        do_sample_frames=False,padding=True,return_tensors='pt')
    packed=inputs['pixel_values_videos'];offset=0;views=[]
    for v,(gt,gh,gw) in enumerate(inputs['video_grid_thw'].tolist()):
        n=gt*gh*gw
        patches=packed[offset:offset+n];offset+=n
        reconstructed=patches.reshape(gt,gh//m,gw//m,m,m,3,t,p,p)
        reconstructed=reconstructed.permute(0,6,5,1,3,7,2,4,8).reshape(gt*t,3,gh*p,gw*p)
        # Model processor's recorded mean/std are .5/.5 in each channel.
        assert processor.video_processor.image_mean==[.5]*3 and processor.video_processor.image_std==[.5]*3
        rgb=((reconstructed+1)*127.5).round().clamp(0,255).to(torch.uint8).permute(0,2,3,1).numpy()
        assert rgb.shape==videos[v].shape
        difference=np.abs(rgb.astype(np.int16)-videos[v].astype(np.int16))
        assert difference.max()==0
        frame_data=[]
        for i,(raw,recovered,norm) in enumerate(zip(videos[v],rgb,reconstructed)):
            frame_data.append({'index':i,'raw_rgb_sha256':hashlib.sha256(raw.tobytes()).hexdigest(),
                'reconstructed_rgb_sha256':hashlib.sha256(recovered.tobytes()).hexdigest(),
                'raw_min':int(raw.min()),'raw_max':int(raw.max()),'raw_std':float(raw.std()),
                'normalized_min':float(norm.min()),'normalized_max':float(norm.max()),
                'all_black':bool(np.all(raw==0))})
        views.append({'camera_index':v,'max_rgb_difference':int(difference.max()),'frames':frame_data})
    assert offset==packed.shape[0]
    decoded=processor.tokenizer.decode(inputs['input_ids'][0],skip_special_tokens=False)
    markers=re.findall(r'<[0-9]+\.[0-9]+ seconds>',decoded)
    expected=[f'<{sum(indices[i:i+t])/t/fps:.1f} seconds>' for i in range(0,4,t)]*3
    assert markers==expected
    report['cases'].append({'id':case['id'],'views':views,'timestamp_markers':markers,
        'grid':inputs['video_grid_thw'].tolist(),'packed_tensor_sha256':hashlib.sha256(packed.numpy().tobytes()).hexdigest()})
assert not torch.cuda.is_initialized()
report.update(cuda_initialized=False,model_loaded=False,model_calls=0,
              frames_exactly_reconstructed=sum(len(v['frames']) for c in report['cases'] for v in c['views']))
Path('/out/payload-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'cases':len(report['cases']),'frames_exactly_reconstructed':report['frames_exactly_reconstructed'],
                  'all_checks_passed':True,'cuda_initialized':False,'model_calls':0}))
