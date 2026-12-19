# Proposed business behavior, UX and owner decisions

Business decisions P1–P3 approved by [owner authorization](business-approval.md), attachment `980bb2f3-257b-4091-8320-0b06a6c3a488/Pasted text.txt`, recorded 2026-12-17. Clarifications below preserve complete Item-set compatibility. Technical design approval remains pending; no application behavior has changed.

## AS-IS → TO-BE

| Planner action | AS-IS | Proposed TO-BE |
|---|---|---|
| Compare models | Read metric tables and decide unaided | Per-Item recommended badge, evidence sufficiency, rationale and same comparison table |
| Choose model | Manual list | Explicit “Use recommended model”, or manual choice; no auto-approval |
| Several Item winners differ | One shared method selected manually | Keep shared manual selection; select one Item to use its own compatible recommendation |
| Generate range | Month-only UI over an existing range service | Required From/To dates with inclusive duration and coverage explanation; optional month shortcut fills dates |
| Find supporting evaluation | Existing exact-match compatible references after preview | Explain exact lead-profile match; offer profile-specific historical evaluation; allow unsupported-evidence manual generation |
| Save/approve/use | Signed preview → Draft → authorized approval → Approved consumer | Same stages, plus visible method-choice lineage and range summary |

## P1 — Recommendation policy approved business decision

Use each Item independently within the exact selected evaluation scope and retained common periods. Require two eligible models and two complete common periods. A known failed/non-converged model is excluded from recommendation; excluded periods remain excluded for everyone. Do not manufacture a new healthy-model evaluation by recovering discarded targets. Scores remain visible if no recommendation is possible.

For identical positive-demand daily pairs, WAPE and MAE have the same ordering; WAPE provides a percent explanation. All-zero actuals use MAE for the whole comparison. RMSE then absolute Bias distinguish large-error and mean-error patterns; signed Bias remains visible. Eight-decimal half-even tie groups avoid dependence on display rounding. Final lexical identifier tie-break is disclosed as a stable administrative choice, never superiority. No method preference is baked in. A one-period result says “Insufficient evidence: one common period”; two periods is not a confidence or significance claim.

Alternatives: lowest MAE throughout is mathematically equivalent under current common positive-demand targets but less comparable as a percentage. MAPE is unsuitable for zero daily demand. Per-model independent dates increase available evidence but compromise comparability. Averaging per-period WAPE changes weights relative to pooled daily pairs; reject it. Pooled Item winners obscure differing units/volume. Automatic parameter search and significance testing expand scope; defer.

## P2 — Operational dates approved business decision

O=actual certified origin and B=site business date. Require O<=B and max(O,B)<From<=To<=O+366. Default From=max(O,B)+1, default To=min(From+27,O+366) if feasible. Show “Requested period: X to Y · N days” beside controls and “Forecast coverage: O+1 to Y · H days” in preview; state that bridge rows preserve continuous coverage for planning. A valid selection later than the earliest possible date remains valid. Leap/calendar changes do not alter duration arithmetic.

This deliberately extends the month branch's future-only policy to explicit operational requests, closing the observed inconsistency. Historical assessment remains available through Evaluation. Existing valid future month/date clients remain supported; previously accepted historical explicit-date calls become invalid. The referenced owner authorization approves this compatibility tightening. Valid future explicit-date calls remain supported; historical explicit calls now fail deliberately, including existing clients that used them for backtesting. No legacy bypass is planned; those callers must use Evaluation. Do not add a hidden legacy bypass or a second operational backtesting mode.

Alternatives: expose current origin-only date restriction, allowing dates already past today, which makes “operational” ambiguous; or support an explicit historical simulation mode, which needs separate scope/authority. Making origin equal today would falsify available history; reject it. Extending the 366-day bound from From would change engine and evidence assumptions; reject it.

## P3 — Version method and evidence compatibility approved business decision

Keep one method per Version. A unanimous recommendation for all Items can populate that method only after a click. Divergent results require a shared manual choice or user selection of one Item; no automatic split or aggregate winner. An Item-subset generation cannot use the original multi-Item evaluation as compatible evidence. The original recommendation may remain visible as historical-only advice with source permission; it cannot enable a verified-compatible recommendation claim. Run a matching single-Item evaluation if a supporting link is desired; manual single-Item generation remains allowed.

