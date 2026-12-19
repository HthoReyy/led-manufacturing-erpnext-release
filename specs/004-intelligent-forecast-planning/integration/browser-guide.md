# Disposable-site browser demonstration

Use the loopback Desk at `http://127.0.0.1:18404` in the authorized `led-f004-test.localhost` runtime. The private runtime keeps the disposable personas. Use the Demand Planner, Manufacturing Manager with existing source read access, and Production Planner in separate sessions. The demo chooses `LED Manufacturing Demo` and `LED-DOWNLIGHT-12W`.

1. Open **Generate Forecast** and select the company, Item and an inclusive 40-day range starting the day after the business date. On December 18, 2026 the range was December 19, 2026 to January 27, 2027. The verified origin was December 1, 2026.
2. Open **Forecast Evaluation**, select the same complete Item scope, and use an exact 40-day target profile with 17 gap days. Set historical evaluation dates to June 15 through October 12, 2026. Run the evaluation and inspect the per-Item model recommendation and comparison. The corresponding generation first lead is day 18.
3. Select **Review recommended model**. Confirm the matching dates in Generate Forecast. Select **Generate Forecast** to preview and resolve compatible evaluation references. Select **Use recommended model** and confirm the explicit selection and both durations. The requested 40 days fall inside 57 stored days from December 2, 2026.
4. Select **Save Draft**. Record the Version name and check its method, dates and Draft status.
5. Open the same Version as the Manufacturing Manager and select **Approve**, then confirm. Reopen as the Production Planner and choose **Open in planning → MM Planning**. Confirm that the page shows the Version you opened, then run **Calculate Material Plan**.

The [browser journey](browser-journey.json) names the steps actually reached and records the Version used. The [Forecast Evaluation](forecast-evaluation.png) and [Generate Forecast](generate-forecast.png) screenshots show the comparison and preview. The site's integration results separately verify downstream quantity equivalence, saved LED MRP Run records and unchanged protected tables.


## Browser replay commands

From the Feature 004 worktree, the dedicated Redis instance must be available at the URLs in the attestation. The supplied server refuses a mismatched site, database, source mapping or main configuration. Use the server only for the authorized disposable runtime.

```sh
export PYTHONPATH="$PWD/custom_apps/led_planning" PYTHONDONTWRITEBYTECODE=1
/workspace/development/lmd-bench/env/bin/python specs/004-intelligent-forecast-planning/integration/serve-disposable.py
```

In a separate terminal with the same environment, the browser replay can capture screenshots, exercise keyboard date validation or calculate a Material Plan for an already-approved Version.

```sh
/workspace/development/lmd-bench/env/bin/python specs/004-intelligent-forecast-planning/integration/browser-replay.py --screenshots-only
/workspace/development/lmd-bench/env/bin/python specs/004-intelligent-forecast-planning/integration/browser-replay.py --keyboard-date
/workspace/development/lmd-bench/env/bin/python specs/004-intelligent-forecast-planning/integration/browser-replay.py --approved-version LED-FC-00015
/workspace/development/lmd-bench/env/bin/python specs/004-intelligent-forecast-planning/integration/navigation-replay.py --version LED-FC-00015 --latest LED-FC-00016 --draft LED-FC-00011 --output specs/004-intelligent-forecast-planning/integration/browser-navigation-after.json
```

The original browser run captured December 18 dates. A later replay uses the current business date. The no-option replay creates a new disposable Draft and separately approves it through the Manager session. The commands above preserve the recorded Approved Version. Results overwrite only their respective browser evidence files.

The first December 19 replay opened LED-FC-00015 but calculated on LED-FC-00016. After the [correction](../acceptance-corrections.md), the rerun calculated on LED-FC-00015. `navigation-replay.py` also covers MTS, slow loading, unusable Versions and normal entry without a Version. Realtime socket transport is unavailable on this local development server. The tested flows use HTTP. [Material Planning browser result](browser-material-planning.json) · [Keyboard result](browser-keyboard.json)
