frappe.ui.form.on("LED Production Scenario", {
    refresh(frm) {
        frm.remove_custom_button(__("Calculate non-posting scenario"));
        frm.remove_custom_button(__("Production Control"));
        frm.set_intro(__(
            "Historical overlay only. Shortage and lateness metrics are unsupported for operational decisions. New coarse scenario calculations are unavailable. Use Production Control for supported capacity comparisons."
        ), "orange");

        // Read/display the original evidence without parsing or replacing its values.
        if (!frm.is_new()) {
            ["input_json", "baseline_json", "result_json"].forEach(field => {
                frm.set_df_property(field, "read_only", 1);
            });
        }
        // Native boot page_info is the current user's allowed Page registry.
        // The receiving Page and backend retain their independent permission checks.
        if (frappe.boot?.page_info?.["production-control"]) {
            frm.add_custom_button(__("Production Control"), () => {
                frappe.set_route("production-control");
            });
        }
    }
});
