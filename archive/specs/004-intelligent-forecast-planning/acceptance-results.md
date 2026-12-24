# Feature 004 acceptance evidence

These checks exercise the approved cases in [acceptance.md](acceptance.md). Synthetic or mocked site-free cases exercise numerical and service boundaries with controlled inputs. The isolated site exercises real authorization, document persistence and downstream planning. Browser coverage is recorded separately in the browser evidence. Production qualification is outside the test scope.

| Case | Executed evidence |
|---|---|
| AC-01 | Recommendation fixtures produce each of the five winners and preserve the outcome with reordered candidates. |
| AC-02 | Two common periods produce WAPE 40% and MAE 2 for both methods. RMSE 2 beats √8. |
| AC-03 | Zero actuals leave WAPE undefined. MAE selects the lower-error method and identical zero predictions use the stable method identifier. |
| AC-04 | Eight-place half-even ranking, RMSE, absolute signed Bias and lexical ties. The UI fixture renders the tie explanation. |
| AC-05 | Invalid numbers and method outputs are excluded. A forced PPC solver iteration limit excludes the failed method and discards the shared period. |
| AC-06 | Insufficient methods or periods, partial end window, corrupt evidence and absent recommendation. The UI fixture clears earlier advice. |
| AC-07 | Independent Item rankings, different stock units, divergent and unanimous outcomes. The UI fixture preserves advisory-only context when a multi-Item comparison is narrowed. |
| AC-08 | Manual and recommended preview paths, changed scope and settings, withheld incompatible references, recommendation handoff and manual recovery. See Node and site evidence. |
| AC-09 | Scope mutations for Company, Items, dataset, settings, methods, algorithm, observed cutoff, prefix, first lead and target duration reject selected evidence. Manual generation still works. |
| AC-10 | Exact 45-day windows with a 16-day gap; partial tail; 366/367 coverage boundary and authorized 90-row series pages. The live scenario uses 33 targets and a 17-day gap. |
| AC-11 | Future date defaults and requested/full duration in the UI test, leap day and year boundary, one-day target and maximum coverage in Version and workload fixtures. |
| AC-12 | Invalid date forms and order, past/business-day and future-origin rejection, 367 rejection, stale UI response and first Save after rollover with a legacy token. |
| AC-13 | Content and totals for requested dates versus bridge days, origin-aligned 28-day blocks across arbitrary ranges, actual-only calibration, and full 366-day generation. |
| AC-14 | Equivalent explicit and month previews for 28-, 29-, 30- and 31-day months, old fixed/month evaluation behavior and explicit rejection of historical generation. |
| AC-15 | Tampering, expiry, cross-actor, source checks and successful exact retry covered in site-free suites. The isolated driver exercises concurrent saves of one signed intent and checks one Version identity. |
| AC-16 | Existing source and Version permission negatives plus revoked Evaluation rights at first Save, exact retry and decision disclosure. Absence and inaccessible evidence are identical to the reader, including no Desk permission message. |
| AC-17 | Real Draft preview/save and separate manager approval; authorization-scoped rationale; legacy seal and encrypted-reference decode; preserved historical records. |
| AC-18 | Site-free Explorer/MM/MTS/MRP conversion of the saved bridge-inclusive rows, continued explicit stale-origin handling and rejection of an incomplete protection window. Live equivalent Approved Version processing is reported by the isolated suite. Opening a chosen Version in MM and MTS is covered by 16 Node tests and 14 Chromium scenarios after the [December 19 correction](acceptance-corrections.md). |
| AC-19 | DOM-level page execution and browser verification of key workflows. The published browser evidence specifies which interactions ran in Chromium. The original Material Planning step used the wrong Version and was replaced by a [verified rerun](acceptance-corrections.md). |
| AC-20 | Full site-free regression excluding frozen experiment execution, Git/configuration/mapping comparison and readback of protected isolated records. |

[Verification commands](implementation-evidence.md) · [Task mapping](traceability.md) · [Completion report](completion-report.md)
