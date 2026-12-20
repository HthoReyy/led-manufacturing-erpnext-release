"""P0-01 through P0-06 permissions, applied by the P01 Master Data bootstrap."""
import json
from pathlib import Path

import frappe
from frappe.permissions import add_permission, get_valid_perms, rights, update_permission_property

ROLES = {
    "SA": "LED Sales Officer", "DP": "LED Demand Planner",
    "PP": "LED Production Planner", "PM": "LED Production Manager",
    "PO": "LED Purchasing Officer", "WH": "LED Warehouse Officer",
    "SF": "LED Shop Floor Operator", "MD": "LED Master Data Manager",
    "AU": "LED Auditor", "IT": "LED System Administrator",
}
CODES = {"R": "read", "C": "create", "W": "write", "S": "submit", "P": "report", "L": "select"}
MATRIX_TEXT = """
Account|SA:L PO:L WH:L
Company|SA:R DP:R PP:R PM:R PO:R WH:R SF:R MD:R AU:R
Item|SA:R DP:R PP:R PM:R PO:R WH:R SF:R MD:RCW AU:R
Warehouse|DP:R PP:R PM:R PO:R WH:R SF:R MD:RCW AU:R
Customer|SA:RCW DP:R PP:R PM:R AU:R
Supplier|PO:RCW WH:R AU:R
BOM|PP:RP PM:RP PO:R WH:R SF:R MD:RCWSP AU:R
Operation|PP:R PM:R SF:R MD:RCW AU:R
Workstation|PP:R PM:R SF:R MD:RCW AU:R
Sales Order|SA:RCWSP DP:R PP:R PM:R AU:R
Sales Forecast|SA:R DP:RCWSP PP:R PM:R AU:R
Production Plan|PP:RCWS PM:R AU:R
Material Request|PP:RCWSP PM:RP PO:RP WH:R AU:R
Request for Quotation|PO:RCWS AU:R
Supplier Quotation|PO:RCWS AU:R
Purchase Order|PP:R PM:R PO:RCWSP WH:RP AU:R
Purchase Receipt|PP:R PM:R PO:R WH:RCWSP AU:R
Work Order|PP:RP PM:RCWSP WH:R SF:R AU:R
Job Card|PP:R PM:RCWSP WH:R SF:RCWS AU:R
Stock Entry|PP:R PM:R WH:RCWSP SF:R AU:R
LED Forecast Version|DP:RCW PP:R PM:R AU:R
LED MRP Run|DP:R PP:RCW PM:RW AU:R
LED Replenishment Claim|PP:R PM:R PO:R AU:R
LED MTS Allocation|PP:R PM:R AU:R
LED Production Scenario|PP:RCW PM:RCW SF:R AU:R
"""
# Approved separately from the accepted 120-row matrix, for authorized sites only.
PROCUREMENT_TEXT = """
Item Price|PO:R
Payment Terms Template|PO:R
"""
PROCUREMENT_NATIVE = (("Purchase Order", "Accounts Manager"),)
NAVIGATION = (
    ("Page", "demand-forecast-explorer", "page/demand_forecast_explorer/demand_forecast_explorer.json"),
    ("Page", "mts-inventory-planning", "page/mts_inventory_planning/mts_inventory_planning.json"),
    ("Page", "production-control", "page/production_control/production_control.json"),
    ("Page", "procurement-payment-planning", "page/procurement_payment_planning/procurement_payment_planning.json"),
    ("Page", "production-cost", "page/production_cost/production_cost.json"),
    ("Workspace", "LED Planning", "workspace/led_planning/led_planning.json"),
)
METADATA = Path(__file__).resolve().parents[1] / "led_planning"
PERM_FIELDS = ["parent", "role", "permlevel", "if_owner", *rights]


def matrix(text=MATRIX_TEXT):
    rows = {}
    for line in text.strip().splitlines():
        doctype, assignments = line.split("|")
        for assignment in assignments.split():
            code, flags = assignment.split(":")
            rows[doctype, ROLES[code], 0, 0] = {CODES[flag] for flag in flags}
    return rows


def procurement_rows():
    """Exact LED grants of the procurement feature that live in DocType metadata."""
    read = {("LED Procurement Proposal", role, 0, 0): {"read", "report"}
            for role in (ROLES["PP"], ROLES["PO"], ROLES["PM"], ROLES["AU"])}
    read.update({("LED Procurement Proposal", role, 1, 0): {"read"} for role in (ROLES["PO"], ROLES["PM"], ROLES["AU"])})
    read.update({("LED Supplier Order Rule", role, 0, 0): {"read"} for role in (ROLES["PM"], ROLES["AU"])})
    read["LED Supplier Order Rule", ROLES["PO"], 0, 0] = {"read", "create", "write"}
    return read


def production_rows():
    """Read-only grants of the replanning and exception records. Their services do every write."""
    return {**{("LED Production Replan", ROLES[c], 0, 0): {"read"} for c in ("PP", "PM", "AU")},
            **{("LED Production Exception", ROLES[c], 0, 0): {"read"} for c in ("PP", "PM", "PO", "WH", "SF", "AU")}}


