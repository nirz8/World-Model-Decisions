"""Private paired analysis; this development diagnostic never grants readiness."""
import json
import html
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.gemma_judge import FACTS,parse_answer

base=ROOT/'outputs/gemma_presentation_2026-11-10'
cfg=json.loads((ROOT/'configs/gemma-presentation-2026-11-10.json').read_text())
freeze=json.loads((base/'freeze03.json').read_text());keys=json.loads((base/'private-key.json').read_text())
keys=[k for k in keys if k['condition']!='video280'];assert len(keys)==10
assert sha256_file(base/'private-key.json')==freeze['private_key_sha256']
assert sha256_file(base/'baseline.json')==freeze['baseline_sha256']
audit=json.loads((base/'audit02/input-audit.json').read_text());expected={c['id']:c for c in audit['cases']}
assert audit['pack_sha256']==freeze['pack_sha256']
baseline={c['source']:c for c in json.loads((base/'baseline.json').read_text())['cases']}
records=[];invalid=[];rows=[]
for key in keys:
    r=json.loads((base/'infer-stills'/(key['id']+'.json')).read_text())
    assert r['input_tensor_sha256']==expected[key['id']]['input_tensor_sha256']
    assert r['prefill_finite'] and r['scores_valid']
    try:answer=parse_answer(r['clean'])
    except (ValueError,TypeError):answer=None;invalid.append(key['id'])
    records.append(dict(key,**r))
    rows.append({'source':key['source'],'origin':key['origin'],'condition':key['condition'],
                 'reference':key['reference'],'answer':answer,'id':key['id']})
for name in cfg['sources']:
    old=baseline[name]
    rows.append({'source':name,'origin':old['origin'],'condition':'video70','reference':old['reference'],
                 'answer':parse_answer(old['clean']),'id':old['id']})
conditions=['video70','stills70','stills280'];metrics={}
for condition in conditions:
    selected=[r for r in rows if r['condition']==condition];assert len(selected)==5
    correct=sum(r['answer'] is not None and r['answer'][f]==r['reference'][f] for r in selected for f in FACTS)
    coverage=sum(r['answer'] is not None and r['answer'][f] in ('yes','no') for r in selected for f in FACTS)/15
    per={}
    for fact in FACTS:
        recalls={label:sum(r['answer'] is not None and r['answer'][fact]==label for r in selected if r['reference'][fact]==label)
                       /sum(r['reference'][fact]==label for r in selected) for label in ('yes','no')}
        per[fact]={'recall':recalls,'balanced_accuracy':sum(recalls.values())/2}
    metrics[condition]={'correct':correct,'known':15,'agreement':correct/15,'coverage':coverage,
                        'per_fact':per,'macro_balanced_accuracy':sum(x['balanced_accuracy'] for x in per.values())/3,
                        'false_released':[r['source'] for r in selected if r['reference']['released']=='no' and r['answer'] and r['answer']['released']=='yes']}
paired=[];lookup={(r['source'],r['condition']):r for r in rows}
for first,second in [('stills70','stills280'),('video70','stills70'),('video70','stills280')]:
    changes=[]
    for name in cfg['sources']:
        a,b=lookup[name,first],lookup[name,second]
        for fact in FACTS:
            aa=a['answer'][fact] if a['answer'] else 'invalid';bb=b['answer'][fact] if b['answer'] else 'invalid'
            if aa!=bb:changes.append({'source':name,'fact':fact,'reference':a['reference'][fact],first:aa,second:bb})
    paired.append({'first':first,'second':second,'correct_delta':metrics[second]['correct']-metrics[first]['correct'],'changes':changes})
report={'schema':'wmd.gemma-presentation-result.v1','freeze03_sha256':sha256_file(base/'freeze03.json'),
        'new_valid_model_requests':len(records),'total_new_case_attempts':11,'failed_video_prefill_attempts':1,
        'reused_baseline_requests':5,'clear_facts_per_condition':15,
        'development_only':True,'independent_origins':len({r['origin'] for r in rows}),
        'metrics':metrics,'paired_comparisons':paired,'rows':rows,'invalid_outputs':invalid,
        'guard_controls':audit['guards'],'wrapper_guards_passed':all(g['blocked'] and not g['model_invoked'] for g in audit['guards']),
        'all_completed_input_hashes_match_cpu':True,'all_completed_numerics_finite':True,
        'unmeasured_conditions':{'video280':'First prefill ran out of memory before an answer; other four cases unrun. No video-detail or factorial-interaction estimate.'},
        'ready_for_visible_facts':False,'ready_for_generated_futures':False,'ready_for_plan_ranking':False}
for filename,data in [('analysis.json',report),('answers.json',{'cases':records})]:
    with (base/filename).open('x') as f:json.dump(data,f,indent=2);f.write('\n')
pack=json.loads((base/'input/pack.json').read_text());public={c['id']:c for c in pack['cases']}
cards=[]
for name in cfg['sources']:
    key=next(k for k in keys if k['source']==name);case=public[key['id']]
    pictures=''.join('<figure><figcaption>'+moment+' '+camera+'</figcaption><img src="input/images/'+case['views'][v][t]['file']+'"></figure>'
        for moment,t in [('INITIAL',0),('FINAL',7)] for v,camera in enumerate(('LEFT','RIGHT','WRIST')))
    table='<tr><th>Condition</th><th>Moved / Under dispenser / Placed + hand withdrawn</th><th>Explanation</th></tr>'
    for condition in conditions:
        row=lookup[name,condition];answer=row['answer']
        table+='<tr><td>'+condition+'</td><td>'+(' / '.join(answer[f] for f in FACTS) if answer else 'invalid')+'</td><td>'+html.escape(answer['evidence'] if answer else '')+'</td></tr>'
    reference=' / '.join(key['reference'][f] for f in FACTS)
    cards.append('<article><h2>'+name+'</h2><p>Private factual reference (moved / under dispenser / placed + hand withdrawn): '+reference+'</p><div class="pictures">'+pictures+'</div><table>'+table+'</table></article>')
page='''<!doctype html><meta charset="utf-8"><title>Gemma presentation comparison</title>
<style>body{font:16px system-ui;max-width:1160px;margin:32px auto;padding:0 20px;background:#f5f6f8;color:#17212b}article{background:white;padding:20px;margin:24px 0;border-radius:10px}.pictures{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}figure{margin:0}img{width:100%;max-width:330px}figcaption{font-size:14px;font-weight:bold}table{border-collapse:collapse;width:100%;margin-top:16px}th,td{text-align:left;vertical-align:top;padding:10px;border-bottom:1px solid #ddd}th{background:#eef1f5}</style>
<h1>Same model, different picture presentation</h1><p>The frozen JSON field released means mug under dispenser AND hand withdrawn. It does not mean merely that the hand is empty. Saved development cases; no new human review task. Private evaluation references are shown here, but were excluded from inference. Video280 ran out of memory and is unmeasured. Missing-image guards ran on CPU without model calls. Readiness remains false.</p>'''+''.join(cards)
with (base/'comparison.html').open('x') as f:f.write(page)
print(json.dumps({'metrics':metrics,'wrapper_guards_passed':report['wrapper_guards_passed'],'readiness':False},indent=2))
