# Feature Specification: Intelligent Forecast Planning

**Feature Branch**: `004-intelligent-forecast-planning`
**Created**: 2026-12-17
**Status**: Business and technical design approved. See [technical approval](technical-approval.md) and the implementation evidence.
**Input**: Owner request “Feature 004 — Intelligent Forecast Planning”, attachment `9b79312a-3d7f-4a86-b77f-20a32da44311/Pasted text.txt`.

## Scope and Evidence

**Business problem and decision**: Demand planners can compare historical forecast metrics but must choose a method themselves; operational generation exposes only calendar months. Provide an explainable recommendation and an inclusive daily date range, followed by the existing preview, Draft and manager approval workflow.

**Approved scope reference**: The owner's instruction authorizes this analysis, specification and clarification, using accepted Feature 003 checkpoint `565f412e149606a9dfe158fcd3cf59d3421b4e68`. Subsequent owner authorization “Feature 004 — Business Approval and Technical Planning”, attachment `980bb2f3-257b-4091-8320-0b06a6c3a488/Pasted text.txt`, approves P1–P3 subject to its scope/evidence clarifications; see [business approval](business-approval.md). Constitution 2.0.0 applies, including the recorded 2026-12-15 scope-authority amendment. Applicable process sources are `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn`, `docs/MM_PP_PLANNING.md`, and `docs/ROLE_PERMISSIONS.md`; the native Forecast/MPS branch in `NATIVE/03_NATIVE_SALES_FORECAST_LIMIT.bpmn` stays separate.

**Reference context**: This extends existing forecasting decision support. It makes no new academic, production-effectiveness, procurement or native posting claim and changes no historical experiment.

**Measurable value and feasible bounds**: One to three Items, up to five existing methods, one method per Version, at most 366 days from certified origin through coverage end. Eliminate repeated monthly generation for a multi-month range. Recommendation uses existing retained evidence. See SC-001–006 and the bounded acceptance matrix.

**AS-IS evidence**: [Targeted source audit](as-is.md), [business design and alternatives](business-design.md), [acceptance cases](acceptance.md). Claims there are source-confirmed or historical evidence; no current site behavior is claimed as runtime-verified.

**In scope**: Per-Item recommendations in the selected evaluation scope; common-period metric comparison; explicit recommended/manual method choice; evaluation-to-generation context; From Date / To Date; evaluation lead-profile compatibility for arbitrary ranges; visible requested/full coverage; backward compatibility and downstream regression.

**Out of scope**: New forecast engines, tuning/search, mixed-method Versions, automatic approval, dataset extension/import/cutoff change, frozen research changes, new dashboards/navigation, procurement intelligence, Feature 003 redesign/performance/fencing work, production qualification, site deployment, operational enablement, push or merge.

**Status of claims**: The owner has accepted Feature 003. TO-BE business behavior is owner-approved; the approved technical design and verification status are recorded separately. Existing capabilities and limitations are separately identified in the audit. P1–P3 approval is explicit in the authorization reference above.

## Clarifications

### Session 2026-12-17 — owner authorization

- Owner instruction resolves changed Item scope: historical per-Item advice remains visible only with source permission; complete Item-set compatibility remains mandatory. Offer compatible evaluation or manual generation without auto-attaching incompatible evidence.
- Lead-profile mismatch offers compatible evaluation or manual selection; recommendation/evidence absence alone cannot block generation.
- Ranking ties are deterministic ordering, not proof of accuracy superiority. Future-only explicit-date tightening is intentional; valid future month clients retain equivalence.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Explain a model recommendation (Priority: P1)

**Actor and trigger**: Authorized LED Demand Planner runs or opens an evaluation; authorized readers may inspect its retained results.
**Inputs and outputs**: Company, one to three Items, certified historical dataset, selected methods, historical targets, lead profile and settings produce per-Item metric comparison and recommendation status.
**Independent Test**: A fixture where Seasonal Naive has the lowest comparable WAPE recommends Seasonal Naive, with dates, pair counts and rationale; no method is privileged.
**Acceptance Scenarios**:

