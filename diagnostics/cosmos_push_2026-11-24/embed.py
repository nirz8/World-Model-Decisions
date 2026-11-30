"""Encode the exact custom instruction using the public pinned T5-11B checkpoint."""
import json,pickle
from pathlib import Path
import torch
from cosmos_policy._src.predict2.inference.get_t5_emb import CosmosT5TextEncoder,get_text_embedding

expected='5fdc64177b14b0f72437fea171a752c626733f67755842528c75b90cacd1c807'
assert Path('/encoder/weights.sha256').read_text().split()[0]==expected
prompt='Push the block past the post and over the finish line.'
encoder=CosmosT5TextEncoder(model_name='/encoder',device='cuda',local_files_only=True)
with open('/models/policy/robocasa_t5_embeddings.pkl','rb') as stream:reference=pickle.load(stream)
assert prompt not in reference
control=sorted(reference)[0]
with torch.inference_mode():
    def embed(s):
        e=get_text_embedding(s,encoder=encoder).cpu().to(torch.bfloat16)
        assert e.shape==(1,512,1024) and torch.isfinite(e).all()
        return e
    cached=reference[control].cpu().to(torch.float32);regenerated=embed(control).float()
    active=cached.abs().sum(-1)>0
    assert torch.equal(active,regenerated.abs().sum(-1)>0)
    cosine=float(torch.nn.functional.cosine_similarity(cached[active].flatten(),regenerated[active].flatten(),dim=0))
    assert cosine>.99,cosine
    target=embed(prompt)
    torch.save({'text':prompt,'embedding':target},'/out/task.pt')
    Path('/out/check.json').write_text(json.dumps({'text':prompt,'control_text':control,'control_cosine':cosine,'control_max_abs':float((cached-regenerated).abs().max()),'active_tokens':int((target.abs().sum(-1)>0).sum()),'weights_sha256':expected},indent=2))
