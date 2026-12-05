"""Install Feature 01 schema adjuncts after model sync on an authorized site."""
import json
import os
from pathlib import Path

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from led_planning.engine.historical_dataset import canonical
from led_planning.services.feature01_access import DATASET, EVALUATION, EVIDENCE, MAINTAINER, PROTECTED, VERSION
from led_planning.services.forecast_version import core_digest, keys, legacy_claim, mac, valid_legacy

SO_FIELDS = {
    "custom_led_demand_dataset_ref": {"label": "Demand Dataset Reference", "fieldtype": "Link", "options": DATASET},
    "custom_led_historical_order_id": {"label": "Historical Order ID", "fieldtype": "Data"},
}


def preflight():
    for doctype in PROTECTED:
        if not frappe.db.table_exists(doctype):
            frappe.throw(f"Feature 01 schema sync missing {doctype}")
    if frappe.db.exists("DocShare", {"share_doctype": ["in", PROTECTED]}):
        frappe.throw("Resolve pre-existing shares on Feature 01 records before cutover.")
    if not frappe.get_meta(VERSION).has_field("legacy_seal") or not frappe.get_meta(VERSION).has_field("related_evaluation"):
        frappe.throw("Feature 01 Version links must be synced before cutover.")
    for name, expected in SO_FIELDS.items():
        field = frappe.get_meta("Sales Order").get_field(name)
        if field and (field.fieldtype != expected["fieldtype"] or (field.options or None) != expected.get("options")):
            frappe.throw(f"Sales Order Custom Field collision: {name}")
        if field and frappe.db.exists("Sales Order", {name: ["is", "set"]}) and not frappe.db.exists(DATASET, {}):
            frappe.throw(f"Uncertified values already exist for Sales Order {name}.")


def cutover():
    path = Path(frappe.get_site_path("private", "feature01-legacy-cutover-v1.json"))
    if path.exists():
        inventory = json.loads(path.read_text())
    else:
        inventory = {
            name: core_digest(frappe.get_doc(VERSION, name))
            for name in frappe.get_all(VERSION, pluck="name")
        }
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as out:
            out.write(canonical(inventory))
    for name, checksum in inventory.items():
        doc = frappe.get_doc(VERSION, name, for_update=True)
        if doc.preview_id or doc.provenance_json or core_digest(doc) != checksum:
            frappe.throw("Feature 01 legacy inventory conflicts with stored content.")
        if not valid_legacy(doc):
            frappe.db.set_value(VERSION, name, "legacy_seal",
                                mac("legacy", legacy_claim(doc), keys("legacy")[0]), update_modified=False)


def ensure_import_role():
    role = frappe.db.get_value("Role", MAINTAINER, ["desk_access", "disabled"], as_dict=True)
    if role is None:
        frappe.get_doc({"doctype": "Role", "role_name": MAINTAINER, "desk_access": 0}).insert()
    elif role.desk_access:
        doc = frappe.get_doc("Role", MAINTAINER)
        # Saving a disabled Role removes its assignments. Change only the Desk flag.
        doc.db_set("desk_access", 0)
        if not role.disabled:
            doc.update_user_type_on_change()


def bootstrap_roles():
    # Model sync creates roles from DocPerm with Desk access by default.
    from led_planning.tools.rbac import create_missing_roles

    create_missing_roles()
    ensure_import_role()


def execute():
    preflight()
    ensure_import_role()
    create_custom_fields({"Sales Order": [
        {"fieldname": name, "read_only": 1, "search_index": 1, "no_copy": 1, **definition}
        for name, definition in SO_FIELDS.items()
    ]})
    # Keep ordinary unset marker handling native. Evidence uniqueness is authoritative.
    frappe.db.add_unique(EVIDENCE, ["dataset", "demand_date"], "led_history_dataset_day")
    frappe.db.add_unique(EVIDENCE, ["dataset", "historical_order_id"], "led_history_stable_id")
    frappe.db.add_unique(EVIDENCE, ["sales_order"], "led_history_sales_order")
    cutover()
