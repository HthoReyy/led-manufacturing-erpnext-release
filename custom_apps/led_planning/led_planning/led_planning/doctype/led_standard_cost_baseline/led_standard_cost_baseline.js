// The content is frozen. This form shows it and lets a second person decide.
frappe.ui.form.on("LED Standard Cost Baseline", {
    async refresh(frm) {
        frm.disable_save();
        await frappe.require(["led_planning_ui", "led_production_ui"].map(name => `/assets/led_planning/js/${name}.js`));
        const ui = window.ledProductionUI, api = "led_planning.adapters.production_cost.", name = frm.doc.name;
        const run = (method, args = {}) => frappe.xcall(api + method, {name, modified: frm.doc.modified, ...args}).then(() => frm.reload_doc());
        if (frm.doc.state === "Draft") {
            if (ui.has("LED Production Manager", "Manufacturing Manager") && frm.doc.prepared_by !== frappe.session.user)
                frm.add_custom_button(__("Approve"), () => frappe.prompt([{fieldname: "note", fieldtype: "Small Text", label: __("Decision note")}],
                    ({note}) => run("approve_baseline", {note}), __("Approve this baseline? It cannot be changed afterwards."), __("Approve"))).addClass("btn-primary");
            frm.add_custom_button(__("Discard"), () => frappe.confirm(__("Discard this draft?"), () => run("discard_baseline")));
        }
        frm.set_intro(__("For analysis only. It does not change the valuation of stock in ERPNext."));
        const found = await frappe.xcall(api + "get_baseline", {name}, "GET");
        if (frm.doc.name !== name) return;
        const host = $("<div class='led-planning-ui'>").appendTo(frm.get_field("content_html").$wrapper.empty());
        const money = value => ui.qty(String(Number(Number(value).toFixed(2))));
        ui.node("h4", host, __("Materials of this BOM"));
        ui.table(host, ["Material", "For one unit#", "Price#", "Amount#", "Source"], found.direct.map(row => [row.item, ui.qty(row.qty, row.uom), money(row.rate), money(row.amount),
            row.bom || (row.price ? __("{0}, price from {1}", [[row.price.list, row.price.supplier].filter(Boolean).join(" · "), ui.day(row.price.valid_from)]) : __("rate stored in the BOM"))]));
        ui.node("h4", host, __("Operation work"));
        ui.table(host, ["Operation step", "For one unit#", "Hour rate#", "Amount#", "Source"], found.operations.map(op => [op.operation, ui.qty(op.minutes, __("min")), money(op.rate), money(op.amount), op.bom]));
        ui.node("h4", host, __("Division of the hour rate"));
        ui.table(host, ["Native cost component", "Direct labour#", "Machine#", "Overhead#", "Source"], Object.entries(found.split || {}).map(([label, rule]) => [label,
            (rule.labour || 0) + "%", (rule.machine || 0) + "%", (rule.overhead || 0) + "%", `${__(found.split_source)}: ${found.split_note}`]), "Not divided. The rate stays one combined figure.");
        ui.node("h4", host, __("General overhead, outside the total"));
        ui.notice(host, found.overhead ? `${money(found.overhead.rate)} · ${__(found.overhead.basis)} · ${__(found.overhead.source)}: ${found.overhead.note}` : __("No rule. The cost page shows “Not enough data”."));
        ui.node("p class='small text-muted'", host, __("BOM versions: {0}", [found.boms.map(bom => `${bom.name} (${ui.time(bom.modified)})`).join(", ")]));
    },
});
