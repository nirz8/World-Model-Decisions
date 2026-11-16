"""Actual measured contact trajectories; no generated future images or learned claims."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'outputs/mug_release_native_reach_2026-11-16/mirror/artifacts'
fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=True)
colors={'here':'#5572a5','lower15':'#2d8a5a','inward30':'#c76831'}
for row,origin in enumerate((226,228)):
 for plan,c in colors.items():
  t=[json.loads(s) for s in (B/f'mr04-e{origin}-{plan}-r0/task-trace.jsonl').read_text().splitlines()];t=t[384:485];x=[r['episode_action_index']-384 for r in t]
  axes[row,0].plot(x,[1000*r['target_xy_distance'] for r in t],color=c,label=plan)
  import math
  axes[row,1].plot(x,[math.degrees(math.acos(max(-1.,min(1.,1-2*(r['object_quaternion_wxyz'][1]**2+r['object_quaternion_wxyz'][2]**2))))) for r in t],color=c)
 axes[row,0].axhline(40,ls='--',color='#777777',lw=1);axes[row,0].set_ylabel(f'Origin {origin}\nMug target distance (mm)');axes[row,1].set_ylabel('Mug tilt (degrees)')
 for ax in axes[row,:]:
  ax.axvline(16,ls=':',color='#999999',lw=1);ax.axvline(32,ls=':',color='#999999',lw=1);ax.grid(alpha=.15);ax.set_xlim(0,100)
axes[0,0].set_title('Actual mug motion after the release decision');axes[0,1].set_title('Actual tilt after opening')
axes[1,0].set_xlabel('Commands after384 (opening starts at16)');axes[1,1].set_xlabel('Commands after384')
axes[0,0].legend(loc='upper left',fontsize=8);fig.suptitle('Opposite useful release motions; development cases, not held-out evidence',fontsize=11);fig.tight_layout()
p=ROOT/'diagnostics/mug_release_native_reach_2026-11-16/evidence/contact-case-timeline.png';fig.savefig(p,dpi=150);print(p)
