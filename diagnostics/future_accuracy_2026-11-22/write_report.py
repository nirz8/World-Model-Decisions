"""Write the conclusion from the audited fixed comparison, not partial scores."""
from pathlib import Path
import json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;E=D/'evidence';B=R/'outputs/future_accuracy_2026-11-22'
r=json.loads((E/'final-report.json').read_text());d=r['decision'];c=d['conditions']
labels={'native':'Saved prediction','bridge':'Same prediction, reencoded','actual':'Saved real future, reencoded'}
letter={5:'A',20:'B'}
head='''# More accurate saved futures: score direction and plan choice

**In the one saved situation with different plan success rates, more accurate future evidence strengthens the preference for the better plan. It does not improve completion, because the scorer already selected that plan.**

All74 value-only calls completed on saved origins210–213. No new task trials, action proposals, future generations, judges, weights or training. New collection and the old release comparison remain paused. This allocation is closed.

[Pre-run protocol](../../docs/FUTURE_ACCURACY_2026-11-22.md) · [full scores, metrics and independent audit](evidence/final-report.json) · [job closure](evidence/closing.json).

## The controlled comparison

A/B are archived plans5/20. Keep the current situation, instruction, candidate commands, scoring model, V20 computation and matched scoring seeds fixed. Compare the saved F20 prediction, that same prediction decoded/reencoded, and the real saved future after the candidate's32 commands. Both reencoded conditions use the same encoder and legal images/robot state. Only future input changes. The primary comparison is reencoded prediction versus reencoded reality; native versus reencoded prediction measures the encoding effect.

This is the older grasp-decision bank, with Cosmos's conditional learned value scorer. It is separate from the recent mug-release heuristic experiment. No full-policy action-generation mechanism is tested here.

## What happened in the informative case

At210, A completed1/3 archived continuations and B3/3. Both plans were evaluated with three paired scoring repeats. These repeats are not three independent situations.

| Evidence | Mean score A | Mean score B | Gap favoring B | Chosen |
| --- | ---: | ---: | ---: | --- |
'''
for condition in ['native','bridge','actual']:
 x=c[condition][0];assert x['origin']==210
 head+=f"|{labels[condition]}|{x['mean_scores']['5']:.7f}|{x['mean_scores']['20']:.7f}|{x['margin_20_minus_5']:.7f}|{letter[x['chosen']]}|\n"
a,b=c['bridge'][0],c['actual'][0];ratio=b['margin_20_minus_5']/a['margin_20_minus_5'];delta=b['margin_20_minus_5']-a['margin_20_minus_5']
head+=f'''
The correct mean gap grows **{ratio:.2f}×**, by{delta:.7f}. Each of the three paired repeats moves the gap in the correct direction. Both absolute scores decrease; A decreases more. Correct ranking concerns the difference between plans, not whether every score rises. Scores are uncalibrated discounted-return readouts, not success probabilities or confidence levels.

| Paired scoring seed | Reencoded-prediction gap | Real-future gap | Change |
| --- | ---: | ---: | ---: |
'''
for seed,x,y in zip([405,406,407],a['seed_margins'],b['seed_margins']):head+=f'|{seed}|{x:.7f}|{y:.7f}|{y-x:+.7f}|\n'
head+='\nThe predicted and real evidence differ visibly, particularly in the wrist view. These pictures show the short future at128, not the final task outcome.\n\n![Saved prediction and actual short future at210](evidence/case210-saved-evidence.png)\n'
head+='''
## Was the supplied future actually more accurate?

Measure the decoded evidence against the archived real endpoint, including the residual distortion from the encoder. The table summarizes all24 candidate/sample entries, and the counts below report how many improve. This is an accuracy measurement, not proof that the score used the task-relevant feature.

| Evidence | Mean image error (0–1) | Mean hand-position error |
| --- | ---: | ---: |
'''
for condition in ['native','bridge','actual']:
 x=r['fidelity_means'][condition];head+=f"|{labels[condition]}|{x['rgb_mae']:.5f}|{x['eef_position_error_mm']:.2f}mm|\n"
