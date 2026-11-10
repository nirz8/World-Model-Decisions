"""CPU imports only: no model weights or CUDA initialization."""
import importlib.metadata
import json
import torch
from transformers import Qwen3VLForConditionalGeneration, AutoProcessor
from pathlib import Path

assert not torch.cuda.is_initialized()
report = {'versions': {n: importlib.metadata.version(n) for n in
                      ('torch', 'torchvision', 'transformers', 'tokenizers', 'accelerate', 'huggingface_hub')},
          'class': Qwen3VLForConditionalGeneration.__name__, 'cuda_initialized': False}
Path('/out/runtime.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report))
