import unittest
from unittest.mock import patch

import frappe
from led_planning.adapters.execution import capacity_by_day, production_control


class ExecutionCompanyPermissionTests(unittest.TestCase):
    def test_dashboard_rejects_company_before_querying(self):
        for method in (production_control, capacity_by_day):
            with self.subTest(method=method.__name__), \
                    patch.object(frappe, "only_for"), \
                    patch.object(frappe, "has_permission", side_effect=frappe.PermissionError), \
                    patch.object(frappe, "get_all") as query:
                with self.assertRaises(frappe.PermissionError):
                    method("unauthorized-company")
                query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
