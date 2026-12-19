# Feature 004 acceptance corrections

Corrected on 2026-12-19 on the owner instruction [retained below](#owner-instruction). This record covers the correction only. The owner later accepted Feature 004; see the [acceptance record](acceptance-record.md).

## What was wrong

**In the product.** Opening an Approved Forecast Version and choosing **Open in planning → MM Planning** could calculate the material plan on another Version. The shared hand-off between pages expired after 15 seconds without a message. MM Planning read it only after loading its own default, so when it had expired the page kept the latest Approved Version. Links to a missing, inaccessible or Draft Version had the same silent result. The expiry dates from Feature 002 and was not introduced by Feature 004.

**In the evidence.** The completion report and `integration/browser-material-planning.json` said Material Planning had run from LED-FC-00015. The screenshot from that run shows LED-FC-00016. The replay script recorded the Version it had been told to open and never read the Version on screen. The Node page tests replaced the hand-off with a stub that had no expiry, so they could not detect the fault.

## What changed

| Area | Change |
|---|---|
| Shared hand-off, `public/js/led_planning_ui.js` | The time limit is gone. The selection belongs to one navigation: it stays until the destination reads it, and is dropped if the user goes to a different page. |
| MM Planning, `demand_forecast_explorer.js` | The linked Version is claimed before any default is loaded. Calculation is blocked until it is applied. A Version that cannot be used clears the selection and shows an error; the planner must choose an Approved Version. |
| MTS Planning, `mts_inventory_planning.js` | Same behavior. MTS had never calculated on a wrong Version, but a slow load lost the selection and an unusable Version gave a misleading message about items and warehouses. |
| Generate Forecast, Forecast Evaluation, Planning Dashboard | Inspected. They receive no Forecast Version. They benefit from the shared change and needed no edit. |

No Python, schema, permission, Company scope or Feature 003 release control changed. Permission is still decided by the existing backend queries. Without a linked Version, MM Planning still starts on the latest Approved Version and MTS still starts blank.

## Results

All browser results use Chromium on `led-f004-test.localhost` after the isolation check passed. LED-FC-00014, LED-FC-00015 and LED-FC-00016 were all Approved, with LED-FC-00016 the latest. The Version is read from the calculation request the page actually sent.

| Opened or linked | MM before | MM after | MTS before | MTS after |
|---|---|---|---|---|
| LED-FC-00015, 20 s delay | Calculated **LED-FC-00016** | LED-FC-00015 | Selection lost | LED-FC-00015 |
| LED-FC-00015, no added delay | Calculated **LED-FC-00016** | LED-FC-00015 | LED-FC-00015 | LED-FC-00015 |
| Missing, inaccessible or Draft Version | Calculated **LED-FC-00016**, no message | Error, nothing calculated | Misleading message | Error, nothing calculated |
| Unavailable Company | Calculated **LED-FC-00016**, no message | Error, nothing calculated | Company message only | Error, nothing calculated |
| No linked Version | LED-FC-00016 | LED-FC-00016 | Blank | Blank |

| Check | Result | Evidence |
|---|---|---|
| Browser navigation, corrected code | 14 of 14 scenarios passed | [after](integration/browser-navigation-after.json), [before](integration/browser-navigation-before.json) |
| Original MM journey, rerun | Passed with LED-FC-00015 | [result](integration/browser-material-planning.json), [MM screenshot](integration/material-planning.png), [MTS screenshot](integration/mts-planning.png) |
| New navigation tests, original code | 4 passed, 12 failed as expected | [log](evidence/corrections-20261219/ui-navigation-before.log) |
| New navigation tests, corrected code | 16 passed | [log](evidence/corrections-20261219/ui-navigation-after.log) |
| Existing Node page tests | 7 passed | [log](evidence/corrections-20261219/ui-planning-after.log) |
| Site-free Python regression, 50 modules | 363 passed, 0 failed, 0 errors, 0 skipped; EXP-01/02/03 excluded | [log](evidence/corrections-20261219/site-free-regression.log) |
| BPMN structure, both edited diagrams | 0 errors; no approved step removed | [log](evidence/corrections-20261219/bpmn-structure.log) |
| Protected site records | Match the attestation; no new Version or planning run | [log](evidence/corrections-20261219/protected-records.log) |

The replays created no forecast, planning run or native document. The earlier API comparison of equivalent Versions in MM and MTS remains valid because no server code changed; it was not rerun.

**One invalid run was discarded.** The first replay after the fix connected to a browser left open by the earlier reproduction run, which still held the old page scripts. It therefore repeated the old behavior. The replay now uses a free port, stops the whole browser, and confirms that the loaded page and helper match this worktree before accepting a result. `browser-replay.py` had the same cleanup fault and was corrected.

## Corrected statements

The originals are kept unchanged in [original-evidence-20261219](integration/original-evidence-20261219/), with the server log of the faulty run.

| File | Correction |
|---|---|
| `completion-report.md` | Material Planning claim, test counts, method tie, approver role, accepted limitation |
| `acceptance-results.md`, `traceability.md` | AC-18 and AC-19 now cite the navigation evidence |
| `integration/browser-replay.py`, `integration/browser-guide.md` | The replay waits for and records the Version on screen |
| `integration/browser-material-planning.json`, `material-planning.png` | Replaced by the rerun. The JSON text is identical to the original, but the Version in it is now observed |
| `demo.md` | Valid dates, approver role, method tie |
| `evidence/affected-files.tsv`, `SHA256SUMS` | Regenerated. `evidence/completion-validation.json` is a historical December 19 result from before this correction |

## Other owner decisions

- **Navigation correction:** accepted by the owner on 2026-12-19. This is not yet acceptance of Feature 004.
- **Compatibility:** accepted. A server from before Feature 004 cannot read the new Forecast Versions. Keep a compatible decoder and fix forward.
- **PPC-WLS and WLS tied** in the five-method demonstration on WAPE (10.83%), RMSE (2.58), MAE (1.42) and Bias (−0.37). PPC-WLS was listed first by name order. This does not show better accuracy.
- **Approver permissions:** [assessed](approver-permission-assessment.md), nothing granted. The owner accepted the existing Manufacturing Manager plus LED Auditor combination for designated demonstration approvers on 2026-12-19. A dedicated role is deferred.
- **BPMN:** updated for the approved workflow; approved by the owner on 2026-12-19.

## Remaining limits

- Reloading MM Planning in the browser is a new visit and shows the latest Approved Version, as before.
- After any future deployment, browsers may keep the old page scripts until the Desk cache is refreshed. Include a cache refresh in the deployment steps.

## Owner instruction

> # Feature 004 — Acceptance Corrections
>
> I approve fixing the Forecast Version navigation defect before human acceptance.
>
> ## Implementation
>
> 1. Fix the MM Planning navigation issue where an explicitly selected Forecast Version can silently fall back to another Approved Version when route context expires.
> 2. Inspect all relevant consumers of the shared navigation mechanism, including MTS Planning, for the same defect.
> 3. Preserve the explicitly selected Version across slow page loads. If it is invalid, inaccessible or no longer eligible, display a clear error and require an explicit user selection.
> 4. Do not resolve the issue solely by increasing the expiration timeout.
> 5. Preserve existing permission checks, Company scope and Feature 003 release controls.
>
> ## Verification
>
> I authorize application changes and controlled test records on the existing isolated site `led-f004-test.localhost`, after verifying its runtime mapping and isolation.
>
> - Reproduce the original defect.
> - Add focused regression tests.
> - Test delayed page loading, multiple Approved Versions, invalid or inaccessible Versions and normal navigation without an explicit Version.
> - Verify equivalent downstream behavior in MM and MTS where applicable.
> - Replay the affected browser journey and confirm the actual Version used in the resulting calculation.
> - Run the relevant regression suites.
> - Correct the inaccurate existing acceptance evidence and completion report while preserving the original evidence and documenting why the correction was necessary.
>
> ## Other acceptance decisions
>
> - Manufacturing Manager permissions: assess the precise missing source permissions and the implications of assigning LED Auditor. Do not introduce broad production permission changes without further approval.
> - Update the affected BPMN diagrams to reflect the approved Feature 004 workflow. Preserve BPMN 2.0 conventions and existing approved business logic.
> - Accept the documented backward compatibility limitation, retaining the compatible decoder recovery strategy.
> - Document that PPC-WLS and WLS tied in the demonstration. Do not claim superior forecasting accuracy from this result.
> - Keep reviewer-owned checklist items unchanged.
>
> ## Boundaries
>
> Reuse the existing evidence wherever valid. Avoid unnecessary comprehensive audits, workload benchmarks or unrelated refactoring.
>
> Do not deploy, modify protected sites, enable operational release, commit, push, merge or begin Feature 005.
>
> Return an updated acceptance packet, executed test results, the changed-file inventory and any remaining owner decisions.
>
> Respond in Vietnamese.
