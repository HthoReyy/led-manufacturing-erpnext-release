"""Conservative MTS-only access boundary for a dedicated LED Production Planner.

A Planner with any User Permission (Company, Warehouse, Item, etc.) is denied:
aggregated get_all/SQL inventory calculations do not fully implement row-level
user-permission filtering. Do not weaken this until source lineage is audited.
"""
from contextlib import contextmanager

import frappe
from frappe.core.doctype.user_permission.user_permission import get_user_permissions

from led_planning.services.planning_reads import proven


def _release_reader(company=None):
    from led_planning.services.release_control import admitted_reader
    return admitted_reader(company)


def is_limited_planner():
    roles = set(frappe.get_roles())
    return 'LED Production Planner' in roles and 'System Manager' not in roles


def authorize_mts_request(company, inputs):
    if _release_reader(company):
        frappe.only_for(['System Manager', 'Manufacturing Manager', 'LED Production Manager', 'LED Production Planner'])
        frappe.has_permission('Company', ptype='read', doc=company, throw=True)
        if frappe.session.user != 'Administrator' and any(get_user_permissions(frappe.session.user).values()):
            frappe.throw('Operational validation requires complete authorized source scope.', frappe.PermissionError)
        return
    frappe.only_for(['System Manager', 'LED Production Planner'])
    if not is_limited_planner():
        return
    if not isinstance(company, str) or not company or not frappe.db.exists('Company', company):
        frappe.throw('A valid Company is required.', frappe.PermissionError)
    frappe.has_permission('Company', ptype='read', doc=company, throw=True)
    frappe.has_permission('LED MRP Run', ptype='create', throw=True)
    # A restricted user would see an incomplete aggregate because get_all and
    # direct SQL intentionally read ALL relevant obligations in the selected scope.
    if any(get_user_permissions(frappe.session.user).values()):
        frappe.throw('MTS Planner is not available to users with User Permission restrictions.', frappe.PermissionError)
    if not isinstance(inputs, dict):
        frappe.throw('MTS inputs must be an object.', frappe.PermissionError)


def require_source_read(doctype, name):
    if is_limited_planner() or _release_reader() or getattr(frappe.local, '_led_material_erpnext_scope', None):
        seen = proven()
        if seen is not None and (doctype, name) in seen:
            return
        if not name or not frappe.has_permission(doctype, ptype='read', doc=name):
            frappe.throw('A planning source document is not readable by this user.', frappe.PermissionError)
        if seen is not None:
            seen.add((doctype, name))


def ensure_mts_scope(company, warehouses, fg_warehouse, forecast):
    if not is_limited_planner():
        return
    if (not isinstance(warehouses, list) or not warehouses or len(warehouses) > 100
            or any(not isinstance(w, str) or not w for w in warehouses)
            or len(warehouses) != len(set(warehouses))
            or fg_warehouse not in warehouses):
        frappe.throw('A unique, explicit planning warehouse scope is required.', frappe.PermissionError)
    for warehouse in warehouses:
        frappe.has_permission('Warehouse', ptype='read', doc=warehouse, throw=True)
        wh = frappe.db.get_value('Warehouse', warehouse, ['company', 'is_group', 'disabled'], as_dict=True)
        if not wh or wh.company != company or wh.is_group or wh.disabled:
            frappe.throw('Each planning warehouse must be an enabled leaf of the selected Company.', frappe.PermissionError)
    if not isinstance(forecast, str) or not forecast:
        frappe.throw('An approved forecast version is required.', frappe.PermissionError)
    require_source_read('LED Forecast Version', forecast)
    forecast_company = frappe.db.get_value('LED Forecast Version', forecast, 'company')
    if forecast_company != company:
        frappe.throw('Forecast version must belong to the selected Company.', frappe.PermissionError)


@contextmanager
def mts_erpnext_scope(company, warehouses):
    """Temporary, server-only capability for MTS -> ordinary ERPNext snapshot.

    Direct non-MTS ERPNext planning stays System Manager-only. This context is
    removed in finally so a later call cannot inherit its authority.
    """
    if not is_limited_planner() and not _release_reader(company):
        yield
        return
    previous = getattr(frappe.local, '_led_mts_erpnext_scope', None)
    if previous is not None:
        frappe.throw('Nested MTS snapshot scope is not supported.', frappe.PermissionError)
    frappe.local._led_mts_erpnext_scope = (company, tuple(warehouses))
    try:
        yield
    finally:
        frappe.local._led_mts_erpnext_scope = previous


def authorize_erpnext_snapshot(company, inputs):
    """Require System Manager except for an exact MTS-scoped internal call."""
    material_scope = getattr(frappe.local, '_led_material_erpnext_scope', None)
    if not is_limited_planner() and not _release_reader(company) and not material_scope:
        frappe.only_for('System Manager')
        return
    expected = material_scope or getattr(frappe.local, '_led_mts_erpnext_scope', None)
    if (not expected or not isinstance(inputs, dict) or company != expected[0]
            or not isinstance(inputs.get('warehouses'), list)
            or tuple(inputs['warehouses']) != expected[1]):
        frappe.throw('Direct ERPNext inventory snapshot is restricted.', frappe.PermissionError)
    # Revalidate record-level scope after the internal handoff.
    for wh in inputs['warehouses']:
        frappe.has_permission('Warehouse', ptype='read', doc=wh, throw=True)
        if frappe.db.get_value('Warehouse', wh, 'company') != company:
            frappe.throw('Cross-company warehouse is not permitted.', frappe.PermissionError)


def authorize_material_plan(company, warehouses, forecast):
    if not _release_reader(company):
        frappe.only_for(['System Manager', 'LED Production Planner', 'LED Production Manager'])
    if frappe.session.user != 'Administrator' and any(get_user_permissions(frappe.session.user).values()):
        frappe.throw('Material Planning requires complete access to the planning scope.', frappe.PermissionError)
    frappe.has_permission('Company', ptype='read', doc=company, throw=True)
    frappe.has_permission('LED Forecast Version', ptype='read', doc=forecast, throw=True)
    for warehouse in warehouses:
        frappe.has_permission('Warehouse', ptype='read', doc=warehouse, throw=True)
        wh = frappe.db.get_value('Warehouse', warehouse, ['company', 'is_group', 'disabled'], as_dict=True)
        if not wh or wh.company != company or wh.is_group or wh.disabled:
            frappe.throw('Planning warehouses must be enabled leaves of the selected company.')


@contextmanager
def material_erpnext_scope(company, warehouses):
    """Allow a bounded aggregate read from the validated material plan adapter."""
    if frappe.session.user == 'Administrator':
        yield
        return
    previous = getattr(frappe.local, '_led_material_erpnext_scope', None)
    frappe.local._led_material_erpnext_scope = (company, tuple(warehouses))
    try:
        yield
    finally:
        frappe.local._led_material_erpnext_scope = previous
