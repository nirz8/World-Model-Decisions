"""Bounded read-only follow/export and independent local array audit."""
import json
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_sampling_evidence import verify
from wmd.pilot_exchange import publish
from watch_comparison_outputs import extract
REMOTE='/raid/users_data/nsassy/World-Model-Decisions'
JOB='coffee-sampling-20261111-01'
EXPORT='coffee-sampling-export-20261111-01'

def ssh(code):
    return subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx',
        shlex.join(['python3','-B','-c',code])],capture_output=True,text=True,check=True,timeout=50)

def status(job):
    code="import json;from pathlib import Path;p=Path("+repr(REMOTE)+")/'outputs/jobs'/"+repr(job)+"/'result.json';print(p.read_text() if p.exists() else json.dumps({'state':'running'}))"
    return json.loads(ssh(code).stdout)

def main():
    def interrupted(signum,_):raise KeyboardInterrupt(f'Follower interrupted by{signum}')
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
    out=ROOT/'outputs/coffee_sampling_followup_2026-11-11/sampling-01';out.mkdir(parents=True)
    mirror=out/'mirror';mirror.mkdir();start=time.monotonic();report={'status':'waiting'}
    try:
        while time.monotonic()-start<10200:
            try:terminal=status(JOB)
            except (OSError,subprocess.TimeoutExpired,subprocess.CalledProcessError) as exc:
                if isinstance(exc,subprocess.CalledProcessError) and exc.returncode!=255:raise
                with (out/'connection-errors.jsonl').open('a') as f:f.write(json.dumps({'error':str(exc)})+'\n')
                time.sleep(20);continue
            if terminal['state']=='running':time.sleep(20);continue
            publish(out/'coordinator-terminal.json',terminal)
            if terminal['state']!='succeeded':raise RuntimeError('Coordinator stopped; no automatic retry or replacement')
            break
        else:raise TimeoutError('Finite follow deadline')
        launch=("import subprocess;from pathlib import Path;r=Path("+repr(REMOTE)+");j=r/'outputs/jobs'/"+repr(EXPORT)+";"
                "print('existing') if j.exists() else subprocess.run(['python3','-B','scripts/run_job.py','--job-id',"+repr(EXPORT)+
                ",'--timeout-seconds','1200','--detach','--','python3','-B','scripts/export_coffee_sampling.py'],cwd=r,check=True)")
        ssh(launch);t=time.monotonic()
        while time.monotonic()-t<1260:
            export=status(EXPORT)
            if export['state']!='running':
                publish(out/'export-terminal.json',export)
                if export['state']!='succeeded':raise RuntimeError('Independent remote audit/export failed')
                break
            time.sleep(20)
        else:raise TimeoutError('Export deadline')
        meta=json.loads(ssh("from pathlib import Path;print((Path("+repr(REMOTE)+")/'outputs/coffee_sampling_2026-11-11/sampling-01/exports/manifest.json').read_text())").stdout)
        assert meta['audited'] and 0<meta['bytes']<1073741824 and meta['run_id']=='sampling-01'
        assert meta['protocol_sha256']==sha256_file(ROOT/'configs/coffee-sampling-2026-11-11.json')
        archive=out/'evidence.tar.gz'
        subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx:'+meta['archive'],str(archive)],check=True,timeout=180)
        assert archive.stat().st_size==meta['bytes'] and sha256_file(archive)==meta['sha256']
        publish(out/'export-manifest.json',meta);extract(archive,mirror,'sampling-01')
        local=verify(mirror/'sampling-01',mirror/'artifacts',arrays=True)
        remote=json.loads((mirror/'audits/coffee-sampling.json').read_text())
        assert local['summary']==remote['summary'] and local['model_calls']==remote['model_calls']
        publish(out/'independent-array-audit.json',local)
        report.update(status='completed',summary=local['summary'],model_calls=local['model_calls'],
                      postdecision_commands_checked=local['postdecision_source_commands_checked'])
    except (Exception,KeyboardInterrupt) as exc:
        report.update(status='incomplete',error=repr(exc));raise
    finally:
        report['seconds']=time.monotonic()-start;publish(out/'result.json',report)
    print(json.dumps({'status':report['status'],'summary':report['summary']}))

if __name__=='__main__':main()
