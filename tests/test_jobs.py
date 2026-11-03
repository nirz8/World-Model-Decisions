import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from wmd.jobs import launch

ROOT = Path(__file__).resolve().parents[1]


class Jobs(unittest.TestCase):
    def run_job(self, root, name, code, timeout=5, extra=()):
        return launch(root, name, [sys.executable, "-c", code, *extra], timeout,
                      ROOT, ROOT / "scripts/run_job.py")

    def test_literal_arguments_and_exit_status(self):
        with tempfile.TemporaryDirectory() as d:
            literal = "$(touch unwanted); space ' quote"
            folder, result = self.run_job(d, "literal", "import sys; print(sys.argv[1]); sys.exit(7)", extra=[literal])
            self.assertEqual((folder / "stdout.log").read_text().strip(), literal)
            self.assertEqual(result["state"], "failed")
            self.assertEqual(result["exit_code"], 7)

    def test_duplicate_job_cannot_rerun_or_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            folder, _ = self.run_job(d, "once", "print('first')")
            before = (folder / "result.json").read_bytes()
            with self.assertRaises(FileExistsError):
                self.run_job(d, "once", "print('second')")
            self.assertEqual((folder / "result.json").read_bytes(), before)

    def test_timeout_kills_child_that_ignores_term(self):
        with tempfile.TemporaryDirectory() as d:
            marker = Path(d) / "escaped"
            child = ("import signal,time,pathlib; signal.signal(signal.SIGTERM,signal.SIG_IGN); "
                     f"time.sleep(2.5); pathlib.Path({str(marker)!r}).write_text('escaped')")
            parent = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child!r}]); time.sleep(20)"
            _, result = self.run_job(d, "timeout", parent, timeout=.5)
            self.assertEqual(result["state"], "timed_out")
            time.sleep(2.6)
            self.assertFalse(marker.exists())

    def test_failed_exec_is_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            folder, result = launch(d, "missing", [str(Path(d)/"no-executable")], 5,
                                    ROOT, ROOT / "scripts/run_job.py")
            self.assertEqual(result["state"], "launch_failed")
            self.assertIsNone(result["exit_code"])
            self.assertEqual(json.loads((folder / "result.json").read_text())["state"], "launch_failed")

    def test_invalid_limits_or_job_paths_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as d:
            for name, duration in [("../escape", 1), ("valid", 0), ("valid", float("nan"))]:
                with self.assertRaises(ValueError):
                    self.run_job(d, name, "raise RuntimeError('must not run')", duration)

    def test_missing_git_does_not_block_a_cpu_job(self):
        with tempfile.TemporaryDirectory() as d:
            with patch("wmd.jobs.subprocess.run", side_effect=FileNotFoundError("git")):
                folder, result = self.run_job(d, "without-git", "print('ok')")
            self.assertEqual(result["state"], "succeeded")
            spec = json.loads((folder / "job.json").read_text())
            self.assertIsNone(spec["git_commit"])
            self.assertIsNone(spec["git_status"])
