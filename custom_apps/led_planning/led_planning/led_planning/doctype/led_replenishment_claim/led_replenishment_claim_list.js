frappe.listview_settings["LED Replenishment Claim"] = {
    add_fields: ["item_code", "warehouse", "requirement_date", "state"],
    get_indicator(doc) {
        const colors = {Active: "green", Cancelled: "red", Superseded: "grey"};
        return [__(doc.state || "Unavailable"), colors[doc.state] || "grey", "state,=," + doc.state];
    },
};
