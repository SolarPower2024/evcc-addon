# Changelog

## 2026.12.23

Official optimizer image, build of 2026-12-23:

- The plan now respects the grid charge power of a battery, separate from its maximum charge power. evcc custom already sends it since 0.321.1-lm1; until now the optimizer ignored it.
- New optional inputs: charging and discharging efficiency per battery, and grid charging that is only on or off. evcc custom does not send them yet.
- Fixes: import and export limits are applied in the right direction, a usable plan is kept when a later stage fails, and a plan wrongly reported as impossible is checked a second time.
- Results on our test plans are identical to the previous build.
- Nothing to do for you.

## 2026.12.1

Official optimizer image, build of 2026-12-01:

- New optional input: a cap on the charge level per time step, to hold charge back for later (for example to finish a goal right before departure). evcc does not send it yet, so plans stay as before.
- Updated dependencies.
- Results on our test plans are identical to the previous build.
- Nothing to do for you.

## 2026.11.24

Official optimizer image, build of 2026-11-24:

- Fixes in the plain-language plan explanations: no charge level shown for a vehicle without a known soc, a clearer reason when the home battery covers the house while the car uses the grid limit, and no export floor for a vehicle's end value (off unless configured; evcc custom does not use them).
- Results on our test plans are identical to the previous build.
- Nothing to do for you.

## 2026.11.19

Official optimizer image, build of 2026-11-19:

- New optional inputs: a charge power limit per circuit and a safety margin against forecast errors. evcc does not send them yet, so plans stay as before.
- Fixes for the last step before a battery is full and for spending the safety margin on flat tariffs.
- Clearer explanation text when no goal falls within the plan (off unless configured; evcc custom does not use them).
- Results on our test plans are identical to the previous build.
- Nothing to do for you.

## 2026.11.9

Official optimizer image, build of 2026-11-09:

- Faster solving: each stage now starts from the previous stage's plan, and the time limits of the stages scale with the overall time limit.
- More robust answers: an incomplete solver result or an infeasible step is reported as a clear status instead of an error; implausible forecasts (above 100 MWh per step) are rejected.
- Clearer plain-language explanations of why the home battery charges from the grid or not (off unless configured; evcc custom does not use them).
- Updated dependencies. Results on our test plans are identical to the previous build.
- Nothing to do for you.

## 2026.10.18

Official optimizer image, build of 2026-10-18:

- Internal solver cleanup and updated dependencies (Python 3.14 base image); results are identical to the previous build on our test plans.
- The optional plain-language plan explanations were reworked; they stay off unless configured and evcc custom does not use them.
- Nothing to do for you.

## 2026.10.16

Official optimizer image, build of 2026-10-16:

- Faster solving: a hybrid solver combines CBC and HiGHS, and the allowed cost
  gap now scales with the size of the request (two cents by default).
- Requests with contradictory battery limits are answered with a clear error
  naming the field; an empty horizon is rejected instead of failing inside the
  model.
- Requests the solver cannot answer are logged for analysis.
- New optional endpoints for plain-language plan explanations; they are off
  unless configured and evcc custom does not use them.
- Nothing to do for you.

## 2026.10.4

Official optimizer image, build of 2026-10-04 (newest published). The previous
pin was a pre-release line of the same work; everything is now in the official
release:

- A vehicle already charging when the plan starts (`c_active`, sent by evcc
  0.316) is no longer treated as a new charging session.
- Fewer charging interruptions are preferred.
- A schedule that breaks the model is refused, whatever the solver reports.
- The cost bound is relaxed when the solver cannot hold it, and the cost stage
  no longer starves the tie break.
- Time per solve stage is capped and tuned (cost stage, continuity 2.5 s,
  split path with its own clock).
- Bad requests are logged with their cause; malformed json no longer fails.
- Nothing to do for you.

## 2026.9.14

- First version: official optimizer image, build of 2026-09-14, for evcc
  custom 0.316.0-lm1.
