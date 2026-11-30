# Why did both choosers miss the outer lane at 5013?

**Both choosers placed the two finishes too far outward.** The forecast correctly expected wide to finish farther out than tight. It put tight in the lane and wide beyond it. In the recorded pushes, tight stopped short of the lane and wide finished inside. Supplying just the two recorded sideways positions made the unchanged scorer choose wide.

## The decision at 5013

The outer goal accepted a final block centre strictly between 65 and 75 mm toward the bypass side. Both routes cleared the post, crossed the finish line and stayed on the table. The forecast used the three saved Cosmos samples conditioned at step 16, followed by the existing fitted prediction of the finish. Both choosers received actual sideways contact displacement exactly as in the preceding diagnostic. [Prior comparison](../contact_sideways_2026-11-26/README.md)

| Estimate at the finish | Tight | Wide | Midpoint of the two | Wide minus tight | Choice |
| --- | ---: | ---: | ---: | ---: | --- |
| Forecast chooser, sample mean | 70.42 mm | 77.72 mm | 74.07 mm | 7.30 mm | Tight |
| Direct chooser | 69.43 mm | 76.63 mm | 73.03 mm | 7.21 mm | Tight |
| Recorded paths | 64.36 mm | 68.00 mm | 66.18 mm | 3.64 mm | Only wide succeeded |

The fixed scorer takes the smallest of the post clearance, forward finish-line margin and sideways lane margin for each sample. It averages those scores and chooses the higher-scoring route. Holding all other inputs fixed gave the following outer-goal scores for the forecast chooser.

| What we gave the scorer | Tight score | Wide score | Choice |
| --- | ---: | ---: | --- |
| Original forecast | +4.58 mm | −2.72 mm | Tight |
| Actual spacing between finishes, keeping the forecast midpoint | +2.75 mm | −0.89 mm | Tight |
| Actual midpoint, keeping the forecast spacing | −2.47 mm | +4.83 mm | Wide |
| Actual sideways positions, keeping both forecast clearances | −0.64 mm | +3.00 mm | Wide |
| Actual post and finish-line clearances, keeping forecast sideways positions | +0.48 mm | −2.72 mm | Tight |
| All three quantities recorded | −0.64 mm | +3.00 mm | Wide |

**A 7.89 mm inward correction to the forecast midpoint, averaged over the samples, was enough to reverse the choice.** Correcting only the exaggerated spacing left the forecast pointing to tight. The direct chooser showed the same pattern, with its midpoint 6.85 mm too far outward. The substitutions were applied to each paired sample before scoring. [Protocol and controls](protocol.md)

## When the recorded paths separated

Both pushes started the decision at 48.86 mm sideways (step 16). By step 48, the horizon of the saved images, tight was at 64.45 mm and wide was at 69.01 mm. Their eventual finishes were within 1.01 mm of those positions. The saved generated images, however, placed the centres at 48.91 and 49.08 mm on average. All six images were readable. At this start, little of the actual sideways motion appeared in the generated images. The fitted finish estimate supplied much of that motion and overshot on both plans. The saved comparison locates those errors, but cannot establish what additional input or training would correct them prospectively.

## How far the explanation holds on the saved decisions

The same substitutions were applied to every continuous start and both goals without changing the scoring rule. Of the 64 start–goal decisions, 24 had a sole winning push, 10 had two, and 30 had none. A total of 34 successes was attainable.

| Input change | Forecast successes | Direct successes |
| --- | ---: | ---: |
| None, using the previous actual-contact models | 32/64 | 31/64 |
| Actual spacing alone | 32/64 | 31/64 |
| Actual midpoint alone | 34/64 | 34/64 |
| Actual sideways positions alone | 34/64 | 34/64 |
| Actual post and finish-line clearances alone | 32/64 | 31/64 |

Correcting the midpoint fixed 5013 and 5025 for the forecast chooser, and 5013, 5017 and 5025 for the direct chooser, all on the outer goal. Neither lost a success. Correcting the spacing alone changed zero choices for either method. Each midpoint came from the two actual finishes for that start. The test therefore identifies information that would matter *if it could be predicted before the push*. A constant offset or a learned pre-choice correction was not evaluated.

The research implication is specific. For a fixed physical goal, getting the order of two plans right can still lead to a wrong choice if both finishes lie on the wrong side of a goal boundary in the forecast. The open test is whether a predictor can anticipate that shared position error from information available before branching, and whether that helps more than giving the same information to the direct chooser.

## Evidence

The local replay used the original 16 development starts to reproduce both fitted choosers and all 32 archived evaluation starts to reproduce their baseline scores and choices for both goals. The simulator trajectories supplied the outcome and replacement quantities only after prediction. Raw route traces reproduced all 128 route–goal outcomes. An independent arithmetic check reconstructed all 24 case-level score pairs and every bank count, fix and loss. This is a retrospective diagnostic on previously inspected runs. No simulator trials or new model samples were generated. [All per-route and per-sample results](results.json) · [Replay code](test_finish.py)
