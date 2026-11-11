"""Clarify a misleading review label; preserve frozen prompts, answers and grades."""
import hashlib
import json
from pathlib import Path
import shutil

root=Path(__file__).resolve().parents[1]
base=root/'outputs/gemma_presentation_2026-11-10'
evidence=root/'diagnostics/gemma_presentation_2026-11-10/evidence'
page=base/'comparison.html';original=base/'comparison-before-label-clarification.html'
assert not original.exists(),'Already annotated; preserve the first correction'
protected=[base/n for n in ('analysis.json','answers.json','private-key.json','baseline.json','final-report.json','readiness.json')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before={p.name:sha(p) for p in protected}
shutil.copy2(page,original);text=page.read_text()
assert text.count('Moved / Under / Released')==5
text=text.replace('Moved / Under / Released','Moved / Under dispenser / Placed + hand withdrawn')
text=text.replace('moved / under / released','moved / under dispenser / placed + hand withdrawn')
clarification='''<aside style="padding:16px;background:#fff1c2;border:1px solid #d8ad37;border-radius:8px">
<strong>Label clarification, 11 November 2026</strong>
<p>The frozen JSON field <code>released</code> asks a combined question:
is the mug under the dispenser <em>and</em> is the hand withdrawn? A “no”
does not tell us whether the hand is holding anything. It should have been
displayed as “Placed + hand withdrawn.” The old prompts, references, answers
and numerical grades have been preserved.</p>
<p>In counter211 the final hand is visibly empty, as the user identified in the
right and wrist views. For “hand empty?” the answer is yes. The mug is still
on the counter, so the old combined placement condition remains no. Empty
hands alone do not establish that a release event occurred: the robot may
never have grasped the mug. No new model run or holding-label accuracy is
claimed by this correction.</p></aside>'''
text=text.replace('<h1>Same model, different picture presentation</h1>',
                  '<h1>Same model, different picture presentation</h1>'+clarification)
page.write_text(text)
assert before=={p.name:sha(p) for p in protected}
note={'date':'2026-11-11','kind':'user-feedback-and-display-clarification',
      'source':'User inspected counter211 final right/wrist views; assistant inspected the same two saved images.',
      'counter211':{'user_hand_empty':'yes','assistant_visible_hand_empty':'yes',
                    'under_dispenser_reference':'no','frozen_released_reference':'no',
                    'release_event_from_endpoint_alone':'not established'},
      'frozen_released_definition':'mug under dispenser AND robot hand released/withdrawn',
      'display_alias':'Placed + hand withdrawn',
      'original_html_sha256':sha(original),'clarified_html_sha256':sha(page),
      'protected_artifacts_sha256_unchanged':before,
      'new_model_calls':0,'regraded_facts':0,
      'interpretation':'Agreement on the combined no does not demonstrate hand-state recognition. Prior release metrics concern the compound predicate, not a standalone holding classifier.'}
for dest in (base/'label-clarification-2026-11-11.json',evidence/'label-clarification-2026-11-11.json'):
    with dest.open('x') as f:json.dump(note,f,indent=2);f.write('\n')
print(json.dumps({'clarified_page':str(page),'protected_artifacts_unchanged':True,'new_model_calls':0}))
