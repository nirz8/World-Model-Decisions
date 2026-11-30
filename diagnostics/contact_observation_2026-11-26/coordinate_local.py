"""Coordinate the choice seal locally and the continuation trials in DGX tmux."""
import subprocess
import sys
import time

from package_run import HERE,OUT,sha

REMOTE="/raid/users_data/nsassy/World-Model-Decisions/outputs/"+HERE.name
SSH=["ssh","-o","BatchMode=yes","-o","ConnectTimeout=8","lab-dgx"]


def remote(command):
    while True:
        r=subprocess.run([*SSH,"cd "+REMOTE+" && "+command],text=True,capture_output=True)
        if r.returncode==0:
            return r.stdout.strip()
        if r.returncode!=255:
            raise RuntimeError((r.returncode,r.stdout,r.stderr))
        time.sleep(20)


def wait(file,session):
    while True:
        msg=remote(f"if test -s {file}; then cat {file}; elif tmux -L wmd has-session -t {session} 2>/dev/null; then echo running; else echo stopped; fi")
        if msg=="[0, 0]":
            return
        if msg!="running":
            raise RuntimeError((session,msg))
        time.sleep(15)


def sync(args,names=None):
    for attempt in range(6):
        r=subprocess.run(["rsync","-ar","-e","ssh -o BatchMode=yes -o ConnectTimeout=8",*args],input=names,text=True)
        if r.returncode==0:
            return
        if r.returncode not in (10,12,30,35,255) or attempt==5:
            raise RuntimeError(r.returncode)
        time.sleep(10)


def fetch(names):
    sync(["--files-from=-","lab-dgx:"+REMOTE+"/",str(OUT)+"/"],"\n".join(names)+"\n")


def main():
    wait("forecast-status.json","wmd-contact-prepare")
    fetch(["prepare-status.json","forecast-status.json","prepare1/results/","prepare4/results/","predict2/","predict3/"])
    subprocess.run([sys.executable,str(HERE/"experiment.py"),"seal"],check=True)
    seal=OUT/"sealed.json"
    h=sha(seal)
    current=remote("if test -s sealed.json; then sha256sum sealed.json; else echo missing; fi")
    if current=="missing":
        sync([str(seal),"lab-dgx:"+REMOTE+"/sealed.json"])
    else:
        assert current.split()[0]==h
    print(remote("if test -e receipt.json || tmux -L wmd has-session -t wmd-contact-trial 2>/dev/null; then echo 'Following the sealed branches'; "
                 "else test ! -e trials.log && tmux -L wmd new-session -d -s wmd-contact-trial "
                 f"\"python3 -u code/coordinate_dgx.py trials {h} > trials.log 2>&1\" && echo 'Started sealed branches'; fi"),flush=True)
    wait("trial-status.json","wmd-contact-trial")
    fetch(["trial-status.json","receipt.json","trial1/results/","trial4/results/"])
    subprocess.run([sys.executable,str(HERE/"experiment.py"),"grade"],check=True)


if __name__=="__main__":
    main()