def cost_rows():
    """Read-only grants of the analytical standard cost. Its service does every write."""
    return {("LED Standard Cost Baseline", ROLES[c], 0, 0): {"read"} for c in ("MD", "PM", "AU")}


def _key(row):
    return row.parent, row.role, int(row.permlevel or 0), int(row.if_owner or 0)


def _grants(row):
    return {flag for flag in rights if row.get(flag)}


def _admin_preflight():
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError("P01 permissions must run as the site Administrator")
    if not {"erpnext", "led_planning"}.issubset(frappe.get_installed_apps()):
        frappe.throw("Install ERPNext and led_planning before P01")
    for (doctype, _, _, _), flags in matrix().items():
        if not frappe.db.exists("DocType", doctype):
            frappe.throw(f"Required DocType is missing: {doctype}")
        if "submit" in flags and not frappe.get_meta(doctype).is_submittable:
            frappe.throw(f"Required DocType is not submittable: {doctype}")


def _custom_rows():
    rows = frappe.get_all("Custom DocPerm", filters={"role": ["in", list(ROLES.values())]},
                          fields=["name", *PERM_FIELDS])
    result = {_key(row): row for row in rows}
    if len(result) != len(rows) or result.keys() - matrix().keys() - matrix(PROCUREMENT_TEXT).keys():
        frappe.throw("Unexpected or duplicate LED Custom DocPerm rows; review the existing site permissions")
    return result


def _native_effective_permissions(doctype):
    filters = {"parent": doctype}
    rows = frappe.get_all("Custom DocPerm", filters=filters, fields=PERM_FIELDS)
    if not rows:
        rows = frappe.get_all("DocPerm", filters=filters, fields=PERM_FIELDS)
    return sorted((_key(row), sorted(_grants(row))) for row in rows if row.role not in ROLES.values())


def _navigation_specs():
    for doctype, name, relative in NAVIGATION:
        source = json.loads((METADATA / relative).read_text(encoding="utf-8"))
        if not frappe.db.exists(doctype, name):
            frappe.throw(f"{doctype} {name} is missing; migrate the installed release first")
        yield doctype, name, sorted(row["role"] for row in source["roles"]), source


def _navigation_roles(doctype, name):
    return sorted(frappe.get_all("Has Role", filters={"parenttype": doctype, "parent": name,
                  "parentfield": "roles"}, pluck="role"))


def _verify_navigation_overrides():
    from frappe.core.doctype.custom_role.custom_role import get_custom_allowed_roles

    for doctype, name, expected, source in _navigation_specs():
        if doctype == "Page":
            if set(get_custom_allowed_roles("page", name)) - set(expected):
                frappe.throw(f"Custom Role grants additional access to {name}; review site override")
        else:
            workspace = frappe.get_doc(doctype, name)
            if not workspace.public or workspace.for_user or workspace.module != source["module"] or workspace.is_hidden:
                frappe.throw(f"Workspace {name} visibility differs from release metadata")
            if frappe.db.exists("DocType", "Custom Workspace") and frappe.db.exists(
                    "Custom Workspace", {"workspace": name}):
                frappe.throw(f"Workspace {name} has a site customization; review its visibility before applying P01")


def _apply_navigation():
    updated = 0
    for doctype, name, expected, _ in _navigation_specs():
        actual = _navigation_roles(doctype, name)
        if actual == expected:
            continue
        if set(actual) - set(expected) or len(set(actual)) != len(actual):
            frappe.throw(f"{doctype} {name} has unexpected or duplicate Role grants; review the site metadata")
        doc = frappe.get_doc(doctype, name)
        for role in sorted(set(expected) - set(actual)):
            child = doc.append("roles", {"role": role})
            child.db_insert()
        doc.clear_cache()
        updated += 1
    return updated


def create_missing_roles():
    """Create only absent P01 roles; the native lifecycle caller owns the transaction.

    Keep existing role settings, grants and user assignments unchanged. This
    small prerequisite is also safe before app installation/model sync, when
    the full P01 permission/navigation preflight cannot run yet.
    """
    created = 0
    for role in ROLES.values():
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert()
            created += 1
    return created


def apply():
    """Synchronize the approved rows. The P01 caller owns the DB transaction."""
    _admin_preflight()
    existing = _custom_rows()
    _verify_navigation_overrides()
    desired = matrix()
    baseline = {dt: _native_effective_permissions(dt) for dt, _, _, _ in desired}
    result = {"roles_created": create_missing_roles(), "permission_rows_changed": 0,
              "navigation_records_changed": 0}
    for role in ROLES.values():
        doc = frappe.db.get_value("Role", role, ["desk_access", "disabled"], as_dict=True)
        if doc.disabled or not doc.desk_access:
            frappe.throw(f"Role {role} is disabled or lacks Desk access; review the site setting")
    for key, desired_flags in desired.items():
        dt, role, level, _ = key
        row = existing.get(key)
        if row is None:
            name = add_permission(dt, role, level, next(flag for flag in rights if flag in desired_flags))
            row = frappe.get_doc("Custom DocPerm", name)
        elif _grants(row) == desired_flags:
            continue
        for flag in rights:
            if bool(row.get(flag)) != (flag in desired_flags):
                update_permission_property(dt, role, level, flag, int(flag in desired_flags), validate=False)
        result["permission_rows_changed"] += 1
    result["navigation_records_changed"] = _apply_navigation()
    for dt, original in baseline.items():
        if _native_effective_permissions(dt) != original:
            frappe.throw(f"P01 changed an unmanaged permission on {dt}; rollback required")
    return {**result, **verify()}


