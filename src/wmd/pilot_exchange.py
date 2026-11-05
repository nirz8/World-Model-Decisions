"""Small exclusive, atomic file messages for isolated development workers."""
import json
import os
from pathlib import Path
import re
import time


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,90}", value):
        raise ValueError("Expected a plain artifact label")
    return value


def publish(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name(path.name + ".pending")
    with pending.open("x") as f:
        json.dump(value, f, allow_nan=False, sort_keys=True)
        f.write("\n")
    try:
        os.link(pending, path)  # Atomic visibility; an existing result cannot be replaced.
    finally:
        pending.unlink()


def receive(path, timeout=120, check=None):
    until = time.monotonic() + timeout
    while not Path(path).is_file():
        if check:
            check()
        if time.monotonic() >= until:
            raise TimeoutError(f"No completed message: {path}")
        time.sleep(.1)
    result = json.loads(Path(path).read_text())
    if result.get("status") == "error":
        raise RuntimeError(f"Worker failed: {result}")
    return result
