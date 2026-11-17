import unittest
from types import SimpleNamespace
from unittest.mock import patch

from led_planning.adapters import bom
from led_planning.engine.explosion import PlanningError


class Line(dict):
    __getattr__ = dict.__getitem__


class FakeDB:
    def get_value(self, doctype, name, field):
        return "BOM-DEFAULT" if field == "default_bom" else "Nos"


def document(doctype, name):
    return SimpleNamespace(name=name, item="FG", company="LED", docstatus=0 if name == "BOM-DRAFT" else 1,
                           is_active=1, uom="Nos", process_loss_percentage=0, quantity=2,
                           items=[Line(item_code="RM", stock_qty=6, bom_no=None, do_not_explode=0)])


class BomAdapterTests(unittest.TestCase):
    def test_default_or_selected_bom_and_stock_uom(self):
        fake = SimpleNamespace(db=FakeDB(), get_doc=document)
        with patch.object(bom, "frappe", fake):
            self.assertEqual(bom.snapshot_boms(["FG"])["FG"]["name"], "BOM-DEFAULT")
            selected = bom.snapshot_boms(["FG"], {"FG": "BOM-SELECTED"})
            self.assertEqual(selected["FG"]["name"], "BOM-SELECTED")
            self.assertEqual(selected["FG"]["components"][0]["stock_qty"], "6")
            with self.assertRaisesRegex(PlanningError, "submitted"):
                bom.snapshot_boms(["FG"], {"FG": "BOM-DRAFT"})
            with self.assertRaisesRegex(PlanningError, "overrides"):
                bom.snapshot_boms(["FG"], {"OTHER": "BOM-SELECTED"})
            with self.assertRaisesRegex(PlanningError, "different company"):
                bom.snapshot_boms(["FG"], company="OTHER")


if __name__ == "__main__":
    unittest.main()
