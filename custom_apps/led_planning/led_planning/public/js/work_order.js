// Opens the read-only cost explanation of this order. The server checks every right again.
frappe.ui.form.on("Work Order", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !["System Manager", "Manufacturing Manager", "LED Production Manager", "LED Auditor"].some(role => frappe.user.has_role(role))) return;
        frm.add_custom_button(__("Production Cost"), () => frappe.set_route("production-cost", frm.doc.name), __("View"));
    },
});
