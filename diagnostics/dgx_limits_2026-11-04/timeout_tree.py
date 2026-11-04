"""Bounded cleanup fixture: owned child ignores SIGTERM but self-expires at 30s."""
import os,signal,subprocess,sys,time
from pathlib import Path
if '--child' in sys.argv:
 signal.signal(signal.SIGTERM,signal.SIG_IGN)
 end=time.monotonic()+30
 while time.monotonic()<end:
  with Path('/outputs/heartbeat.txt').open('a') as f:f.write(str(time.time_ns())+'\n')
  time.sleep(.2)
else:
 subprocess.Popen([sys.executable,__file__,'--child','wmd-timeout-tree-fixture-20261104'])
 time.sleep(40)
