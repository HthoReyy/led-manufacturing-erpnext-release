"""Independently reconcile saved native fixture details against ledger rows."""
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


def main(path):
    path = Path(path)
    data = json.loads(path.read_text())
    expected_by_stage = {"submitted": (0, 0, 0, 10, 20), "partial_transfer_4_fg": (0, 8, 0, 10, 12), "partial_manufacture_4_fg": (4, 8, 8, 6, 12), "completed_10_fg": (10, 20, 20, 0, 0)}
    output = {"fixture": data["fixture"], "work_order": data["work_order"], "stages": []}
    for stage in data["stages"]:
        wo, ledger = stage["work_order"], stage["stock_ledger_entries"]
        row = wo["required_items"][0]
        produced, transferred, consumed, remaining_output, remaining_material = expected_by_stage[stage["label"]]
        assert Decimal(str(wo["produced_qty"])) == produced
        assert Decimal(str(row["transferred_qty"])) == transferred
        assert Decimal(str(row["consumed_qty"])) == consumed
        assert Decimal(str(wo["qty"])) - Decimal(str(wo["produced_qty"])) == remaining_output
        assert Decimal(str(row["required_qty"])) - max(Decimal(str(row["transferred_qty"])), Decimal(str(row["consumed_qty"]))) == remaining_material
        checks = []
        for entry in stage["entries"]:
            for detail in entry["items"]:
                amount = Decimal(str(detail["transfer_qty"]))
                expected, actual = defaultdict(Decimal), defaultdict(Decimal)
                if detail.get("s_warehouse"): expected[detail["s_warehouse"]] -= amount
                if detail.get("t_warehouse"): expected[detail["t_warehouse"]] += amount
                for sle in ledger:
                    if sle["voucher_no"] == entry["name"] and sle["voucher_detail_no"] == detail["name"] and sle["item_code"] == detail["item_code"]:
                        actual[sle["warehouse"]] += Decimal(str(sle["actual_qty"]))
                assert dict(expected) == dict(actual), (entry["name"], detail["name"], expected, actual)
                checks.append({"entry": entry["name"], "purpose": entry["purpose"], "detail": detail["name"], "item": detail["item_code"], "expected": {k: str(v) for k, v in expected.items()}, "actual": {k: str(v) for k, v in actual.items()}, "status": "PASS"})
        output["stages"].append({"stage": stage["label"], "expected_produced": produced, "expected_transferred": transferred, "expected_consumed": consumed, "expected_remaining_output": remaining_output, "expected_remaining_material": remaining_material, "engine_reconciliation": stage["reconciliation"]["status"], "ledger_checks": checks})
    output["status"] = "PASS for recorded native movements; unsupported engine states remain Needs Review"
    destination = path.with_name(path.stem + "_independent_audit.json")
    destination.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"path": str(destination), "stages": len(output["stages"]), "status": output["status"]}))


if __name__ == "__main__":
    import sys
    main(sys.argv[1])
