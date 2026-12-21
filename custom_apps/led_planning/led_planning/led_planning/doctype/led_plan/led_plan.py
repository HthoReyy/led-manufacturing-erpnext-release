import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, flt, getdate


class LEDPlan(Document):
    def validate(self):
        self.validate_dates()
        items = [row.item_code for row in self.items]
        if len(items) != len(set(items)):
            frappe.throw(_("Each product appears once in a plan."))
        for field in ("material_warehouse", "wip_warehouse", "fg_warehouse"):
            if frappe.get_cached_value("Warehouse", self.get(field), "company") != self.company:
                frappe.throw(_("The warehouse {0} belongs to another company.").format(self.get(field)))

    def validate_dates(self):
        if getdate(self.from_date) <= getdate(self.plan_date):
            frappe.throw(_("The sales period starts after the planning date."))
        if not 0 <= date_diff(self.to_date, self.from_date) <= 365:
            frappe.throw(_("The sales period has 1 to 366 days."))
        if date_diff(self.to_date, self.plan_date) > 550:
            frappe.throw(_("The sales period ends more than 18 months after the planning date."))

    def before_submit(self):
        """Approval. The saved numbers must be complete and must not compete with another approved plan."""
        if not self.calculated_on or not self.days:
            frappe.throw(_("Calculate the plan before approval."))
        other = frappe.db.get_value("LED Plan", {"company": self.company, "docstatus": 1, "closed": 0, "name": ["!=", self.name],
                                                 "from_date": ["<=", self.to_date], "to_date": [">=", self.from_date]})
        if other:
            frappe.throw(_("Plan {0} is already approved for these days. Close or cancel it first.").format(other))
        missing = [row.item_code for row in self.materials if flt(row.net_qty) and not row.supplier]
        if missing:
            frappe.throw(_("No supplier for: {0}").format(", ".join(sorted(set(missing)))))

    def before_cancel(self):
        for table, field, doctype in ((self.materials, "purchase_order", "Purchase Order"), (self.lots, "work_order", "Work Order")):
            live = {row.get(field) for row in table if row.get(field) and frappe.db.get_value(doctype, row.get(field), "docstatus") == 1}
            if live:
                frappe.throw(_("Cancel the submitted {0} first: {1}").format(_(doctype), ", ".join(sorted(live)[:5])))
        # The links are records of this plan, not a reason to block its cancellation.
        self.flags.ignore_links = True
