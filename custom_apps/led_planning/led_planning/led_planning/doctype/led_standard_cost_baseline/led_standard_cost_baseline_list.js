frappe.listview_settings["LED Standard Cost Baseline"] = {
    hide_name_column: false,
    get_indicator: doc => [__(doc.state), {Draft: "orange", Approved: "green"}[doc.state] || "gray", "state,=," + doc.state],
    onload(list) {
        if (!["LED Master Data Manager", "Manufacturing Manager"].some(role => frappe.user.has_role(role))) return;
        list.page.add_inner_button(__("Prepare Baseline"), () => start(list));
    },
};

/** Step 1 chooses the BOM. Step 2 asks for the rules that ERPNext does not hold. Both may stay empty. */
function start(list) {
    const api = "led_planning.adapters.production_cost.";
    frappe.prompt([
        {fieldname: "company", fieldtype: "Link", options: "Company", label: __("Company"), reqd: 1, default: frappe.defaults.get_default("company")},
        {fieldname: "item", fieldtype: "Link", options: "Item", label: __("Product"), reqd: 1},
        {fieldname: "bom", fieldtype: "Link", options: "BOM", label: __("BOM"), description: __("Leave empty for the default BOM"), get_query: () => ({filters: {docstatus: 1, is_active: 1}})},
    ], async first => {
        const found = await frappe.xcall(api + "get_components", {...first, bom: first.bom || undefined}, "GET");
        const source = {fieldtype: "Select", options: [{value: "", label: ""}, {value: "Document", label: __("Document")}, {value: "Assumption", label: __("Assumption")}]};
        const dialog = new frappe.ui.Dialog({title: __("Prepare a baseline from {0}", [found.bom]), size: "large", fields: [
            {fieldname: "lot_size", fieldtype: "Float", label: __("Lot size"), reqd: 1, default: found.lot},
            {fieldname: "valid_from", fieldtype: "Date", label: __("Valid from"), reqd: 1, default: frappe.datetime.get_today()},
            {fieldname: "note", fieldtype: "Small Text", label: __("Purpose")},
            {fieldtype: "Section Break", label: __("Division of the hour rate"), description: __("Optional. Leave empty when no source divides the rate.")},
            ...found.components.flatMap((part, index) => [
                {fieldtype: "HTML", options: `<b>${frappe.utils.escape_html(part.name)}</b>`},
                {fieldname: `labour_${index}`, fieldtype: "Percent", label: __("Direct labour")}, {fieldname: `machine_${index}`, fieldtype: "Percent", label: __("Machine time and depreciation")},
                {fieldname: `overhead_${index}`, fieldtype: "Percent", label: __("Overhead")}]),
            {fieldname: "split_source", label: __("Source"), ...source}, {fieldname: "split_note", fieldtype: "Small Text", label: __("Name the document or explain the assumption")},
            {fieldtype: "Section Break", label: __("General overhead, outside the total"), description: __("Optional. ERPNext does not post this amount.")},
            {fieldname: "basis", fieldtype: "Select", label: __("Basis"), options: [{value: "", label: ""}, {value: "Per operation hour", label: __("Per operation hour")}, {value: "Per good unit", label: __("Per good unit")}]},
            {fieldname: "rate", fieldtype: "Float", label: __("Amount")}, {fieldname: "overhead_source", label: __("Source"), ...source},
            {fieldname: "overhead_note", fieldtype: "Small Text", label: __("Name the document or explain the assumption")},
        ], primary_action_label: __("Save as Draft"), primary_action: async values => {
            const split = {};
            found.components.forEach((part, index) => {
                const rule = {labour: values[`labour_${index}`] || 0, machine: values[`machine_${index}`] || 0, overhead: values[`overhead_${index}`] || 0};
                if (rule.labour || rule.machine || rule.overhead) split[part.name] = rule;
            });
            const overhead = values.basis ? {basis: values.basis, rate: values.rate, source: values.overhead_source, note: values.overhead_note} : null;
            const name = await frappe.xcall(api + "prepare_baseline", {company: first.company, item: first.item, bom: found.bom, lot_size: values.lot_size, valid_from: values.valid_from,
                note: values.note, split: JSON.stringify(split), split_source: values.split_source, split_note: values.split_note, overhead: overhead && JSON.stringify(overhead)});
            dialog.hide();
            frappe.set_route("Form", "LED Standard Cost Baseline", name);
        }});
        dialog.show();
    }, __("Prepare Baseline"), __("Continue"));
}
