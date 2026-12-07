import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from led_planning.services import forecast_evaluation, forecast_version


class ForecastPresentationTests(unittest.TestCase):
    def setUp(self):
        self.series = {
            "forecast_origin": "2025-12-31",
            "forecast_date": "2026-01-01",
            "item_code": "FG-1",
            "requested_method": "weekday_mean",
            "method": "weekday_mean",
            "forecast_qty": "3",
            "actual": "4",
            "phase": "direct",
            "private_field": "not projected",
        }
        self.provenance = {
            "company": "Example",
            "items": ["FG-1"],
            "dataset": "Example dataset",
            "settings": {"review_days": 7},
            "algorithm": "operational-forecast-v1",
            "horizon": 28,
            "methods": ["weekday_mean"],
            "observed_through": "2026-01-31",
            "history_prefix": "retained prefix",
            "start": "2026-01-01",
            "end": "2026-01-28",
        }
        self.summary = {
            "stock_uom_by_item": {"FG-1": "Nos"},
            "item_metrics": {"weekday_mean": {}},
            "periods": [{"origin": "2025-12-31"}],
            "provenance": self.provenance,
        }

    def stored_document(self, rows):
        return SimpleNamespace(result_json=json.dumps({"summary": self.summary, "detail": rows}))

    def test_series_requires_access_before_read(self):
        reader = Mock()
        with patch.object(forecast_evaluation, "require_read", side_effect=PermissionError):
            with patch.object(forecast_evaluation.frappe, "get_doc", reader):
                with self.assertRaises(PermissionError):
                    forecast_evaluation.series_for("EVAL-1", "FG-1", "weekday_mean", "2025-12-31")
        reader.assert_not_called()

    def test_series_projects_only_the_selected_item_method_and_origin(self):
        other_rows = [
            {**self.series, "item_code": "FG-2"},
            {**self.series, "requested_method": "ols"},
            {**self.series, "forecast_origin": "2026-01-28"},
        ]
        with patch.object(forecast_evaluation, "require_read") as permit:
            with patch.object(forecast_evaluation.frappe, "get_doc", return_value=self.stored_document([self.series, *other_rows])):
                result = forecast_evaluation.series_for("EVAL-1", "FG-1", "weekday_mean", "2025-12-31")
        permit.assert_called_once_with(forecast_evaluation.EVALUATION, "EVAL-1")
        self.assertEqual(result["stock_uom"], "Nos")
        self.assertEqual(result["rows"], [{
            "forecast_date": "2026-01-01", "forecast_qty": "3", "actual": "4", "method": "weekday_mean",
            "phase": "direct",
        }])

    def test_series_rejects_unrecognized_selector_or_unbounded_result(self):
        with patch.object(forecast_evaluation, "require_read"):
            with patch.object(forecast_evaluation.frappe, "get_doc", return_value=self.stored_document([self.series] * 91)):
                with patch.object(forecast_evaluation.frappe, "throw", side_effect=ValueError("invalid scope")):
                    with self.assertRaises(ValueError):
                        forecast_evaluation.series_for("EVAL-1", "FG-1", "weekday_mean", "2025-12-31")
                    with self.assertRaises(ValueError):
                        forecast_evaluation.series_for("EVAL-1", "FG-1", "ols", "2025-12-31")

    def test_compatible_label_keeps_existing_filter_and_excludes_provenance(self):
        scope = {
            key: self.provenance[key] for key in ("company", "items", "dataset", "settings", "algorithm", "horizon")
        }
        scope.update(method="weekday_mean", origin="2026-02-01")
        history = {"prefixes": {"2026-01-31": "retained prefix"}}
        with patch.object(forecast_version, "require_read") as permit:
            with patch.object(forecast_version.frappe, "get_doc", return_value=self.stored_document([])):
                legacy = forecast_version.compatible("EVAL-1", scope, history)
                label = forecast_version.compatible("EVAL-1", scope, history, include_label=True)
        self.assertEqual(permit.call_count, 2)
        self.assertEqual(legacy, "EVAL-1")
        self.assertEqual(label, {"name": "EVAL-1", "start": "2026-01-01", "end": "2026-01-28",
                                 "horizon": 28, "method": "weekday_mean"})
