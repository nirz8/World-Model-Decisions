"""Stage initial views and export commands without advancing any test plan."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,time
base=Path(__file__).resolve().parents[1]
def start(script,args,log):
    with log.open('x') as stream:
        return subprocess.Popen([sys.executable,'-u',str(script),*args],stdout=stream,stderr=subprocess.STDOUT)
def main():
    inp=base/'predict-input';inp.mkdir(exist_ok=True)
    (inp/'instruction.txt').write_text('Push the block past the post and over the finish line.')
    stage=base/'stage';sim=start(stage/'launch.py',[],base/'stage.log')
    model=[]
    for i in range(4600,4616):
        d=stage/'results'/f'{i}-start-0'
        while not (d/'wide.npy').exists() or (d/'wide.npy').stat().st_size<1920:
            if sim.poll() is not None:raise RuntimeError(f'Staging stopped at {i}: {sim.returncode}')
            time.sleep(1)
        for name,dest in [('legal.npz',f'{i}.npz'),('tight.npy',f'{i}-tight.npy'),('wide.npy',f'{i}-wide.npy')]:
            shutil.copyfile(d/name,inp/dest)
        (inp/f'{i}.ready').write_text('ready\n')
        if i in (4600,4601):
            gpu=2+i-4600
            model.append(start(base/'code/launch.py',['predict',str(gpu)],base/f'predict{gpu}.log'))
    assert sim.wait()==0
    status=[p.wait() for p in model]
    (base/'forecast-status.json').write_text(json.dumps(status))
    assert status==[0,0],status
if __name__=='__main__':main()