1. **Given** at least two eligible methods and two complete common periods, **When** evaluation completes, **Then** each Item shows the method selected by BR-002 and a reason tied to retained evidence.
2. **Given** zero actual demand across common targets, **When** methods are compared, **Then** WAPE displays “Undefined: zero actual demand” and selection uses MAE; zero is not substituted for undefined WAPE.
3. **Given** a failed/non-converged candidate, incompatible evidence, one period, or fewer than two eligible candidates, **When** results appear, **Then** excluded methods and reasons are visible and insufficient evidence produces no recommendation where BR-001 fails.
4. **Given** a historical saved evaluation, **When** opened, **Then** its stored metrics/evidence are unchanged; any derived recommendation identifies the applied rule version or reports that required evidence is unavailable.

### User Story 2 - Choose and carry a method to generation (Priority: P1)

**Actor and trigger**: Demand Planner reviews a recommendation and selects “Use recommended model” or a manual method.
**Inputs and outputs**: Evaluation scope, selected Item(s), method and settings become proposed generation inputs; operational dates are separately validated.
**Independent Test**: User can choose a different eligible method and save that method in a Draft without auto-approval.
**Acceptance Scenarios**:

1. **Given** all selected Items have the same recommendation, **When** the planner explicitly accepts it, **Then** one method is selected for all Items and the rationale remains inspectable.
2. **Given** Items recommend different methods, **When** generating for all Items, **Then** the planner must choose one shared method manually; selecting one Item retains the old per-Item recommendation only as historical advisory information. Offer a compatible single-Item evaluation, or manual generation using any supported method; do not attach the multi-Item evaluation. No mixed-method Version or automatic split occurs.
3. **Given** changed dates/settings/scope or lost source access, **When** entering generation or saving, **Then** recommendation applicability and evaluation linking are checked again; incompatible evidence cannot be attached as supporting evidence. Offer “Run compatible evaluation” and “Continue with manual selection”; lack of compatible evidence alone never blocks generation.

### User Story 3 - Generate a flexible daily forecast (Priority: P1)

**Actor and trigger**: Demand Planner selects operational From Date and To Date and requests a preview.
**Inputs and outputs**: Company/Items, certified origin, dates, one method/settings and optional compatible evaluation produce complete daily coverage and requested-range summaries.
**Independent Test**: One request spanning two partial months previews and saves one Draft with every required date and correct requested totals.
**Acceptance Scenarios**:

1. **Given** origin O and business date B, **When** operational dates satisfy `max(O,B) < From <= To <= O+366 days`, **Then** preview shows requested duration `To−From+1`, full coverage duration `To−O`, and daily rows from `O+1` through To for each Item.
2. **Given** a later From, **When** forecasting, **Then** bridge days between origin and From are retained, requested totals only include From through To, and 28-day reconciliation alignment remains anchored to O.
3. **Given** reversed/missing/invalid dates, historical targets or coverage beyond O+366, **When** preview is requested, **Then** a field-specific message prevents preview/save; dates are not silently shortened or moved.
4. **Given** an existing valid month client, **When** it supplies only its month, **Then** bounds and forecast quantities remain equivalent to that month's explicit future range.

### User Story 4 - Review and consume the same Forecast Version (Priority: P1)

**Actor and trigger**: Planner saves reviewed preview; authorized Manager separately approves; production planner selects Approved Version in MM or MTS.
**Inputs and outputs**: Reviewed forecast becomes Draft, then Approved through existing authority; forecast rows feed existing planning and MRP contracts.
**Independent Test**: Approved arbitrary-range Version produces the same downstream inputs as the equivalent daily rows and preserves existing stale-origin/coverage/release guards.
**Acceptance Scenarios**:

1. **Given** any scope/method/date change after preview, **When** Save is attempted, **Then** the old review is invalid and a new preview is required; exact retries reuse one Version.
2. **Given** Draft or unauthorized Version, **When** consumed/approved, **Then** the existing denial applies. Recommendation never grants approval or native creation rights.
3. **Given** an Approved historical Version, **When** Feature 004 is introduced, **Then** its quantities, signatures, approvals and linked evidence remain unchanged.

### Edge Cases

