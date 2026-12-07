(() => {
    const panelClass = "led-claim-overview";
    const nativeFields = ["identity_key", "base_key", "demand_id", "recommendation_index",
        "native_doctype", "native_name", "source_run", "company", "action", "item_code",
        "warehouse", "requirement_date", "covered_qty", "state"];
    const display = value => value == null || value === "" ? __("Unavailable") : String(value);

    function renderClaim(frm) {
        const claim = frm.doc;
        const claimName = claim.name;
        frm.$wrapper.addClass("led-experience");
        frm.dashboard.parent.find(`.${panelClass}`).remove();
        for (const name of nativeFields) {
            frm.fields_dict[name]?.$wrapper?.addClass("led-claim-native-hidden");
        }

        const panel = $("<div class='led-planning-ui'>");
        frm.dashboard.add_section(panel, __("Replenishment obligation"), `custom ${panelClass}`);
        frm.dashboard.show();

        const info = $("<dl class='row mb-0'>").appendTo(panel);
        function fact(label, value) {
            const cell = $("<div class='col-6 col-lg-3 mb-2'>").appendTo(info);
            $("<dt class='text-muted small'>").text(__(label)).appendTo(cell);
            return $("<dd class='mb-0'>").text(display(value)).appendTo(cell);
        }
        fact("Claim state", __(claim.state || "Unavailable"));
        fact("Obligation type", __(claim.action || "Unavailable"));
        fact("Item", claim.item_code);
        fact("Required date", claim.requirement_date);
        fact("Company", claim.company);
        fact("Warehouse", claim.warehouse);
        fact("Covered quantity", claim.covered_qty);
        const stockUnit = fact("Stock UOM", null);

        const native = $("<section class='led-panel mt-2'>").appendTo(panel);
        $("<h4>").text(__("Native material request")).appendTo(native);
        const message = $("<p class='text-muted' aria-live='polite'>").appendTo(native);
        const status = $("<div>").appendTo(native);
        const details = $("<details>").appendTo(panel);
        $("<summary>").text(__("Planning lineage")).appendTo(details);
        const lineage = $("<div class='mt-2 pb-2'>").text(__("Loading authorized planning lineage…")).appendTo(details);

        if (!claim.company || frm.is_new()) {
            message.text(__("Native request status is unavailable."));
            lineage.text(__("Planning lineage is unavailable."));
            return;
        }
        message.text(__("Loading authorized native request status…"));
        frappe.call({method: "led_planning.adapters.planning_dashboard.get_view", type: "GET", silent: true,
            args: {section: "record_links", scope: JSON.stringify({company: claim.company, claim_id: claimName}),
                page: 1, page_size: 1}})
            .then(response => {
                if (frm.doc.name !== claimName || !panel[0].isConnected) return;
                const data = response.message;
                if (typeof data?.source_run === "string" && data.source_run) {
                    lineage.empty().append($("<button type='button' class='btn btn-default btn-sm'>")
                        .text(__("Open run {0}", [data.source_run]))
                        .on("click", () => frappe.set_route("Form", "LED MRP Run", data.source_run)));
                } else {
                    lineage.text(__("Planning lineage is unavailable."));
                }
                const request = data?.state === "ready" && data.rows?.find(entry =>
                    entry.doctype === "Material Request" && entry.name);
                if (!request) {
                    message.text(__("Native request status is unavailable."));
                    return;
                }
                stockUnit.text(display(request.uom));
                message.text(data.retrieved_at ? __("Current native status · checked {0}", [data.retrieved_at])
                    : __("Current native status"));
                $("<p>").text([request.request_type && __(request.request_type),
                    __(request.status || "Unavailable"), request.date].filter(Boolean).join(" · ")).appendTo(status);
                $("<button type='button' class='btn btn-default btn-sm'>")
                    .text(__("Open Material Request {0}", [request.name]))
                    .on("click", () => frappe.set_route("Form", "Material Request", request.name)).appendTo(status);
            })
            .catch(() => {
                if (frm.doc.name !== claimName || !panel[0].isConnected) return;
                message.text(__("Native request status could not be loaded. Refresh to try again."));
                lineage.text(__("Planning lineage is unavailable."));
            });
    }

    frappe.ui.form.on("LED Replenishment Claim", {refresh: renderClaim});
})();