Support an advanced historical “Match forecast range” option describing first lead and requested duration (not future actuals). For target start S, origin=S−G−1, N targets follow, then next window begins S+N. Only complete target windows within chosen historical range, authorized dataset and business date are eligible. N+G<=366; no partial-window scoring. Preserve monthly default evaluation and old fixed 28/31/90 clients unchanged. Exact generation profile=(G+1,N), algorithm/config/Company/Items and historical-prefix conditions still apply. Mixed monthly profiles cannot attach. Longer-than-90-day detail needs the same bounded/paged access pattern; do not expose unrestricted arrays to solve the old series cap.

Alternatives: mixed-method Versions change the persistence/approval/consumer contract; automatic split creates several review objects and operational obligations. Both defer. Approximate horizon matches would overstate evidence. Keeping evaluation horizons unchanged is smaller but makes many requested ranges permanently unsupported for recommendation transfer; exact-profile extension is preferred, with no promise every profile has enough history.

## Existing-page UX proposal

Forecast Evaluation keeps current Company/Items/months/methods and Run/Saved controls. On completion show a compact per-Item summary: “Recommended: Seasonal Naive”, “Lowest WAPE among 4 eligible models · 3 common periods · 90 daily pairs”, plus “Why this model?” disclosure with scores, tie explanation and exclusions. The metrics table stays authoritative with units and signed Bias. Add recommendation badge in the existing method row; no dashboard. On insufficient evidence, replace the badge with a reason and keep manual comparison available. Date/profile/config summaries make applicability visible without hashes.

“Use recommended model” carries company, exact Items/method/settings and an evaluation suggestion through the existing context helper to Generate Forecast. It does not carry historical target dates as operational dates. Current rights are rechecked. Manual selection is labeled “Selected manually”; changing controls clears applicable recommendation/review state. A supported unanimous multi-Item result can offer one button; divergent summary says “Items recommend different models. Choose a shared model or select one Item.” Route scope is a suggestion, never authorization.

Generate Forecast replaces mandatory month input with persistent From Date and To Date labels; optional “Choose month” shortcut fills both. Preserve chosen dates on errors. Next to dates show inclusive days; beside results show origin/full coverage and requested totals. “Generate Preview” then “Save Draft” retains existing interaction. A manual supported model always remains selectable. A compatible historical evaluation can be attached explicitly. If incompatible, say which business condition differs (e.g. “This comparison tested a different lead time”) only when source access allows it; otherwise “Evaluation unavailable.” No internal hashes, signatures, tokens, encrypted links or technical identifiers in normal business views.

Use existing layout, chart, Item selector and paged daily table, all with keyboard access, persistent labels and localized messages. During loading show progress and prevent duplicate save; empty and failed states give the next action. Late responses cannot replace newer inputs. Version detail shows Requested dates + N days, Full coverage + H days, method and authorized decision rationale; existing manager approval remains explicit.

Validation examples: “From Date must be on or before To Date.” “Choose a From Date after the current business date and verified history.” “To Date must be within 366 days of the verified cutoff.” “Verified history is too old to support a future range; ask the dataset owner to review availability.” “No comparable historical evaluation is available for this lead time and duration. You can choose a model manually.” Do not prompt dataset import or certification as an automatic remedy.

## Impact and constraints

Evaluation record retention needs policy-specific lineage or a read-only derived view; old fingerprints/content cannot change. New Version decision lineage must fit the existing sealing and permission model; physical storage is a later technical-design decision. Version requested dates already exist; expose duration consistently rather than inventing a second range. Cross-request permissions must never be cached. Preserve Feature 003 fences, current source proof and disabled operational profile.

Explorer consumes full daily coverage and may show dates before requested From; keep this existing behavior visible. MM uses its chosen planning dates and Approved complete coverage; MTS retains its stale-origin/drop-past choice and protection windows. Arbitrary generation dates do not expand consumer limits, release scope or approval rights. Do not trim bridge rows to make UI totals agree. Native ERP Forecast/MPS and native posting remain separate. No new BOM, stock, lead-time, reservation or allocation methodology is proposed.

P1–P3 business approval is recorded. Remaining gate is owner approval of the technical design. Lead-profile mismatch must offer “Run compatible evaluation” or “Continue with manual selection”; neither missing evidence nor missing recommendation alone blocks generation. Database representation, backward-compatible metadata schema, endpoint argument details and execution strategy remain later design work; technical planning through Analyze is expressly authorized by the reference above. Implementation requires separate design approval.
