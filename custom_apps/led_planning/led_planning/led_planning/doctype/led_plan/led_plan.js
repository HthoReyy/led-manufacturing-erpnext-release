frappe.ui.form.on("LED Plan", {
    setup(frm) {
        ["material_warehouse", "wip_warehouse", "fg_warehouse"].forEach(field =>
            frm.set_query(field, () => ({filters: {company: frm.doc.company, is_group: 0}})));
        frm.set_query("item_code", "items", () => ({filters: {is_stock_item: 1, default_bom: ["is", "set"]}}));
    },
    refresh(frm) {
        if (!frm.is_new()) frm.add_custom_button(__("Open Planner"), () => frappe.set_route("led-planner", frm.doc.name)).addClass("btn-primary");
    },
    async before_cancel(frm) {
        // The drafts go with the plan, so say how many before it happens.
        const count = async (doctype, names) => names.length ? (await frappe.db.get_list(doctype, {filters: {name: ["in", names], docstatus: 0}, limit: 0})).length : 0;
        const names = (rows, field) => [...new Set(rows.map(row => row[field]).filter(Boolean))];
        const purchases = await count("Purchase Order", names(frm.doc.materials, "purchase_order")), works = await count("Work Order", names(frm.doc.lots, "work_order"));
        if (!purchases && !works) return;
        await new Promise(resolve => frappe.confirm(
            __("{0} draft Purchase Orders and {1} draft Work Orders of this plan will be deleted. Continue?", [purchases, works]), resolve, () => { frappe.validated = false; resolve(); }));
    },
});
