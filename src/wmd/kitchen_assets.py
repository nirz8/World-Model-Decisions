"""Verify and assemble the pinned kitchen asset tree without importing robotics."""
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.request
import zipfile

from .assets import sha256_file, verify_asset
from .core import digest


def fetch_archive(item, root):
    target = Path(root) / item["filename"]
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        verify_asset(target, item["sha256"])
        return target
    fd, name = tempfile.mkstemp(prefix=".download-", dir=target.parent)
    temp = Path(name)
    started, size = time.monotonic(), 0
    try:
        with os.fdopen(fd, "wb") as out, urllib.request.urlopen(item["url"], timeout=45) as response:
            if response.status != 200:
                raise ValueError("Expected a complete archive response")
            while True:
                block = response.read(4 * 1024 * 1024)
                if not block:
                    break
                size += len(block)
                if size > item["size"] or time.monotonic() - started > 1200:
                    raise ValueError("Archive download exceeded its byte/time budget")
                out.write(block)
        if size != item["size"]:
            raise ValueError("Archive size mismatch")
        verify_asset(temp, item["sha256"])
        os.link(temp, target)  # Publish without overwriting another download.
    finally:
        temp.unlink(missing_ok=True)
    return target


def extract_archive(archive, destination, expected_root):
    destination = Path(destination).resolve()
    seen, overwritten, skipped, files = set(), [], 0, 0
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            path = PurePosixPath(member.filename)
            if (path.is_absolute() or ".." in path.parts or "\\" in member.filename
                    or not path.parts or ":" in path.parts[0]):
                raise ValueError("Unsafe archive path")
            if path.parts[0] == "__MACOSX" or path.name == ".DS_Store":
                skipped += 1
                continue
            if path.parts[0] != expected_root:
                raise ValueError("Unexpected archive root")
            mode = stat.S_IFMT(member.external_attr >> 16)
            if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError("Links and special files are not supported")
            target = destination.joinpath(*path.parts)
            if not target.resolve().is_relative_to(destination):
                raise ValueError("Archive target escaped destination")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if path in seen:
                raise ValueError("Duplicate archive file")
            seen.add(path)
            if target.exists():
                overwritten.append(str(path))
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(member) as source, target.open("wb") as out:
                shutil.copyfileobj(source, out)
            files += 1
    return {"files": files, "metadata_members_skipped": skipped, "overwritten_source_paths": overwritten}


def tree_index(root):
    root = Path(root)
    index = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("Asset tree contains a symbolic link")
        if path.is_file():
            index.append({"path": path.relative_to(root).as_posix(), "size": path.stat().st_size,
                          "sha256": sha256_file(path)})
    return index


def verify_prepared(root, lock):
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_text())
    index = json.loads((root / "index.json").read_text())
    if manifest["lock_digest"] != digest(lock) or digest(index) != manifest["tree_digest"]:
        raise ValueError("Prepared asset manifest does not match lock/index")
    if tree_index(root / "assets") != index:
        raise ValueError("Prepared asset contents changed")
    return manifest


def assemble(project, output, lock):
    project, output = Path(project), Path(output)
    prepared = output / "prepared"
    if prepared.exists():
        return verify_prepared(prepared, lock)
    source = project / lock["source"]["location"]
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=source, text=True).strip()
    if actual != lock["source"]["commit"] or dirty:
        raise ValueError("Source checkout must be clean at the locked revision")
    for item in lock["archives"]:
        archive = output / "archives" / item["filename"]
        if archive.stat().st_size != item["size"]:
            raise ValueError("Archive size mismatch")
        verify_asset(archive, item["sha256"])
    output.mkdir(parents=True, exist_ok=True)
    lockfile = output / ".assemble.lock"
    with lockfile.open("x"):
        pass
    stage = Path(tempfile.mkdtemp(prefix=".prepared-", dir=output))
    try:
        source_assets = source / "robocasa/models/assets"
        if any(p.is_symlink() for p in source_assets.rglob("*")):
            raise ValueError("Source assets contain symbolic links")
        shutil.copytree(source_assets, stage / "assets")
        extraction = {}
        for item in lock["archives"]:
            extraction[item["filename"]] = extract_archive(
                output / "archives" / item["filename"], stage / "assets" / item["parent"], item["root"])
        index = tree_index(stage / "assets")
        manifest = {"schema_version": "wmd.kitchen-prepared.v1", "lock_digest": digest(lock),
                    "source_commit": actual, "tree_digest": digest(index), "file_count": len(index),
                    "total_bytes": sum(x["size"] for x in index), "extraction": extraction,
                    "scope": "file integrity only; no environment/render qualification"}
        (stage / "index.json").write_text(json.dumps(index, indent=2) + "\n")
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        stage.rename(prepared)
        return manifest
    finally:
        if stage.exists():
            shutil.rmtree(stage)
        lockfile.unlink()
