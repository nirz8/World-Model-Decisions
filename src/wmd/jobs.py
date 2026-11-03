"""Bounded foreground-process jobs; optional tmux persistence, no scheduler.

Commands are operator-supplied argv, never taken from model output. Timeout
cleanup covers the command's process group, not detached Docker containers.
"""
import json
import math
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()


def write_once(path, value):
    with Path(path).open("x") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")


def stop_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=1)
    except subprocess.TimeoutExpired:
        pass
    # Even if the group leader exited, a child may have ignored SIGTERM.
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def execute(job_dir):
    job_dir = Path(job_dir)
    spec = json.loads((job_dir / "job.json").read_text())
    write_once(job_dir / "worker.json", {"pid": os.getpid(), "started_at": now()})
    started = time.monotonic()
    proc = None
    state, code, error = "launch_failed", None, None

    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f"signal {signum}")

    old = {s: signal.signal(s, interrupted) for s in (signal.SIGTERM, signal.SIGINT)}
    try:
        with (job_dir / "stdout.log").open("x") as out, (job_dir / "stderr.log").open("x") as err:
            proc = subprocess.Popen(spec["argv"], cwd=spec["cwd"], stdout=out,
                                    stderr=err, start_new_session=True)
            try:
                code = proc.wait(timeout=spec["timeout_seconds"])
                state = "succeeded" if code == 0 else "failed"
            except subprocess.TimeoutExpired:
                state = "timed_out"
                stop_group(proc)
                code = proc.returncode
    except KeyboardInterrupt as exc:
        state, error = "interrupted", str(exc)
        if proc is not None:
            stop_group(proc)
            code = proc.returncode
    except OSError as exc:
        error = str(exc)
    finally:
        for s, handler in old.items():
            signal.signal(s, handler)
    result = {"schema_version": "wmd.job-result.v1", "state": state,
              "exit_code": code, "error": error, "finished_at": now(),
              "elapsed_seconds": time.monotonic() - started}
    write_once(job_dir / "result.json", result)
    return result


def launch(root, job_id, argv, timeout_seconds, cwd, worker_script, detach=False):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", job_id):
        raise ValueError("Job ID must contain only letters, digits, underscores and hyphens")
    if not argv or any(not isinstance(x, str) or "\0" in x for x in argv):
        raise ValueError("Expected a nonempty command argument list")
    if isinstance(timeout_seconds, bool) or not math.isfinite(timeout_seconds) or not 0 < timeout_seconds <= 86400:
        raise ValueError("Explicit timeout must be between 0 and 86400 seconds")
    cwd = Path(cwd).resolve(strict=True)
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    job_dir = root / job_id
    job_dir.mkdir()  # An existing job, including an incomplete one, is never overwritten.
    def git(args):
        try:
            p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
        except OSError:
            return None  # Git metadata is unavailable in the minimal CPU image.
        return p.stdout.strip() if p.returncode == 0 else None
    write_once(job_dir / "job.json", {
        "schema_version": "wmd.job.v1", "job_id": job_id, "argv": argv,
        "cwd": str(cwd), "timeout_seconds": timeout_seconds, "created_at": now(),
        "git_commit": git(["rev-parse", "HEAD"]),
        "git_status": git(["status", "--porcelain"]),
        "scope": "host foreground process group; Docker daemon cleanup not qualified",
    })
    if detach:
        command = shlex.join([sys.executable, str(Path(worker_script).resolve()), "--worker", str(job_dir)])
        try:
            subprocess.run(["tmux", "-L", "wmd", "new-session", "-d", "-s", "wmd-" + job_id, command],
                           check=True, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError) as exc:
            write_once(job_dir / "result.json", {"schema_version": "wmd.job-result.v1",
                       "state": "launch_failed", "exit_code": None,
                       "error": str(exc), "finished_at": now()})
            raise
        return job_dir, None
    return job_dir, execute(job_dir)
