# Does a more accurate forecast still help when the finish lane narrows?

The project asks when improved world-model prediction improves physical choices. The side-aware and symmetric step-32 forecasts already exist for the same pushes. Change only the finish requirement and measure whether the same accuracy improvement still earns completions, and whether a chooser trained directly on final outcomes can do as well.

## Decisions and goals

- Use all 16 archived test starts 4900–4915, in the eight original mirrored pairs. Score both executed pushes at each start. Reuse only 4800–4815 for fitting the direct controls.
- The primary goal is a centred lane with a **60 mm half-width** (120 mm across). The reference half-width is 75 mm. The prespecified sensitivity checks are 55, 65 and 70 mm. They are repeated grades of the same 16 decisions. Keep every width and start.
- A push succeeds if the block avoids the post throughout, stays on the table, clears the original finish line with its trailing edge, and its final centre lies strictly within the requested lane. Use the supplied numerical width at decision time. Images and commands still depict the original setup. No new action, rendering or model sampling is required.

## Choices fixed before regrading the test trajectories

- For each archived pose sample, keep the original swept post and finish-line score. Narrow only the lane term, using the smaller of the original score and the new half-width minus the absolute sideways position of the predicted block centre. Average the three scores per route before choosing. A tie selects tight. Reuse the raw, symmetric, side-aware and side-aware command-only forecast samples and their original fallback.
- The primary direct comparison fits a single ridge regression to the measured post clearance, finish-line clearance and absolute final sideways position for each push on the 16 development starts. At each width it scores the tighter of these three predicted margins. It uses the same side-aware features from the start view and commands, has access to the final measurements during development, and requires no fitting for a new goal. Use the prior ridge penalty of one with a free intercept. Check whether any routes left the table.
- Also give the original direct clearance approach a separate fit for each width, with the wide-minus-tight difference in the minimum measured margin as its target. Use the same development starts and features. Retain the side-aware choices made for the original goal and each constant push as additional controls.
- Seal all deployable choices and scores before reading the new test grades. Verify the original 75 mm forecast scores and direct margin choices against the archived pre-action record. Original-width outcomes have already been studied. This is a retrospective test of new goals on saved trajectories.

## Comparisons and stopping point

At 60 mm compare side-aware versus symmetric forecasts, side-aware versus the reusable direct chooser, and rescoring versus retaining the original side-aware choices. Report changed choices, fixes, breaks and actual completions. Calculate a descriptive paired 95% bootstrap interval for the completion-rate differences by resampling the eight mirrored geometries together. Report counts at every width, including the outcomes of both pushes and the best attainable result. Inspect switches that matter and identify newly decisive starts. As a hindsight check, score the recorded step-32 pose under the same rule.

Check every route's grade against the independently archived physical summary and reproduce the original outcomes and choices. Nested centred lanes can expose a winner among two original successes, or remove the last success. They cannot turn a tight-only win into a wide-only win at the same start. Interpret a retained choice in light of this limit. Stop after this comparison and identify the next decision that the findings warrant.
