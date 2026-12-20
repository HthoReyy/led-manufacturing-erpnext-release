from decimal import Decimal

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime

from led_planning.services.procurement_proposal import require_name
from led_planning.services.replenishment import _hash, _lock_obligation

DOCTYPE = "LED Supplier Order Rule"
EDITABLE = {"valid_upto", "disabled"}


class LEDSupplierOrderRule(Document):
    """Supplier minimum and packing, confirmed for one Company."""

    def load_from_db(self):
        require_name(self)
        return super().load_from_db()

    def validate(self):
        frappe.has_permission("Company", ptype="read", doc=self.company, throw=True)
        if self.is_new():
            self.recorded_by, self.recorded_at = frappe.session.user, now_datetime()
        else:
            self._keep_recorded_values()
        self._check_values()
        self._check_attachment()
        self._check_overlap()

    def _keep_recorded_values(self):
        before = self.get_doc_before_save()
        changed = [f.label for f in self.meta.fields if f.fieldname not in EDITABLE
                   and f.fieldtype not in ("Section Break", "Column Break") and self.has_value_changed(f.fieldname)]
        if before and changed:
            frappe.throw("Recorded supplier conditions cannot be edited. End this rule and record a new one.")

    def _check_values(self):
        minimum, packing = Decimal(str(self.minimum_qty or 0)), Decimal(str(self.packing_multiple or 0))
        if minimum < 0 or packing < 0 or not (minimum or packing):
            frappe.throw("Enter a minimum, a packing multiple or both. Leave an unconfirmed value at zero.")
        if self.valid_upto and getdate(self.valid_upto) < getdate(self.valid_from):
            frappe.throw("Valid to cannot be before Valid from.")
        if not (self.evidence_reference or "").strip():
            frappe.throw("Enter the reference of the supplier evidence.")
        stock_uom = frappe.db.get_value("Item", self.item_code, "stock_uom")
        if self.uom != stock_uom and not frappe.db.exists("UOM Conversion Detail",
                {"parent": self.item_code, "parenttype": "Item", "uom": self.uom}):
            frappe.throw("The Item has no conversion from this UOM to its Stock UOM.")

    def _check_attachment(self):
        if not self.attachment or not self.has_value_changed("attachment"):
            return
        candidates = frappe.get_all("File", filters={"file_url": self.attachment, "is_private": 1},
                                    fields=["name", "owner", "attached_to_doctype", "attached_to_name"])
        for file in candidates:
            if file.attached_to_doctype == self.doctype and file.attached_to_name == self.name:
                return
            staged_for_rule = (file.attached_to_doctype == self.doctype and self.get("__temporary_name")
                               and file.attached_to_name == self.get("__temporary_name"))
            if self.is_new() and file.owner == frappe.session.user and (staged_for_rule or not file.attached_to_name):
                self.flags.evidence_file = file.name
                return
        frappe.throw("Upload the evidence to this rule as a private file.", frappe.PermissionError)

    def after_insert(self):
        if self.flags.evidence_file:
            frappe.db.set_value("File", self.flags.evidence_file, {
                "attached_to_doctype": self.doctype, "attached_to_name": self.name, "attached_to_field": "attachment",
            })

    def _check_overlap(self):
        if self.disabled:
            return
        scope = {field: self.get(field) for field in ("company", "supplier", "item_code", "uom")}
        _lock_obligation(_hash({"kind": "supplier-order-rule-v1", **scope}))
        rows = frappe.db.sql("""SELECT name, valid_from, valid_upto FROM `tabLED Supplier Order Rule`
            WHERE company=%(company)s AND supplier=%(supplier)s AND item_code=%(item_code)s AND uom=%(uom)s
            AND disabled=0 AND name!=%(name)s FOR UPDATE""", {**scope, "name": self.name or ""}, as_dict=True)
        start, end = getdate(self.valid_from), getdate(self.valid_upto or "9999-12-31")
        for row in rows:
            if row.valid_from <= end and start <= (row.valid_upto or getdate("9999-12-31")):
                frappe.throw("Another active rule of this Company covers the same supplier, Item, UOM and period. End it first.")

    def on_trash(self):
        frappe.throw("Supplier conditions are decision evidence. Disable the rule instead.", frappe.PermissionError)


def has_permission(doc, ptype="read", user=None, **kwargs):
    return bool(not doc.get("company") or frappe.has_permission("Company", "read", doc=doc.company, user=user))


def evidence_file_permission(doc, ptype="read", user=None, **kwargs):
    """Evidence follows its rule after upload, including after the uploader's access changes."""
    if doc.get("attached_to_doctype") != DOCTYPE:
        return True
    if not doc.get("is_private"):
        return False
    rule = doc.get("attached_to_name")
    if rule and frappe.db.exists(DOCTYPE, rule):
        right = "write" if ptype in ("create", "write", "delete") else "read"
        return ptype != "share" and frappe.has_permission(DOCTYPE, right, doc=rule, user=user)
    return ptype == "create" and bool(doc.get("owner") == (user or frappe.session.user))


class SupplierRuleEvidenceFile:
    """Use the linked rule on Frappe's direct private-file download path."""

    def is_downloadable(self):
        if self.attached_to_doctype == DOCTYPE:
            return evidence_file_permission(self, "read")
        return super().is_downloadable()


def validate_evidence_file(doc, method=None):
    previous = doc.get_doc_before_save()
    if previous and previous.attached_to_doctype == DOCTYPE and any(
            doc.get(field) != previous.get(field) for field in ("attached_to_doctype", "attached_to_name", "file_url", "is_private")):
        frappe.throw("Supplier evidence must remain private and attached to its rule.", frappe.PermissionError)
    if doc.attached_to_doctype == DOCTYPE and not doc.is_private:
        frappe.throw("Supplier evidence must be uploaded privately.", frappe.PermissionError)


def prohibit_evidence_share(doc, method=None):
    if doc.share_doctype == DOCTYPE or (doc.share_doctype == "File" and frappe.db.get_value(
            "File", doc.share_name, "attached_to_doctype") == DOCTYPE):
        frappe.throw("Supplier evidence uses the rule's Company permissions.", frappe.PermissionError)
