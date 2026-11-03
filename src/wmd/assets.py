"""Local artifact verification; hashes must be resolved before model deserialization."""
import hashlib
import json
import re
from pathlib import Path


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_asset(path, expected_sha256):
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("Artifact content hash is unresolved")
    actual = sha256_file(path)
    if actual != expected_sha256:
        raise ValueError(f"Artifact checksum mismatch: {path}")
    return actual


def verify_model_assets(asset_root, lock_path):
    root = Path(asset_root)
    lock = json.loads(Path(lock_path).read_text())
    result = {}
    for group, paths in {"policy": ["Cosmos-Policy-RoboCasa-Predict2-2B.pt", "robocasa_dataset_statistics.json", "robocasa_t5_embeddings.pkl"],
                         "tokenizer": ["tokenizer/tokenizer.pth"]}.items():
        files = {f["path"]: f for f in lock[group]["files"]}
        for name in paths:
            local = root / "policy" / name if group == "policy" else root / name
            result[str(local)] = verify_asset(local, files[name].get("sha256"))
    return result
