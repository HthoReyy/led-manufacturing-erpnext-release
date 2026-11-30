# Known Limitations and Evidence Gaps

**Purpose:** Preserve observed constraints and unresolved evidence without proposing solutions.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; governance files are untracked drafts).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** approved thesis outline; `README.md`; `docs/MM_PP_PLANNING.md`;
`docs/ROLE_PERMISSIONS.md`; P0-06 native baseline; source in `adapters/`, `engine/`,
`services/`; research manifests; supplementary historical reports.
**Evidence limitations:** This document records source and prior-report observations, not new
runtime diagnosis. No feature decision follows from an entry.

| Classification | Observation and evidence |
|---|---|
| OBSERVED LIMITATION | `README.md` says the release is for research/demo and is not verified production-ready. Synthetic simulation is not proof of enterprise effectiveness. |
| OBSERVED LIMITATION | `docs/MM_PP_PLANNING.md` says individual MRP runs allocate stock only within a run; they do not reserve stock across independent runs. Current stock/coverage must be re-evaluated before parallel releases. |
| OBSERVED LIMITATION | The MTS page labels capacity “Not assessed” (`docs/MM_PP_PLANNING.md`). Production Control has a separate read-only single-workstation comparison with eligibility restrictions (`adapters/execution.py:compare_capacity`). |
| OBSERVED LIMITATION | `engine/scenario.py:simulate` uses coarse capacity factors; it does not reschedule Work Orders, post stock or guarantee material-ready dates. |
| OBSERVED LIMITATION | `adapters/forecast_generation.py:generate_version` permits the explicit Synthetic LED dataset. This is not observed real-sales forecasting. |
| DOCUMENTED BEHAVIOR | Native Sales Forecast submission did not create Production Plan; tested Demand Planner lacked MPS Create (`NATIVE/03_NATIVE_SALES_FORECAST_LIMIT.bpmn`; P0-06). |
| DOCUMENTED BEHAVIOR | P0-06 found Shop Floor could record a draft Job Card but could not submit it without related Work Order write; Manager submitted it. No separate Manager approval workflow for Production Plan was present on that test site. |
| SOURCE DISCREPANCY | `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn` models steps after Material Request Draft. `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn` and P0-06 state the verified custom handoff ends at Draft/Claim; native downstream was tested on separate data. The reference diagram must not be read as end-to-end custom automation evidence. |
| SOURCE DISCREPANCY | `bench --site lmd.localhost list-apps` displays `led_planning 0.1.0 main`, while the repository checkout is on `chore/spec-kit-adoption`. The Bench app symlink resolves to this checkout; the branch label was not treated as evidence of a different source tree. |
| UNVERIFIED | Current `lmd.localhost` effective per-user rights, production transaction state, and E2E behavior were not tested here. `bench list-apps` establishes installation, not workflow correctness. |
| UNVERIFIED | The outline cites five papers, but full texts were not found in the release repository. Their details beyond the outline's bibliography were not independently checked. |
| HISTORICAL TEST EVIDENCE | Supplementary EXP-01 is exploratory; EXP-02 uses five synthetic independent seeds; EXP-03 is secondary to EXP-02. Their reports explicitly limit generalization. |
| HISTORICAL TEST EVIDENCE | Supplementary RESUME-10 fresh-site reproduction was blocked in its environment. Its older version and commit conditions cannot be assumed current. |

The approved outline and the source baseline differ in **scope versus implementation**: the
outline specifies eventual production-control and evaluation objectives; source confirms narrower
current endpoints and historical tests. This is an evidence distinction, not an authorization
to design or implement missing functionality. Business interpretation of any process conflict
belongs to the project owner and ChatGPT.