def verify():
    """Fail on drift in managed permissions; this function performs no writes."""
    _admin_preflight()
    _verify_navigation_overrides()
    for role in ROLES.values():
        doc = frappe.db.get_value("Role", role, ["desk_access", "disabled"], as_dict=True)
        if not doc or doc.disabled or not doc.desk_access:
            frappe.throw(f"Missing or disabled LED Role: {role}")
    actual = _custom_rows()
    desired = matrix()
    differences = [f"{dt} / {role}" for (dt, role, level, owner), flags in desired.items()
                   if (dt, role, level, owner) not in actual or _grants(actual[dt, role, level, owner]) != flags]
    if differences:
        frappe.throw("Missing or mismatched Custom DocPerm: " + ", ".join(differences))
    effective = get_valid_perms(roles=list(ROLES.values()))
    # The historical 120-row native matrix remains intact. Feature 003 adds
    # exactly three scoped, read-only LED grants on its new control DocType.
    control = {}
    if frappe.db.exists("DocType", "LED Operational Release"):
        control = {("LED Operational Release", role, 0, 0): {"read"}
                   for role in ("LED Production Planner", "LED Production Manager", "LED Auditor")}
    # Accepted Feature 01 metadata grants are outside the original P01 matrix.
    # Preserve their exact rights instead of treating them as drift/removing them.
    evaluation = {}
    if frappe.db.exists("DocType", "LED Forecast Evaluation"):
        evaluation = {
            ("LED Forecast Evaluation", "LED Demand Planner", 0, 0): {"read", "create"},
            ("LED Forecast Evaluation", "LED Production Planner", 0, 0): {"read"},
            ("LED Forecast Evaluation", "LED Production Manager", 0, 0): {"read"},
        }
    # Feature 005: metadata grants follow the DocTypes; the two native reads are
    # optional until an authorized site applies them.
    procurement = {}
    if frappe.db.exists("DocType", "LED Procurement Proposal"):
        # Frappe's role resolution lists level 0 only; price access is level 1.
        rows = procurement_rows()
        prices = {key: flags for key, flags in rows.items() if key[2]}
        found = {_key(row): _grants(row) for row in frappe.get_meta("LED Procurement Proposal").permissions if row.permlevel}
        if found != prices:
            frappe.throw("Price access to procurement proposals differs from the approved grants")
        procurement = {key: flags for key, flags in rows.items() if not key[2]}
        procurement.update({key: flags for key, flags in matrix(PROCUREMENT_TEXT).items() if key in actual})
    production = {key: flags for key, flags in production_rows().items() if frappe.db.exists("DocType", key[0])}
    cost = {key: flags for key, flags in cost_rows().items() if frappe.db.exists("DocType", key[0])}
    expected_effective = {**desired, **evaluation, **control, **procurement, **production, **cost}
    if len(effective) != len(expected_effective) or {_key(row): _grants(row) for row in effective} != expected_effective:
        frappe.throw("Effective LED DocPerm differs from the approved matrix/control read grants; review native and custom grants")
    for doctype, name, expected, _ in _navigation_specs():
        if _navigation_roles(doctype, name) != expected:
            frappe.throw(f"{doctype} {name} Role grants differ from the release")
    return {"roles": len(ROLES), "permission_rows": len(desired), "navigation_records": len(NAVIGATION),
            "operational_control_read_rows": len(control), "forecast_evaluation_rows": len(evaluation),
            "procurement_rows": len(procurement), "production_rows": len(production), "cost_rows": len(cost)}


def apply_procurement():
    """Add the approved Feature 005 native reads. Never called by migration.

    The caller owns the transaction and must be authorized for this site.
    """
    _admin_preflight()
    _custom_rows()
    changed = 0
    grants = [(doctype, role) for doctype, role, _, _ in matrix(PROCUREMENT_TEXT)] + list(PROCUREMENT_NATIVE)
    for doctype, role in grants:
        before = _native_effective_permissions(doctype)
        if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0, "if_owner": 0}):
            row = frappe.get_doc("Custom DocPerm", add_permission(doctype, role, 0, "read"))
            # Frappe also switches on default rights such as export; only Read is approved.
            for flag in _grants(row) - {"read"}:
                update_permission_property(doctype, role, 0, flag, 0, validate=False)
            changed += 1
        after = _native_effective_permissions(doctype)
        added = [row for row in after if row not in before]
        if [row for row in before if row not in after] or any(row[0][1] != role or row[1] != ["read"] for row in added):
            frappe.throw(f"Procurement grant changed an unmanaged permission on {doctype}; rollback required")
    return {"procurement_grants_added": changed, **verify()}
