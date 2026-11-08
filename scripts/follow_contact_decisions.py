"""Bounded read-only collection follower; audit, mirror and analyze four origins."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import label,publish
from analyze_contact_decisions import analyze,gallery
from watch_comparison_outputs import extract

REMOTE='/raid/users_data/nsassy/World-Model-Decisions'


def ssh(code,**kwargs):
    return subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx',
                           shlex.join(['python3','-B','-c',code])],timeout=60,check=True,**kwargs)


def index(output,origins):
    links=''.join(f'<li>Origin {s}: <a href="gallery{ s }/comparison.png">matched pictures</a> '
                  '(analyst inspection; no ratings requested)</li>' for s in origins
                  if (output/f'gallery{s}/comparison.png').is_file())
    reference=('<figure><img src="task-reference.png" style="width:100%" alt="Existing development view showing STOP/CANCEL">'
               '<figcaption>Existing development recording: control orientation, not a new prediction or scoring input.</figcaption></figure>'
               if (output/'task-reference.png').is_file() else '')
    page=('<!doctype html><html lang="en"><meta charset="utf-8"><title>Later-decision pilot</title>'
          '<style>body{font:18px system-ui;max-width:900px;margin:50px auto;padding:20px;line-height:1.7}</style>'
          '<h1>Later-decision pilot</h1><p>This page contains diagnostic evidence. '
          'No numerical ratings are requested. Candidate identities and evidence sources are visible here.</p>'
          '<p>Task: press the microwave STOP/CANCEL button, then move the gripper away. '
          'The new decision is at action240 (12 simulated seconds), with a nominal32-action (1.6-second) forecast. '
          'The full episode retains its original500-action limit.</p>'
          +reference+'<ul>'+links+'</ul><p>Recorded outcomes and coverage are in the separate analysis JSON files. '
          'These pictures alone do not establish hidden contact state or eventual success.</p></html>')
    pending=output/'index.html.pending'
    pending.write_text(page)
    pending.replace(output/'index.html')


def main():
    def interrupted(signum,_frame):raise KeyboardInterrupt(f'Follower interrupted by signal{signum}')
    signal.signal(signal.SIGTERM,interrupted)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id',default='contact-02')
    p.add_argument('--local-id',default='contact-02')
    a=p.parse_args()
    run_id,local_id=label(a.run_id),label(a.local_id)
    output=ROOT/'outputs/contact_followup_2026-11-08'/local_id
    output.mkdir(parents=True,exist_ok=False)
    mirror=output/'mirror'
    mirror.mkdir()
    reference=ROOT/'outputs/review_suitability_2026-11-08/task-sequence/stop-button-reference.png'
    if reference.is_file():
        shutil.copyfile(reference,output/'task-reference.png')
        publish(output/'task-reference-provenance.json',{'source':str(reference),'sha256':sha256_file(reference),
                 'scope':'previous development task orientation; not a new future prediction'})
    index(output,[])
    report={'status':'waiting_for_completed_origins','origins_imported':[],
            'human_or_automated_scores_produced':False,'remote_run':run_id}
    start=time.monotonic()
    received=[]
    events=(output/'events.jsonl').open('x')
    cpus=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,cpus[:2])
    code=("import json,os,sys;from pathlib import Path;root=Path("+repr(REMOTE)+");"
          "sys.path.insert(0,str(root/'src'));from wmd.contact_evidence import export_origin;"
          "cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,cpus[-1:]);"
          "run=root/'outputs/contact_decisions_2026-11-08'/"+repr(run_id)+";"
          "exports=[export_origin(root,"+repr(run_id)+",s) for s in [206,207,208,209] "
          "if (run/f'origin-{s}-completed.json').is_file()];"
          "job=root/'outputs/jobs/contact-pilot-20261108-02/result.json';"
          "result=json.loads((run/'result.json').read_text()) if (run/'result.json').is_file() else None;"
          "print(json.dumps({'exports':exports,'result':result,'coordinator_result':json.loads(job.read_text()) if job.is_file() else None}))")
    try:
        while time.monotonic()-start<16200:
            try:
                state=json.loads(ssh(code,capture_output=True,text=True).stdout)
            except (OSError,subprocess.TimeoutExpired) as exc:
                events.write(json.dumps({'network_or_read_timeout':str(exc)})+'\n');events.flush()
                time.sleep(20)
                continue
            except subprocess.CalledProcessError as exc:
                if exc.returncode==255:
                    events.write(json.dumps({'connection_error':str(exc)})+'\n');events.flush()
                    time.sleep(20)
                    continue
                raise RuntimeError('Read-only remote export audit failed: '+exc.stderr[-2000:]) from exc
            for meta in state['exports']:
                origin=meta['origin']
                if origin in received:continue
                if (origin not in [206,207,208,209] or not meta['audited'] or
                        meta['archive']!=f'{REMOTE}/outputs/contact_decisions_2026-11-08/{run_id}/exports/origin{origin}.tar.gz' or
                        meta['protocol_sha256']!=sha256_file(ROOT/'configs/contact-decisions-2026-11-08.json') or
                        not 0<meta['bytes']<150000000):
                    raise ValueError('Export identity, size or protocol mismatch')
                archive=output/f'origin{origin}.tar.gz'
                command=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx',shlex.join(['cat',meta['archive']])]
                with archive.open('xb') as stream:
                    subprocess.run(command,stdout=stream,stderr=subprocess.PIPE,check=True,timeout=60)
                if archive.stat().st_size!=meta['bytes'] or sha256_file(archive)!=meta['sha256']:
                    raise ValueError('Transfer integrity mismatch')
                extract(archive,mirror,f'origin{origin}')
                received.append(origin)
                runs=[mirror/f'origin{s}' for s in received]
                analysis=analyze(runs)
                publish(output/f'analysis-after-origin{origin}.json',analysis)
                image=gallery(mirror/f'origin{origin}',output/f'gallery{origin}')
                publish(output/f'imported-origin{origin}.json',{'export':meta,'gallery':image,
                         'source_audit_verified_locally':True,'actual_commands_checked':analysis['origins'][f'origin{origin}']['actual_candidate_commands_checked']})
                index(output,received)
                report['origins_imported']=received[:]
                report['status']='partial_collection_analyzed'
                events.write(json.dumps({'origin_imported':origin,'gallery':image})+'\n');events.flush()
                print(json.dumps({'origin_imported':origin,'index':str(output/'index.html')}),flush=True)
            if state['coordinator_result'] is not None:
                publish(output/'remote-terminal.json',{'coordinator':state['coordinator_result'],'run':state['result']})
                if state['coordinator_result']['state']!='succeeded' or not state['result'] or state['result']['status']!='completed':
                    raise RuntimeError('Pilot stopped; partial valid exports are preserved, no new GPU run allocated')
                if set(received)=={206,207,208,209}:
                    final=analyze([mirror/f'origin{s}' for s in received])
                    publish(output/'analysis.json',final)
                    report['status']='completed_collection_and_analysis'
                    return
            time.sleep(20)
        raise TimeoutError('Finite local follow-up budget reached')
    except (Exception,KeyboardInterrupt) as exc:
        report.update(status='stopped',error=repr(exc))
        raise
    finally:
        report['seconds']=time.monotonic()-start
        publish(output/'result.json',report)
        events.close()


if __name__=='__main__':main()
