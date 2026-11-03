# Explicit upstream patch series

Apply only to image copies of Cosmos commit `18a2accadf4e7a3531e56754102af5a24d2316da`.

`0001-defer-unused-training-checkpoints.patch` changes two eager `get_checkpoint_path` calls in experiment declarations to URI strings. This prevents unrelated base-video and ALOHA weights from being resolved at config import. The inference adapter supplies the local policy checkpoint and tokenizer explicitly. No training use is qualified. Source checkout remains clean; image/runtime provenance must include this patch's SHA256.

Check with `git -C external/cosmos-policy apply --check ../../patches/0001-defer-unused-training-checkpoints.patch`. No patch claims to fix the October rendering report.
