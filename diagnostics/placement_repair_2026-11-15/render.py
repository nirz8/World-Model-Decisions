"""Render already audited placement results without rerunning experiment audits."""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]
def read(p):return json.loads(Path(p).read_text())
def run():
    out=ROOT/'outputs/placement_repair_2026-11-15';review=out/'review';review.mkdir(exist_ok=True)
    report=read(out/'analysis.json');panel=report['panel'];summary=report['summary']
    mirrors={stage:ROOT/f'outputs/placement_{stage}_2026-11-15/mirror' for stage in ('repair','release')}
    labels=[str(p['origin'])+' '+('rim' if p['grasp']=='body_target' else 'handle') for p in panel];x=np.arange(8)
    fig,ax=plt.subplots(figsize=(12,3.8));ax.bar(x-.18,[p['precise_gate']['success'] for p in panel],.36,label='Precise release gate');ax.bar(x+.18,[p['hover_gate']['success'] for p in panel],.36,label='Hover release gate');ax.set_xticks(x,labels,rotation=25,ha='right');ax.set_yticks([0,1],['Native failure','Native success']);ax.set_title('Same first 384 commands; one changed release condition');ax.legend(loc='upper left',bbox_to_anchor=(1,1));fig.tight_layout();fig.savefig(review/'outcomes.png',dpi=150);plt.close(fig)
    keys=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
    def picture(folder,count,title):
        ep=read(folder/'episode.json');bundle=folder/ep['observations'][str(count)]['folder']/'observation.npz'
        canvas=Image.new('RGB',(1008,366),'white');draw=ImageDraw.Draw(canvas);draw.text((8,3),title,fill='black')
        with np.load(bundle,allow_pickle=False) as z:
            for j,k in enumerate(keys):canvas.paste(Image.fromarray(z[k]).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((336,336)),(j*336,30))
        return canvas
    for p in panel:
        r=p['hover_gate'];folder=mirrors['release']/'artifacts'/r['job'];text=f"{p['origin']} {'rim' if p['grasp']=='body_target' else 'handle'} | native {'success' if r['success'] else 'failure'} | tilt {r['final_tilt_degrees']:.2f} deg | command {r['commands_checked']}"
        picture(folder,r['commands_checked'],text).save(review/f"{p['origin']}-{'rim' if p['grasp']=='body_target' else 'handle'}-final.png")
    eligible=[p['hover_gate'] for p in panel if p['hover_gate']['secondary_usable_reference']];best=eligible[0] if eligible else None
    if best:
        folder=mirrors['release']/'artifacts'/best['job'];ep=read(folder/'episode.json');counts=sorted(map(int,ep['observations']))
        ims=[picture(folder,n,f"Start {best['origin']}, {'rim grasp' if best['plan']=='body_target' else 'handle grasp'} | command {n} | saved snapshots, not continuous video") for n in counts]
        ims[0].save(review/'working-plan.gif',save_all=True,append_images=ims[1:],duration=[700]*len(ims),loop=0)
        picture(folder,best['commands_checked'],f"Completed: start {best['origin']} {'rim grasp' if best['plan']=='body_target' else 'handle grasp'} | {best['commands_checked']} commands | tilt {best['final_tilt_degrees']:.2f} deg").save(review/'working-plan-final.png')
    html=['<!doctype html><meta charset="utf-8"><title>Post-pickup placement comparison</title><style>body{font:17px system-ui;max-width:1120px;margin:32px auto;padding:12px;background:#f7f7f5;color:#18202a}img{max-width:100%}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;padding:9px;text-align:left}details{background:white;padding:14px;margin:14px 0}.yes{color:#056c49}.no{color:#9b3232}</style><h1>Post-pickup placement comparison</h1>',f"<p>Same first 384 commands and physical task path in all eight comparisons. Native success: precise gate {summary['stage1_unique_successes']}/8; hover gate {summary['stage2_unique_successes']}/8. Upright/stable secondary screen: {summary['stage2_usable_references']}/8. These are four development origins, with two grasps each.</p>",'<p>The proposer uses simulator geometry. No new Cosmos predictions or judge calls were made. This establishes working action alternatives; prediction-quality or plan-selection gains remain untested. Native success and the separate quality screen are retained independently.</p>']
    if best:html+=['<h2>One complete reference sequence</h2><p>Saved snapshots at32-command intervals, including pickup, carrying, release and hand withdrawal.</p><img src="working-plan.gif">']
    html+=['<img src="outcomes.png"><table><tr><th>Origin / grasp</th><th>Precise gate</th><th>Hover gate</th><th>Final tilt</th><th>Secondary screen</th></tr>']
    for p in panel:
        a,b=p['precise_gate'],p['hover_gate'];html.append(f"<tr><td>{p['origin']} / {'rim' if p['grasp']=='body_target' else 'handle'}</td><td>{a['success']}</td><td>{b['success']}</td><td>{b['final_tilt_degrees']:.2f}°</td><td>{b['secondary_usable_reference']}</td></tr>")
    html+=['</table>']
    for p in panel:
        b=p['hover_gate'];html.append(f"<details><summary>{p['origin']} / {'rim' if p['grasp']=='body_target' else 'handle'}: native {b['success']}; usable reference {b['secondary_usable_reference']}</summary><p>Release at {b['release_index']}; final XY {b['final_xy_mm']:.2f}mm; hand distance {b['final_hand_distance_mm']:.1f}mm; last8 mug-position span {b['last8_position_span_mm']:.3f}mm.</p><img src='{p['origin']}-{'rim' if p['grasp']=='body_target' else 'handle'}-final.png'></details>")
    (review/'comparison.html').write_text('\n'.join(html));print(json.dumps({'summary':summary,'local_independent_audit':report['local_independent_audit'],'review':str(review/'comparison.html')}))
if __name__=='__main__':run()
