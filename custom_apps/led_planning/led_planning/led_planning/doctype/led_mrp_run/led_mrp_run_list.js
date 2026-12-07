frappe.listview_settings["LED MRP Run"] = {
    add_fields: ["mode", "company", "as_of_date", "status", "is_invalid"],
    get_indicator(doc) {
        if (Number(doc.is_invalid)) return [__("Evidence invalidated"), "red", "is_invalid,=,1"];
        return [__(doc.status || "Unavailable"), doc.status === "Calculated" ? "green" : "orange",
            "status,=," + doc.status];
    },
};