All-zero demand, equal/near-equal metrics, positive/negative Bias, finite-value failures, fallback, missing or partial targets, single method/period, different Item UOMs, divergent Item winners, mixed historical lead profiles, arbitrary and incompatible horizon, leap day/year boundary, one-day and 366-day coverage, 367-day rejection, stale preview, midnight business-date rollover, revoked access, duplicate saves, unavailable history, and consumer horizons shorter than requested generation. See AC-01–20.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After evaluating selected available methods, show a recommendation status for each Item within the exact Company/dataset/Item-set/period/lead-profile/settings/algorithm scope. Label it “best among evaluated eligible models”; do not imply unevaluated models were assessed.
- **FR-002**: Compare daily forecast/actual pairs on identical complete historical targets and origins for all candidates. Retain common-period and pair counts and exclusion reasons. Do not average period percentages or pool Items to select an Item winner.
- **FR-003**: Apply BR-001 eligibility and BR-002 ranking deterministically; show WAPE, MAE, RMSE, signed Bias and UOM, with explicit undefined values. Never hardcode a winning method.
- **FR-004**: Explain the chosen metric, runner-up difference, tie rule if used, common dates/periods, failed/excluded models and limited evidence. Retain recommendation policy identity and evidence lineage; show business labels in normal views.
- **FR-005**: Preserve explicit manual choice of any supported generating method, including one lacking evaluation evidence; label it manual/unassessed and do not imply recommendation endorsement. Do not require an override justification or approval workflow beyond existing Version approval.
- **FR-006**: Keep one method per Version. Enable multi-Item “Use recommended model” only for a unanimous supported recommendation. On single-Item selection from a multi-Item evaluation retain its old recommendation only as historical advice, offer a compatible single-Item evaluation or manual generation with any supported method, and do not attach the incompatible evaluation. Never split automatically.
- **FR-007**: Revalidate the entire evaluation scope/profile/dataset lineage before attaching evidence or describing a recommendation as applicable to generation. An incompatible evaluation remains viewable only with its own permissions and clear historical-only context; offer a compatible evaluation or manual selection. Generation must not be blocked solely because a compatible evaluation or recommendation is unavailable.
- **FR-008**: Provide required From Date and To Date controls. Propose earliest permissible future day as From, and 28 inclusive days as default duration, capped only during initial defaulting at O+366. If no future day is possible, leave generation unavailable with an explanation. Never alter entered dates silently.
- **FR-009**: Enforce BR-003 server-side for new previews, including direct explicit-date clients. Preserve valid month requests and reject simultaneous month and explicit range inputs as ambiguous. This intentionally tightens the historical-date behavior of the existing explicit-range interface and requires owner approval (P2).
- **FR-010**: Preserve all daily projection rows from O+1 through To, quantity precision, method identity, original calibration, 28-day blocks and solver validation. Summaries/chart default to requested dates and distinguish full stored coverage.
- **FR-011**: Preserve historical monthly evaluation and fixed 28/31/90-day clients. Add an explicitly selected fixed lead-profile evaluation option with target duration N and gap G, where `1<=N`, `0<=G`, `N+G<=366`. Origin for each target start S is `S−G−1`; only complete windows count. Reject ambiguous period-mode inputs. No future target/certification extension is authorized.
- **FR-012**: A linked evaluation must have exactly the generation lead profile `[(From−O, To−From+1)]`, as well as matching Company, complete Item set, dataset, configuration, algorithm and verified historical prefix. The complete Item set must match, including after single-Item selection from a multi-Item evaluation. Mixed calendar-length profiles and nearest-horizon matches are not eligible links. Offer a compatible evaluation or manual selection when the profile differs; evidence absence alone never blocks generation.
- **FR-013**: Preview and Draft/Approved detail must show requested dates, inclusive requested days, origin, full coverage dates/days, Item UOM, chosen method, recommendation/manual status and compatible evaluation where evidence permissions allow. Preview displays the selected mode; persisted readers see a generic unavailable-details state when absent or inaccessible evidence cannot safely be distinguished. Historical metadata absence must be explicit, never fabricated.
- **FR-014**: Preserve signed actor/site-bound review, 15-minute expiry, source drift checks, idempotent retries, reauthorization on every request, immutable generated content and separate authorized manager approval. Recommendation lineage must not disclose an evaluation reference to a reader lacking its permission.
- **FR-015**: Preserve Demand Forecast Explorer, Material Planning, MTS and MRP daily-row contracts, existing per-consumer limits, stale-origin decisions, rounding and operational release boundaries. No generation action creates a Material Request or enables creation.
- **FR-016**: Reuse existing pages and persistent native labels, keyboard-accessible actions, localized dates/messages, progress/empty/error states and bounded/paged detail. Changing controls invalidates old results; late responses cannot restore a stale recommendation or save action. No debug metadata belongs in normal business displays.

