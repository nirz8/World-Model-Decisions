"""Video-token compatibility check; unchanged visual evidence and stage rubric."""
from .roboreward import PROMPT as IMAGE_PROMPT,validate_public as image_validate
import hashlib

PROMPT=IMAGE_PROMPT.replace('The three images are simultaneous LEFT, RIGHT and WRIST camera views of ONE\nstate, not a time sequence.',
    'The three short static videos show simultaneous LEFT, RIGHT and WRIST camera\nviews of ONE final state. Each view repeats the same frame twice only to encode\nit as video; there is no observed motion between the repeated frames.')
PROMPT_SHA=hashlib.sha256(PROMPT.encode()).hexdigest()
def validate_public(pack):
    if pack.get('prompt')!=PROMPT or pack.get('prompt_sha256')!=PROMPT_SHA:
        raise ValueError('Video prompt changed')
    image_validate(dict(pack,prompt=IMAGE_PROMPT,prompt_sha256=hashlib.sha256(IMAGE_PROMPT.encode()).hexdigest()))
    return pack
