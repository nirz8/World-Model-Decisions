"""Finish the running DGX replication across connection interruptions or a paused chat."""
import subprocess
import sys
import time

from package_run import HERE, OUT, digest

SSH = ["ssh","-o","BatchMode=yes","-o","ConnectTimeout=8","lab-dgx"]
REMOTE = "/raid/users_data/nsassy/World-Model-Decisions/outputs/"+HERE.name


def remote(command):
    while True:
        r = subprocess.run([*SSH,"cd "+REMOTE+" && "+command],text=True,capture_output=True)
        if r.returncode != 255:
            if r.returncode:
                raise RuntimeError((r.returncode,r.stderr,r.stdout))
            return r.stdout.strip()
        print("Waiting for DGX connection:",r.stderr.strip(),flush=True)
        time.sleep(20)


def wait_for(file, session):
    while True:
        status = remote(f"if test -s {file}; then cat {file}; elif tmux -L wmd has-session -t {session} 2>/dev/null; then echo running; else echo stopped; fi")
        if status == "[0, 0]":
            return
        if status != "running":
            raise RuntimeError(f"{session}: {status}")
        time.sleep(15)


def sync(arguments, names=None):
    for attempt in range(6):
        r = subprocess.run(["rsync","-ar","-e","ssh -o BatchMode=yes -o ConnectTimeout=8",*arguments],
                           input=names,text=True)
        if r.returncode==0:
            return
        if r.returncode not in (10,12,30,35,255) or attempt==5:
            raise RuntimeError(f"rsync exited {r.returncode}")
        time.sleep(10)


def fetch(names):
    sync(["--files-from=-","lab-dgx:"+REMOTE+"/",str(OUT)+"/"],"\n".join(names)+"\n")


def main():
    wait_for("forecast-status.json","wmd-horizon-forecast")
    fetch(["forecast-status.json","stage/results/","predict2/","predict3/"])
    subprocess.run([sys.executable,str(HERE/"replicate.py"),"seal"],check=True)
    seal = OUT/"sealed-choices.json"
    sha = digest(seal)
    status = remote("if test -s sealed-choices.json; then sha256sum sealed-choices.json; else echo missing; fi")
    if status == "missing":
        sync([str(seal),"lab-dgx:"+REMOTE+"/sealed-choices.json"])
    else:
        assert status.split()[0]==sha
    # Payload and receipt are immutable. A resumed coordinator may attach to the
    # same session but cannot silently relaunch an already-started physics trial.
    print(remote("if test -f rollout-receipt.json || tmux -L wmd has-session -t wmd-horizon-trials 2>/dev/null; "
                 "then echo 'Following the existing physical batch'; "
                 "else test ! -f trials.log && tmux -L wmd new-session -d -s wmd-horizon-trials "
                 f"\"python3 -u code/run_outcomes.py {sha} > trials.log 2>&1\" && echo 'Launched sealed physical batch'; fi"),
          flush=True)
    wait_for("rollout-status.json","wmd-horizon-trials")
    fetch(["rollout-status.json","rollout-receipt.json","batch1/results/","batch2/results/"])
    subprocess.run([sys.executable,str(HERE/"replicate.py"),"grade"],check=True)


if __name__=="__main__":
    main()