counts=r['actual_better_than_bridge_counts'];head+=f"\nActual improves over bridge in{counts['rgb_mae']}/24 image-error comparisons and{counts['eef_position_error_mm']}/24 hand-error comparisons.\n"
for condition in ['bridge','actual']:
 rows=[x for x in r['fidelity_rows'] if x['origin']==210 and x['condition']==condition]
 head+=f"At210, {labels[condition].lower()}: image MAE{sum(x['rgb_mae'] for x in rows)/6:.5f}, hand error{sum(x['eef_position_error_mm'] for x in rows)/6:.2f}mm. "
head+='\n\n![Accuracy and ranking](evidence/accuracy-and-ranking.png)\n'
head+='''
## Did it select better plans?

| Evidence |210|211|212|213| Cached successes |
| --- | --- | --- | --- | --- | ---: |
'''
for condition in ['native','bridge','actual']:
 head+='|'+labels[condition]+'|'+'|'.join(letter[x['chosen']] for x in c[condition])+f"|{d['cached_selected_successes_out_of_12'][condition]}/12|\n"
head+='''
Only210 distinguishes plan outcomes. At211/213 both plans failed all three saved continuations; at212 both succeeded all three. Changes there cannot improve this measured utility. Fixed B and the best available candidate per situation both attain6/12; fixed A4/12 and uniform random selection5/12 in expectation. All three mean-score selectors attain6/12. There is no remaining mean-choice headroom in this bank. Single-readout choices and all raw scores remain in the report, without treating readouts as independent cases.

## Conclusion and limits

The previous swap test established sensitivity. This check adds **directional evidence**: improving the supplied short future strengthens the correct preference in the only outcome-informative saved start, under the same action format and encoding. The small native→bridge change at210 cannot explain the much larger bridge→actual margin increase.

This does not show that a learned improved predictor yields more completed tasks. The replacement uses recorded reality in hindsight; there is one informative development start, only three continuation outcomes per plan, and no improvement in selected utility. Real short endpoints may not determine later completion under a feedback continuation. The value model's discounted-return target also differs from binary completion. Do not claim a general predictor improvement, reliable physical semantics, joint-policy action causality, or fresh performance benefit.

The next meaningful choice-gain test needs independent situations where candidates have different outcomes and the baseline selector sometimes chooses the worse one. This result supports continuing that research question, but adding more repeats of this already-correct mean choice cannot establish such a gain. No new run is allocated by this recommendation.

## Verification and closure

'''
audit=r['audit'];ex=r['execution']
head+=f"All{audit['calls']} value inputs, output conditioning and scalar readouts pass independent CPU checks. All{audit['exact_archive_baselines']} archived full-output/value baselines reproduce exactly;{audit['exact_actual_repeats']} repeated actual-evidence scores also match exactly. All eight context replays and24 physical command decodes pass the native runtime checks. Matched codec construction, unchanged current/action/value-placeholder frames and injected proprio are checked; no outcome labels enter model mounts.\n\n"
head+=f"Frozen source{audit['source_hashes']}files, input{audit['input_hashes']}files, lineage{audit['lineage_hashes']}entries and{audit['prior_report_hashes']}earlier result reports remain unchanged. Four model jobs used{ex['gpu_job_seconds']:.2f}GPU-job seconds of3600; coordinator{ex['jobs']['fa01-coordinator']['elapsed_seconds']:.2f}s of4200. All five owned jobs succeeded and are terminal. Each GPU admission recorded three consecutive quiet checks. No retries or replacement cases.164 existing unit checks and3 new decision-accounting checks passed.\n\n"
head+='Raw arrays and frozen source are retained locally and on DGX under `outputs/future_accuracy_2026-11-22`. Nothing was pushed. Collection remains paused, with no automatic follow-up.\n'
(D/'README.md').write_text(head)
for src,name in [(B/'case210-saved-evidence.png','case210-saved-evidence.png'),(B/'actual-pair-differences.json','actual-pair-differences.json'),(B/'mirror/closing.json','closing.json')]:shutil.copyfile(src,E/name)
print(D/'README.md')
