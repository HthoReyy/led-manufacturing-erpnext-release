// ERPNext's own "Create > Work Order" button sends the whole Production Plan, so it needs Write on the plan.
// The approved roles give Write to the Planner and the creation of Work Orders to the Manager. For a user without
// Write, the same native method runs on the stored plan. The server still checks Read on the plan and Create on Work Order.
frappe.ui.form.on("Production Plan", {
    refresh(frm) {
        const label = __("Work Order / Subcontract PO"), group = __("Create");
        if (frm.doc.docstatus !== 1 || frm.has_perm("write") || !frappe.model.can_create("Work Order")) return;
        if (!frm.custom_buttons?.[label]) return;  // ERPNext offers it only while something is left to order.
        frm.remove_custom_button(label, group);
        frm.add_custom_button(label, () => frappe.call({
            method: "run_doc_method", type: "POST", freeze: true,
            args: {dt: frm.doctype, dn: frm.doc.name, method: "make_work_order"},
        }).then(() => frm.reload_doc()), group);
    },
});
