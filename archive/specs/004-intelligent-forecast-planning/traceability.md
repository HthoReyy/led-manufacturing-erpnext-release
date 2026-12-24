# Acceptance and requirement traceability

This table retains the approved test design and task mapping. See [acceptance-results.md](acceptance-results.md) for executed checks and the actual suite evidence. Pure policy cases live in test_forecast_recommendation.py; date/profile/selection/crypto cases in test_forecast_planning_contracts.py with targeted baseline suites; UI in test_forecast_planning_ui.js; true permission/concurrent-save/approval/consumer checks in feature004_site_suite.py on a separately authorized site. All paths are fully resolved in plan.md/tasks.md.

| Acceptance | Functional requirements | Business rules | Tasks | Proposed reproducible tests/evidence |
|---|---|---|---|---|
| AC-01 | FR-001/FR-002/FR-003/FR-004 | BR-001/BR-002 | T004 T006 T007 T029 | test_each_supported_method_wins; test_reordered_candidates_same_result |
| AC-02 | FR-002/FR-003/FR-004 | BR-002 | T004 T006 T029 | test_common_pair_metrics_ac02 |
| AC-03 | FR-003 | BR-002 | T004 T006 T029 | test_zero_actual_uses_mae; test_all_zero_prediction_tie |
| AC-04 | FR-003/FR-004 | BR-002 | T004 T006 T010 T029 | test_half_even_precision_and_bias_ties; test_lexical_tie_is_not_superiority |
| AC-05 | FR-002/FR-003/FR-004 | BR-001 | T004 T006 T007 T029 | test_failed_or_nonconverged_candidate_excluded; test_failed_period_not_recovered |
| AC-06 | FR-001/FR-002/FR-003/FR-004 | BR-001 | T004 T006 T007 T029 | test_single_method_or_period_insufficient; test_incomplete_legacy_evidence_unavailable |
| AC-07 | FR-001/FR-006 | BR-005 | T004 T012 T014 T015 T016 T029 | test_per_item_unanimous_and_divergent; test_no_mixed_or_auto_split |
| AC-08 | FR-005/FR-006/FR-007/FR-016 | BR-004/BR-005 | T011 T012 T014 T015 T016 T030 | test_subset_is_historical_only; test_manual_any_method_without_evaluation |
| AC-09 | FR-007/FR-011/FR-012 | BR-004 | T005 T011 T012 T014 T015 T016 T029 | test_complete_item_set_and_lead_profile_exact; test_mismatch_offers_manual_or_evaluation |
| AC-10 | FR-011/FR-012 | BR-004 | T005 T007 T008 T009 T027 T028 T029 | test_profile_45_gap16_and_partial_tail; test_profile_boundary_and_paged_series |
| AC-11 | FR-008/FR-009/FR-010 | BR-003 | T017 T018 T019 T020 T028 T029 | test_default_one_day_leap_and_cross_month; test_366_day_coverage |
| AC-12 | FR-009 | BR-003 | T017 T018 T020 T029 | test_invalid_historical_future_origin_and_rollover; test_no_possible_future_default |
| AC-13 | FR-010/FR-013 | BR-003/BR-004 | T021 T026 T027 T028 T029 | test_bridge_rows_and_requested_totals; test_original_calibration_prefix_no_leakage |
| AC-14 | FR-009/FR-011 | BR-003 | T005 T017 T018 T021 T029 T031 | test_month_and_range_equal; test_old_evaluation_modes; test_deliberate_historical_call_rejection |
| AC-15 | FR-014 | BR-006 | T011 T012 T017 T025 T029 T030 | test_tamper_expiry_and_retry_semantics; test_lost_response_and_concurrent_save |
| AC-16 | FR-007/FR-014/FR-016 | BR-004/BR-006 | T011 T022 T023 T025 T029 T030 | test_revoked_evaluation_first_save_and_retry; test_native_and_endpoint_confidentiality |
| AC-17 | FR-013/FR-014/FR-015 | BR-006 | T003 T022 T023 T024 T025 T030 T032 | test_historical_seal_ciphertext_approval_preservation; test_manager_only_approval |
| AC-18 | FR-010/FR-015 | BR-003/BR-006 | T025 T026 T030 | test_same_rows_same_mm_mts_mrp; test_consumer_protection_and_bridge_semantics; test_forecast_navigation_ui.js and integration/navigation-replay.py |
| AC-19 | FR-013/FR-016 | BR-004/BR-005 | T010 T016 T020 T024 T026 T030 | UI keyboard/profile/selection/date/paging/stale-response cases plus four captured browser journeys; corrected MM/MTS navigation replay |
| AC-20 | FR-014/FR-015 | BR-006 | T002 T003 T025 T029 T030 T032 T033 | test_protected_historical_and_source_identity; baseline site-free regression and preserved configuration hashes |

## Success-criterion coverage

| Criterion | Tasks and evidence |
|---|---|
| SC-001 | T004–T010/T029: all deterministic/failed/insufficient fixtures |
| SC-002 | T017–T021/T027–T029: exact daily coverage and measured long workload |
| SC-003 | T019/T020/T024/T030: one-cycle multi-month browser journey |
| SC-004 | T011–T016/T022–T025/T030: single selected method, Draft-only Save, explicit approval, zero native creations |
| SC-005 | T017/T021/T025–T030: month parity, consumer equal-row behavior, permissions and retries |
| SC-006 | T002/T003/T025/T028–T033: original identity, meaningful regression, limits and preservation |

Every FR001–016 and BR001–006 has direct implementation and acceptance coverage above; SC001–006 have buildable verification work. Native posting/operational enablement are exclusion checks rather than required new flows. Actor rights and isolated execution conditions belong in each future result, not only in the checklist.
