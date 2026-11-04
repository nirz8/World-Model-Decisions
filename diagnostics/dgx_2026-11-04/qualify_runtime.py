"""Bounded DGX qualification; explicitly invoked stages, not a workload scheduler."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from wmd.assets import sha256_file
from wmd.jobs import launch, write_once

STEMS = {"core": "wmd-core-ec9ae1312cd7", "sim": "wmd-sim-f32f0febcb93",
         "reference": "wmd-reference-ab7ca14321c8"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["build-core", "build-sim", "build-reference", "cpu", "imports", "render"])
    p.add_argument("--run-id", required=True)
    p.add_argument("--gpu", type=int, default=0)
    args = p.parse_args()
    if ROOT != Path("/raid/users_data/nsassy/World-Model-Decisions") or os.getuid() != 1005:
        raise SystemExit("This diagnostic is restricted to the documented DGX project/account")
    # Bound compression/import CPU scheduling without changing machine configuration.
    cpus = sorted(os.sched_getaffinity(0))[:2]
    os.sched_setaffinity(0, cpus)
    for name, relative in [("SINGULARITY_CACHEDIR", "cache/singularity"),
                           ("SINGULARITY_TMPDIR", "tmp"), ("XDG_CACHE_HOME", "cache/xdg")]:
        os.environ[name] = str(ROOT / relative)
        (ROOT / relative).mkdir(parents=True, exist_ok=True)
    for key in ["SINGULARITY_BIND", "SINGULARITY_BINDPATH", "SINGULARITY_MOUNT"]:
        if os.environ.get(key):
            raise SystemExit(f"Unexpected inherited bind configuration: {key}")
    out = ROOT / "outputs/dgx_qualification_2026-11-04" / args.run_id
    out.mkdir()  # Never reuse an artifact directory.
    work = ROOT / "tmp" / args.run_id
    work.mkdir()
    kind = "reference" if args.stage == "build-reference" else ("core" if args.stage in ["build-core", "cpu"] else "sim")
    stem = STEMS[kind]
    archive = ROOT / "containers/archives" / (stem + ".tar")
    metadata = json.loads(archive.with_suffix(".json").read_text())
    if kind == "reference":
        expected = json.loads((ROOT / "diagnostics/dgx_limits_2026-11-04/evidence/reference-docker-build.json").read_text())
        if metadata["image_id"] != expected["image"]:
            raise SystemExit("Reference archive must identify the already-built pinned image")
    image = ROOT / "containers/sif" / (stem + ".sif")
    provenance = {"stage": args.stage, "cpu_affinity": cpus,
                  "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  "docker_image": metadata, "scope": "engineering check only; no research collection"}
    if args.stage.startswith("build-"):
        if image.exists():
            raise SystemExit("SIF already exists; verify it rather than overwriting")
        if archive.stat().st_size != metadata["archive_size"] or sha256_file(archive) != metadata["archive_sha256"]:
            raise SystemExit("Transferred Docker archive failed integrity check")
        command = ["nice", "-n", "10", "singularity", "build", "--notest", str(image), "docker-archive:" + str(archive)]
        timeout = 600 if kind == "reference" else 300
    else:
        identity = json.loads(image.with_suffix(".json").read_text())
        if sha256_file(image) != identity["sif_sha256"]:
            raise SystemExit("SIF integrity check failed")
        provenance["sif"] = identity
        command = ["singularity", "exec", "--cleanenv", "--containall", "--no-home",
                   "--no-mount", "hostfs,bind-paths,cwd", "--net", "--network", "none",
                   "--pwd", "/workspace", "--workdir", str(work),
                   "--bind", f"{ROOT / 'src'}:/workspace/src:ro", "--bind", f"{out}:/outputs:rw",
                   "--env", "OMP_NUM_THREADS=2,OPENBLAS_NUM_THREADS=2,MKL_NUM_THREADS=2,PYTHONDONTWRITEBYTECODE=1"]
        if args.stage == "cpu":
            private = out / "host-only-sentinel.txt"
            private.write_text("must not enter the container\n")
            os.environ["WMD_HOST_ONLY_SENTINEL"] = "must-not-enter"
            netns = os.readlink("/proc/self/ns/net")
            command += ["--bind", f"{ROOT / 'tests'}:/workspace/tests:ro",
                        "--bind", f"{ROOT / 'diagnostics/candidate_contract'}:/workspace/diagnostics/candidate_contract:ro"]
            # The output mount is intentionally visible; test host paths, not that mount's contents.
            payload = f'''import os,json,socket,subprocess,sys
from pathlib import Path
assert not Path('/home/nsassy/.ssh').exists(), 'Host SSH directory visible'
assert not Path({str(ROOT)!r}).exists(), 'Host project mounted implicitly'
assert os.environ.get('WMD_HOST_ONLY_SENTINEL') is None, 'Host environment leaked'
assert os.readlink('/proc/self/ns/net') != {netns!r}, 'Network namespace unchanged'
assert all(name == 'lo' for _,name in socket.if_nameindex()), 'External network interface visible'
assert not Path('/dev/nvidia0').exists(), 'GPU device exposed to CPU worker'
probe=Path('/workspace/src/.wmd-readonly-probe')
try:
 probe.write_text('unexpected write')
except OSError:
 pass
else:
 probe.unlink();raise AssertionError('Source mount is writable')
for command in [[sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],[sys.executable,'-B','-m','unittest','discover','-s','diagnostics/candidate_contract','-p','test_*.py','-v']]:
 subprocess.run(command,check=True)
result={{'passed':True,'scope':'30 CPU tests and launch-isolation checks','uid':os.getuid(),'host_home_hidden':True,'implicit_project_mount_absent':True,'source_read_only':True,'host_environment_hidden':True,'network_interfaces':socket.if_nameindex(),'network_namespace':os.readlink('/proc/self/ns/net'),'gpu_device_hidden':True}}
Path('/outputs/cpu-check.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result))
'''
            command += [str(image), "python", "-B", "-c", payload]
            timeout = 90
        elif args.stage == "imports":
            command += [str(image), "python", "-B", "-m", "wmd.cli", "sim-import-probe", "--output", "/outputs/sim-import.json"]
            timeout = 120
        else:
            # Recheck the selected GPU immediately before launching. No selection sweep.
            query = subprocess.check_output(["nvidia-smi", "-i", str(args.gpu),
                "--query-gpu=index,uuid,memory.used,utilization.gpu", "--format=csv,noheader,nounits"], text=True).strip()
            index, uuid, memory, util = [x.strip() for x in query.split(",")]
            apps = subprocess.check_output(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid", "--format=csv,noheader"], text=True)
            if int(util) != 0 or int(memory) > 512 or uuid in apps:
                raise SystemExit("Selected GPU is not idle; no workload launched")
            vendor = Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json')
            if not vendor.is_file():
                raise SystemExit("NVIDIA EGL vendor manifest missing")
            provenance["gpu_before"] = query
            provenance["egl_vendor_manifest_sha256"] = sha256_file(vendor)
            # Driver 580 EGL depends on gpucomp, absent from Singularity 3.11's
            # installed nvliblist. Bind the host's actual dependency explicitly.
            cache = subprocess.check_output(["/sbin/ldconfig", "-p"], text=True)
            extra = {Path(line.split("=>", 1)[1].strip()).resolve()
                     for line in cache.splitlines()
                     if "libnvidia-gpucomp.so" in line and "=>" in line}
            if len(extra) != 1:
                raise SystemExit("Expected one unambiguous NVIDIA gpucomp library")
            extra = extra.pop()
            provenance["nvidia_extra_library"] = {"path": str(extra), "sha256": sha256_file(extra)}
            command += ["--nv", "--bind", f"{vendor}:{vendor}:ro",
                        "--bind", f"{extra}:/opt/wmd-nvidia/{extra.name}:ro",
                        "--env", "LD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs",
                        "--env", f"CUDA_VISIBLE_DEVICES={args.gpu},MUJOCO_EGL_DEVICE_ID={args.gpu},MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl,__EGL_VENDOR_LIBRARY_FILENAMES={vendor}",
                        str(image), "python", "-B", "-m", "wmd.cli", "render-probe", "--output", "/outputs/render.json"]
            timeout = 60
    write_once(out / "provenance.json", provenance)
    _, result = launch(ROOT / "outputs/jobs", args.run_id, command, timeout, ROOT,
                       ROOT / "scripts/run_job.py")
    if result["state"] == "succeeded" and args.stage.startswith("build-"):
        write_once(image.with_suffix(".json"), {"sif_sha256": sha256_file(image),
                   "sif_bytes": image.stat().st_size, "docker_archive_sha256": metadata["archive_sha256"],
                   "docker_image_id": metadata["image_id"], "build_job": args.run_id})
    print(json.dumps({"stage": args.stage, "run_id": args.run_id, "result": result}))
    raise SystemExit(0 if result["state"] == "succeeded" else 1)


if __name__ == "__main__":
    main()
