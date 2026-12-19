"""Desk generation uses only certified ERPNext observations."""
import frappe

from led_planning.services import forecast_version


@frappe.whitelist(methods=["POST"])
def preview(company, items, from_date=None, to_date=None, method=None, settings=None, optional_evaluation=None,
            forecast_month=None, selection_mode="manual"):
    return forecast_version.preview(company, items, from_date, to_date, method, settings, optional_evaluation,
                                    forecast_month=forecast_month, selection_mode=selection_mode)


@frappe.whitelist(methods=["GET"])
def history_summary(company, items):
    return forecast_version.history_summary(company, items)


@frappe.whitelist(methods=["POST"])
def save(preview_token, explicit_new_version=False):
    # A new review token is the only way to request a distinct Version.
    return forecast_version.save(preview_token)


@frappe.whitelist()
def planning_defaults(company):
    frappe.has_permission('Company',doc=company,throw=True)
    rows=frappe.get_list('Warehouse',filters={'company':company,'is_group':0,'disabled':0},fields=['name','warehouse_name'])
    roles=('Stores','Semi Finished Goods','Work In Progress','Finished Goods')
    return {'warehouses':[r.name for r in rows if r.warehouse_name in roles],
            'fg_warehouse':next((r.name for r in rows if r.warehouse_name=='Finished Goods'),None)}
