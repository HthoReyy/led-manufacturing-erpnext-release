"""Revise the LED E2E manufacturing masters using the P02/P03 seed specifications.

From the target bench run env/bin/python scripts/standardize_manufacturing.py.
The default exercises all validations and rolls back. After a site backup, pass
--apply to commit. Old submitted BOMs and open document references stay usable.
"""
import argparse
import json
import os
from pathlib import Path

import frappe
from erpnext.manufacturing.doctype.work_order.work_order import create_job_card, split_qty_based_on_batch_size
from led_planning.adapters.bom import snapshot_boms

import led_manufacturing_p02 as p02
import led_manufacturing_p03 as p03


SITE = "led-e2e-test.localhost"
COMPANY = p02.COMPANY


def item_values(item):
    return {
        k: item.get(k) for k in (
            "default_material_request_type", "lead_time_days", "default_bom",
            "is_stock_item", "is_purchase_item", "is_sales_item",
        )
    }


def update_items():
    changes = {}
    for spec in p02.MANIFEST["items"]:
        item = frappe.get_doc("Item", spec["item_code"], for_update=True)
        kind = spec["kind"]
        raw = kind == "RM"
        if (item.stock_uom != spec["uom"] or item.item_group != p02.ITEM_GROUPS[kind]
            or {row.company for row in item.item_defaults} != {COMPANY}
            or item.is_sub_contracted_item or raw != (spec["source"] == "Purchased")
            or raw == bool(item.default_bom) or (not raw and item.supplier_items)):
            frappe.throw(f"Review sourcing, company defaults and UOM before updating {item.name}")
        target = {
            "is_stock_item": 1, "is_purchase_item": int(raw), "is_sales_item": int(kind == "FG"),
            "default_material_request_type": "Purchase" if raw else "Manufacture",
        }
        if not raw:
            target["lead_time_days"] = spec["lead_time_days"]
        changes[item.name] = {"before": item_values(item)}
        if any(item.get(field) != value for field, value in target.items()):
            item.update(target)
            item.save()
    return changes


def align_operation_times(doc, name):
    expected = p03.steps(name)
    identities = [(r.operation, r.workstation, r.sequence_id) for r in doc.operations]
    if identities != [(op, ws, seq) for op, ws, _, seq in expected]:
        frappe.throw(f"Unexpected operation sequence on {doc.name}")
    changed = False
    for row, (_, _, minutes, _) in zip(doc.operations, expected, strict=True):
        if row.batch_size != 1 or row.fixed_time or row.is_subcontracted:
            frappe.throw(f"Unexpected timing or sourcing mode on {doc.name} / {row.operation}")
        if row.time_in_mins != minutes:
            row.time_in_mins = minutes
            changed = True
    return changed


def materials(doc):
    return [(r.item_code, r.qty, r.stock_qty, r.uom, r.stock_uom, r.conversion_factor,
             r.source_warehouse, r.do_not_explode, r.include_item_in_manufacturing) for r in doc.items]


def revise_bom(spec, defaults):
    code = spec["item"]
    doc = frappe.get_doc("BOM", frappe.db.get_value("Item", code, "default_bom"), for_update=True)
    if not (doc.item == code and doc.company == COMPANY and doc.is_active and doc.is_default
            and doc.docstatus == 1 and doc.routing == spec["routing"] and doc.with_operations
            and doc.quantity == 1 and len(doc.items) == len(spec["materials"])
            and {r.item_code: r.stock_qty for r in doc.items} == spec["materials"]):
        frappe.throw(f"Default BOM diverges from reference composition or routing for {code}")
    revision = frappe.copy_doc(doc)
    changed = align_operation_times(revision, doc.routing)
    for row in revision.items:
        if row.item_code not in p03.SFG:
            if row.bom_no:
                frappe.throw(f"Unexpected component BOM on {doc.name} / {row.item_code}")
            continue
        # The manifest lists children first. Preserve existing references on historic BOMs.
        if not row.bom_no or row.do_not_explode or row.item_code not in defaults:
            frappe.throw(f"Unresolved child BOM on {doc.name} / {row.item_code}")
        if row.bom_no != defaults[row.item_code]:
            changed = True
            row.bom_no = defaults[row.item_code]
    if not changed:
        return doc.name
    revision.is_default = 1
    revision.insert()
    revision.submit()
    revision.reload()
    if (materials(revision) != materials(doc) or any(
        r.bom_no != defaults[r.item_code] for r in revision.items if r.item_code in p03.SFG
    ) or not revision.is_default or not frappe.db.get_value("BOM", doc.name, "is_active")):
        frappe.throw(f"Revision failed BOM integrity check for {code}")
    return revision.name


def reference_operations(item, bom, multi_level=False):
    wo = frappe.new_doc("Work Order")
    wo.update({"company": COMPANY, "production_item": item, "bom_no": bom,
               "qty": 200, "use_multi_level_bom": int(multi_level)})
    wo.set_work_order_operations()
    result = []
    for row in wo.operations:
        # auto_create=False returns a native in-memory Job Card. No work order or card is saved.
        operation = frappe._dict(row.as_dict())
        remaining = split_qty_based_on_batch_size(wo, operation, wo.qty)
        if remaining:
            frappe.throw(f"Unexpected split Job Card mode for {item} / {row.operation}")
        card = create_job_card(wo, operation)
        if abs(card.time_required - row.time_in_mins) > 1e-7:
            frappe.throw(f"Native Job Card time differs from Work Order on {item} / {row.operation}")
        result.append({"operation": row.operation, "workstation": row.workstation, "reference_qty": wo.qty,
                       "minutes": row.time_in_mins, "job_card_minutes": card.time_required})
    return result


def execute():
    if frappe.local.site != SITE or not frappe.db.exists("Company", {"name": COMPANY, "abbr": "LMD"}):
        frappe.throw("Select the LED E2E site and company")
    items = update_items()
    defaults = {}
    for name in p03.ROUTINGS:
        doc = frappe.get_doc("Routing", name, for_update=True)
        if doc.disabled:
            frappe.throw(f"Disabled routing: {name}")
        if align_operation_times(doc, name):
            doc.save()
    for spec in p03.DATA["boms"]:
        defaults[spec["item"]] = revise_bom(spec, defaults)
    snapshot_boms(sorted(p03.FG), company=COMPANY)
    operations = {}
    full_minutes = {}
    for code in items:
        items[code]["after"] = item_values(frappe.get_doc("Item", code))
        if code in defaults:
            if defaults[code] != items[code]["after"]["default_bom"]:
                frappe.throw(f"Incorrect default BOM for {code}")
            operations[code] = reference_operations(code, defaults[code])
            full_minutes[code] = sum(r["minutes"] for r in reference_operations(code, defaults[code], True))
    if abs(full_minutes["LED-DOWNLIGHT-9W"] - 480) > 1e-7:
        frappe.throw("The native 200-unit 9W multilevel Work Order must contain 480 minutes")
    return {"items": items, "operations": operations, "multilevel_minutes_for_200": full_minutes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    sites = Path(__file__).resolve().parents[1] / "sites"
    os.chdir(sites)
    frappe.init(SITE, sites_path=str(sites))
    try:
        frappe.connect()
        frappe.set_user("Administrator")
        result = execute()
        if args.apply:
            frappe.db.commit()
        else:
            frappe.db.rollback()
        print(json.dumps({"committed": args.apply, **result}, indent=2))
    except Exception:
        frappe.db.rollback()
        raise
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