### Business Rules and Process Impacts

| Rule ID | Trigger and inputs | Decision or calculation | Output and exception | Upstream/downstream impact |
|---|---|---|---|---|
| BR-001 | Completed selected evaluation | At least two eligible candidates and two retained complete common periods; valid finite nonnegative predictions, matching requested method, converged solver. Any method explicitly failing generation in the selected run is excluded from recommendation. Periods excluded by the existing evaluator remain excluded; do not recover discarded targets. | No recommendation when insufficient; retained metrics still usable manually. Failure exclusions may reduce the cohort to one. | Conservative evidence reuse, no engine rewrite or silent per-Item retry. |
| BR-002 | Same Item and common daily pairs | Error e=forecast−actual. WAPE=100×sum(abs(e))/sum(actual) when denominator positive; otherwise MAE=sum(abs(e))/n for every candidate. Rank ascending primary score, RMSE=sqrt(sum(e²)/n), abs(Bias), then stable lexical method identifier. Bias=sum(e)/n, positive means overforecast. Numeric ranking values rounded to 8 decimal places using half-even solely for deterministic tie groups; displayed 2 decimals never determine ranking. | Deterministic winner; disclose metric ties and lexical tie-break as no accuracy distinction. | No pooled cross-UOM ranking or directional bias preference. |
| BR-003 | Operational generation; certified origin O, site business date B | `max(O,B)<From<=To<=O+366`; duration is inclusive, full horizon is To−O. O must not exceed B. | Reject historical/future origins and invalid coverage with actionable message. Historical experiments use Evaluation, not operational generation. | Bridge rows retained; no forced origin change or dataset recertification. |
| BR-004 | Optional evidence link | Exact lead-profile and source/config/algorithm compatibility; evaluation observed-through <= O and prefix unchanged. | Incompatible evaluation cannot be linked/endorsed; user may continue manually. | Existing evidence confidentiality and no future-data leakage. |
| BR-005 | Several Items | Rank each Item; same full selection scope applies to all. One method for the Version. | Divergent/no recommendation requires shared manual choice or user-selected single Item; old advice is historical-only until a compatible single-Item evaluation exists, and manual generation requires no evaluation. | No mixed version, automatic splits or pooled winner. |
| BR-006 | Save and approval | Reviewed input and output must still match; approval is a separate manager action. | Retry same reviewed intent reuses one Draft; altered/expired/drifted review fails. | No historical changes or new native transactions. |

**Source and document lineage**: Certified daily Sales Order evidence → retained evaluation with common-period inputs/targets → policy-specific recommendation → explicit selected method → signed preview → Forecast Version → MM/MTS LED MRP Run → existing separately authorized native handoff. Keep evaluation references permission-scoped even when recommendation metadata is added.

**Authorization and approval**: Existing LED Demand Planner/Manager service-role and document/source rights continue; role alone is insufficient. Production readers get only their currently authorized view. Dataset/evidence maintenance is not granted. Manufacturing Manager/System Manager approval remains an explicit action with source/target rights. No cross-request authorization caching.

**Native ERPNext boundary**: This feature stops at forecast decision support; MM/MTS/MRP retain their existing controlled path to native Drafts. Native submit, procurement, production and stock posting stay under native authority.

**Lifecycle and change history**: Evaluations remain immutable retained comparisons. Recommendation is advisory, not a document approval state. Versions retain Draft → Approved → Superseded behavior; no new automatic transition. Old evaluations can receive a read-only derived view identified by policy version only when evidence suffices; never rewrite their content/fingerprint. Approved Versions never acquire retroactive recommendation decisions. New Versions retain selected method and recommendation/manual choice lineage without bypassing seals.

