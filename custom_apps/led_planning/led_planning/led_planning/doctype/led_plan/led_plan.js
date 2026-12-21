frappe.ui.form.on("LED Plan", {
    setup(frm) {
        ["material_warehouse", "wip_warehouse", "fg_warehouse"].forEach(field =>
            frm.set_query(field, () => ({filters: {company: frm.doc.company, is_group: 0}})));
        frm.set_query("item_code", "items", () => ({filters: {is_stock_item: 1, default_bom: ["is", "set"]}}));
    },
    refresh(frm) {
        if (!frm.is_new()) frm.add_custom_button(__("Open Planner"), () => frappe.set_route("led-planner", frm.doc.name)).addClass("btn-primary");
    },
});
