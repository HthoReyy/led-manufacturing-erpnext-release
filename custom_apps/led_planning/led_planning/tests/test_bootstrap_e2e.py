import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from led_planning.tools import bootstrap_e2e


class TestE2EBootstrap(unittest.TestCase):
    def test_forecast_is_repeatable_and_covers_both_products(self):
        today = date(2026, 11, 13)
        first = bootstrap_e2e._prepared_forecast(today)
        self.assertEqual(first, bootstrap_e2e._prepared_forecast(today))
        start, rows = first
        self.assertEqual(start, "2025-11-01")
        for item in bootstrap_e2e.PRODUCTS:
            own = [row for row in rows if row["item_code"] == item]
            self.assertEqual(len(own), 28)
            self.assertEqual(own[0]["forecast_date"], str(today + timedelta(days=1)))
            self.assertEqual(own[-1]["forecast_date"], str(today + timedelta(days=28)))
            self.assertTrue(all(float(row["forecast_qty"]) >= 0 for row in own))
            self.assertTrue(all(row["method"] == "weekday_mean" for row in own))

    def test_preflight_refuses_existing_business_documents(self):
        def reject(message):
            raise ValueError(message)

        db = SimpleNamespace(count=lambda dt: 1 if dt == "Material Request" else 0)
        fake = SimpleNamespace(local=SimpleNamespace(site="new.localhost"), db=db,
                               get_installed_apps=lambda: ["frappe", "erpnext", "led_planning"],
                               is_setup_complete=lambda: True,
                               throw=reject)
        p02 = SimpleNamespace(MANIFEST={"items": [], "suppliers": []})
        with patch.object(bootstrap_e2e, "frappe", fake):
            with self.assertRaisesRegex(ValueError, "Material Request"):
                bootstrap_e2e._preflight(p02)

    def test_manifest_has_shared_subassemblies(self):
        root = Path(bootstrap_e2e.__file__).resolve().parents[4]
        data = json.loads((root / "scripts/led_manufacturing_p03_manifest.json").read_text())
        by_item = {row["item"]: row for row in data["boms"]}
        for item in bootstrap_e2e.PRODUCTS:
            self.assertIn("LED-MODULE-STANDARD", by_item[item]["materials"])
            self.assertIn("DRIVER-ASSEMBLY-STANDARD", by_item[item]["materials"])

    def test_failure_rolls_back_and_does_not_retry_seed(self):
        calls = []
        fake = SimpleNamespace(db=SimpleNamespace(rollback=lambda: calls.append("rollback")),
                               local=SimpleNamespace(site="new.localhost"))
        with patch.object(bootstrap_e2e, "frappe", fake), patch.object(bootstrap_e2e, "_run", side_effect=ValueError("conflict")) as seed:
            report = bootstrap_e2e.run()
        self.assertEqual(seed.call_count, 1)
        self.assertEqual(calls, ["rollback"])
        self.assertEqual(report["status"], "FAIL")
        self.assertTrue(report["rolled_back"])


if __name__ == "__main__":
    unittest.main()