### Key Entities *(include if feature involves data)*

- **Certified historical dataset**: Existing authorized Company/Item daily evidence, cutoff and prefix identity; unchanged authority.
- **Forecast Evaluation**: Immutable source scope, periods/origins, methods/configuration, metrics, failures and algorithm lineage.
- **Model Recommendation**: Advisory result per Item and exact evaluation scope, policy identity, eligible candidates, score/tie rationale and evidence sufficiency; not an operational authorization.
- **Forecast Version**: Existing one-method forecast with origin, requested dates, continuous daily rows, settings, private evaluation association, preview/decision lineage and separate approval audit.
- **Lead profile**: First forecast lead and inclusive requested duration; e.g. first lead 17 and duration 31 differs from first lead 1 and duration 31.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every eligible acceptance fixture produces the expected per-Item winner and explanation, with identical outcomes on repeated runs and reordered candidate lists; every insufficient/incompatible fixture states why no recommendation applies.
- **SC-002**: All operational range boundary fixtures validate exactly, and 100% of saved new forecasts contain one daily row per Item/date from O+1 through To with no gaps or duplicates.
- **SC-003**: In one preview/save cycle, a planner can generate a range spanning partial months and see requested duration, total and method before saving one Draft; no repeated monthly generation is required.
- **SC-004**: Every manual-choice and divergent-Item fixture preserves the chosen single method; zero Versions become automatically Approved and zero native transactions are created by evaluation/generation/save.
- **SC-005**: Equivalent valid month and range fixtures have equal dates, quantities and downstream planning inputs within existing numerical tolerances; all permission-negative and stale/retry acceptance cases retain safe outcomes.
- **SC-006**: Existing historical evidence, approved Versions, Feature 003 controls, main mapping and certified data pass preservation checks. Acceptance records distinguish executed checks from future verification; forecast accuracy is not claimed to improve without new evidence.

## Assumptions and Limitations

- Proposed defaults P1: conservative common-period eligibility (two methods/two periods), WAPE/MAE and tie rules; P2: future-only operational dates enforced consistently, earliest future day plus 28-day defaults, 366-day origin bound; P3: manual shared method on divergent Item recommendations and exact-profile evaluation support. These three business choices are approved by the referenced owner instruction, with the complete Item-set and advisory-only clarifications recorded above.
- WAPE and MAE rank identically for one Item over identical positive-demand pairs; WAPE offers a scale-normalized explanation. MAE remains defined on all-zero targets. Neither establishes future accuracy or inventory/service improvement. RMSE highlights large misses; absolute Bias does not favor over/underforecast.
- Two periods is a modest evidence threshold, not statistical confidence. Excluded dates and selected method set affect recommendation scope. Selection is among evaluated models only; no automatic search, inference about untested settings, or statistical significance claim.
- Current evaluator uses a shared cohort for up to three Items. One Item/model failure may remove an entire period; insufficient evidence is an allowed outcome. Per-Item period recovery and re-executing healthy models are deferred.
- Long origin-to-target gaps can leave no complete matching historical windows; exact-profile evidence is not guaranteed. Generation can continue manually. Full 366-day generation support does not expand MM/MTS consumer horizons or operational qualification.
- The installed dataset bounds (2024-01-01 through 2027-06-30) are source constants, not proof all dates are certified/available. Use actual authorized coverage and current business date. A stale cutoff can leave no permissible future range; report this without changing certification.
- No latency SLA or performance improvement is introduced. Keep requests bounded; later design must measure long-horizon workload before release. Feature 003 measured limitations are retained as [technical debt](technical-debt.md).

## Business Approval

**Owner decision**: Approved P1–P3 subject to the clarifications integrated in User Story 2, FR-006/FR-007/FR-012 and BR-005. Technical design approval is recorded in [technical approval](technical-approval.md).
**Approval evidence**: Owner authorization “Feature 004 — Business Approval and Technical Planning”, attachment `980bb2f3-257b-4091-8320-0b06a6c3a488/Pasted text.txt` (recorded 2026-12-17; original preserved in business-approval.md). The business approval authorized planning through Analyze. Subsequent technical approval authorized implementation, convergence and one attested disposable site. See technical-approval.md for the exact scope.
