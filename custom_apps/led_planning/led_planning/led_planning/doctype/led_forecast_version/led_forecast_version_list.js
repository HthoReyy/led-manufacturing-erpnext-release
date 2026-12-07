frappe.listview_settings["LED Forecast Version"] = {
    add_fields: ["company", "forecast_origin", "status", "verification_status", "requested_from", "requested_to"],
    get_indicator(doc) {
        const colors = {Draft: "orange", Approved: "green", Superseded: "grey"};
        return [__(doc.status || "Unavailable"), colors[doc.status] || "grey", "status,=," + doc.status];
    },
    onload(list) {
        if (frappe.model.can_create("LED Forecast Version") &&
            ["Manufacturing Manager", "System Manager", "LED Demand Planner"].some(role => frappe.user.has_role(role))) {
            list.page.add_inner_button(__("Generate Forecast"), () => frappe.set_route("generate-forecast"));
        }
    },
};
