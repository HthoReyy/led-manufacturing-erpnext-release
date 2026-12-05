// Feature 01: one idempotent review panel, without changing stored forecast or permissions.
(() => {
    const sectionClass = "feature01-forecast-detail";
    const hiddenClass = "feature01-forecast-native-hidden";
    const nativeFields = ["company", "forecast_origin", "planning_horizon", "method", "variant",
        "data_source", "model_config_reference", "reconciliation_json", "calibration_json",
        "verification_status", "status", "forecast_json", "requested_from", "requested_to", "dataset",
        "provenance_json", "legacy_seal", "approved_by", "approved_at", "fallback_ack_by",
        "fallback_ack_at", "preview_id"];
    const methodNames = {seasonal_naive: "Seasonal Naive", weekday_mean: "Weekday Mean",
        ols: "OLS", wls: "WLS", ppc_wls: "PPC-WLS"};
    const methodLabel = value => value ? __(methodNames[value] || String(value)) : __("Unavailable");
    const display = value => value == null || value === "" ? __("Unavailable") : String(value);
    const quantity = value => Number.isFinite(value) ? value.toLocaleString(undefined, {maximumFractionDigits: 6}) : __("Unavailable");
    function nativeVisibility(frm, hidden) {
        for (const name of nativeFields) {
            const field = frm.fields_dict[name];
            // Only affect the presentation of existing read-only native controls.
            // Never unhide related_evaluation or modify metadata / field permissions.
            if (field && field.df.read_only && field.$wrapper) {
                field.$wrapper.toggleClass(hiddenClass, hidden);
            }
        }
    }
    function heading(parent, text) {
        return $("<h5 class='mt-3 mb-2'>").text(__(text)).appendTo(parent);
    }
    function facts(parent, entries) {
        const grid = $("<div class='row'>").appendTo(parent);
        for (const [label, value] of entries) {
            const cell = $("<div class='col-sm-6 col-lg-4 mb-3'>").appendTo(grid);
            $("<div class='text-muted small'>").text(__(label)).appendTo(cell);
            $("<div class='font-weight-bold'>").text(display(value)).appendTo(cell);
        }
    }
    function table(parent, labels) {
        const scroll = $("<div class='table-responsive'>").appendTo(parent);
        const t = $("<table class='table table-sm'>").appendTo(scroll);
        const head = $("<tr>").appendTo($("<thead>").appendTo(t));
        for (const label of labels) $("<th scope='col'>").text(__(label)).appendTo(head);
        return $("<tbody>").appendTo(t);
    }
    function addRow(body, values) {
        const row = $("<tr>").appendTo(body);
        for (const value of values) $("<td>").text(display(value)).appendTo(row);
    }
    const total = rows => rows.reduce((sum, row) => sum + Number(row.forecast_qty), 0);
    function inRequested(row, p) {
        return p && p.from && p.to && row.forecast_date >= p.from && row.forecast_date <= p.to;
    }
    function dailyDetails(parent, item, rows, p, uom, state) {
        const details = $("<details class='mb-3'>").appendTo(parent);
        $("<summary>").text(`${item} · ${rows.length} ${__("daily rows")} · ${uom}`).appendTo(details);
        $("<p class='text-muted small mt-2'>").text(__("Chart and daily table cover the full forecast period, including any days before the requested start.")).appendTo(details);
        const chart = $("<div class='mt-2'>").appendTo(details);
        // Draw only after the element becomes visible; avoid charts in collapsed sections.
        if (frappe.Chart && typeof IntersectionObserver !== "undefined") {
            chart.css("min-height", "210px");
            const observer = new IntersectionObserver(entries => {
                if (!entries.some(entry => entry.isIntersecting) || !chart[0].isConnected) return;
                observer.disconnect();
                try {
                    const instance = new frappe.Chart(chart[0], {type: "line", height: 210,
                        data: {labels: rows.map(row => row.forecast_date), datasets: [
                            {name: uom, values: rows.map(row => Number(row.forecast_qty))}
                        ]}});
                    state.charts.push(instance);
                } catch (error) {
                    chart.empty().text(__("Chart unavailable; daily quantities remain in the table."));
                }
            });
            state.observers.push(observer);
            observer.observe(chart[0]);
        }
        const body = table(details, ["Forecast Date", "Quantity", "Effective Method", "Behavior", "Period"]);
        const nav = $("<div class='d-flex align-items-center mb-2'>").appendTo(details);
        const prev = $("<button type='button' class='btn btn-default btn-sm mr-2'>").text(__("Previous")).appendTo(nav);
        const next = $("<button type='button' class='btn btn-default btn-sm mr-2'>").text(__("Next")).appendTo(nav);
        const status = $("<span class='text-muted small'>").appendTo(nav);
        const size = 28;
        let page = 0;
        function renderPage() {
            body.empty();
            const start = page * size;
            for (const row of rows.slice(start, start + size)) {
                const period = p?.from && p?.to ? (inRequested(row, p) ? __("Requested period") : __("Before requested period")) : __("Unavailable");
                addRow(body, [row.forecast_date, row.forecast_qty, methodLabel(row.method),
                    row.fallback_reason || row.phase || __("Unavailable"), period]);
            }
            prev.prop("disabled", page === 0);
            next.prop("disabled", start + size >= rows.length);
            status.text(__("Rows {0}–{1} of {2}", [start + 1, Math.min(start + size, rows.length), rows.length]));
        }
        prev.on("click", () => { if (page > 0) { page--; renderPage(); } });
        next.on("click", () => { if ((page + 1) * size < rows.length) { page++; renderPage(); } });
        renderPage();
    }
    frappe.ui.form.on("LED Forecast Version", {
        refresh(frm) {
            // Frappe reset removes .custom, not the old app-specific class.
            const old = frm.__feature01Review;
            if (old) {
                for (const observer of old.observers) observer.disconnect();
                for (const chart of old.charts) {
                    if (typeof chart.destroy === "function") { try { chart.destroy(); } catch (_) {} }
                }
            }
            frm.dashboard.parent.find(`.${sectionClass}`).remove();
            nativeVisibility(frm, false);
            const state = {observers: [], charts: []};
            frm.__feature01Review = state;
            if (frm.is_new()) frm.disable_save();
            frm.add_custom_button(__("Generate Forecast"), () => frappe.set_route("generate-forecast"));
            if (frm.is_new()) return;
            let p, rows;
            try {
                p = JSON.parse(frm.doc.provenance_json || "null");
                rows = JSON.parse(frm.doc.forecast_json || "[]");
                if (!Array.isArray(rows) || !rows.length || rows.some(r => !r || !r.item_code || !r.forecast_date || r.forecast_qty == null || !Number.isFinite(Number(r.forecast_qty)))) throw new Error("Invalid rows");
            } catch (_) {
                frm.dashboard.add_section($("<p>").text(__("Forecast details unavailable. Review the stored record before approval.")), __("Forecast overview"), `custom ${sectionClass}`);
                frm.dashboard.show();
                return;
            }
            const panel = $("<div class='feature01-review-panel'>");
            frm.dashboard.add_section(panel, __("Forecast overview"), `custom ${sectionClass}`);
            frm.dashboard.show();
            $("<style>").text(`.${hiddenClass}{display:none!important;}`).appendTo(panel);
            nativeVisibility(frm, true);
            const nativeButton = $("<button type='button' class='btn btn-default btn-sm mb-3'>").text(__("Show native record fields")).appendTo(panel);
            let showNative = false;
            nativeButton.on("click", () => {
                showNative = !showNative;
                nativeVisibility(frm, !showNative);
                nativeButton.text(showNative ? __("Hide native record fields") : __("Show native record fields"));
            });
            const name = frm.doc.name;
            const modified = frm.doc.modified;
            const dates = rows.map(r => r.forecast_date).sort();
            const items = [...new Set(rows.map(r => r.item_code))];
            const fallbackRows = rows.filter(r => r.fallback_reason).length;
            const extensions = rows.filter(r => r.phase === "recursive_extension" || r.projection_kind === "recursive_weekday_mean").length;
            $("<p class='text-muted'>").text(p ? __("Synthetic ordered demand for planning; not revenue or actual customer sales. Future measured accuracy is unavailable.") : __("Legacy version. Dataset and new provenance are unavailable.")).appendTo(panel);
            heading(panel, "General Information");
            facts(panel, [["Company", frm.doc.company], ["Status", frm.doc.status],
                ["Forecast Method (requested)", methodLabel(frm.doc.method)], ["Forecast Origin", frm.doc.forecast_origin],
                ["Planning Horizon (days)", frm.doc.planning_horizon], ["Variant", frm.doc.variant],
                ["Requested From", p?.from], ["Requested To", p?.to], ["Full Coverage (stored rows)", `${dates[0]} – ${dates[dates.length - 1]}`],
                ["Verification Status", frm.doc.verification_status]]);
            heading(panel, "Forecast Summary");
            facts(panel, [["Items", items.length], ["Daily Rows", rows.length], ["Fallback", p ? (p.fallback ? __("Present; review before approval") : __("Not flagged")) : null]]);
            const summary = table(panel, ["Item", "Stock UOM", "Requested Quantity", "Full Coverage Quantity", "Daily Rows"]);
            for (const item of items) {
                const daily = rows.filter(row => row.item_code === item);
                const uom = p?.stock_uom_by_item?.[item] || __("UOM unavailable");
                addRow(summary, [item, uom, p?.from && p?.to ? quantity(total(daily.filter(row => inRequested(row, p)))) : null, quantity(total(daily)), daily.length]);
            }
            heading(panel, "Approval Information");
            facts(panel, [["Approved By", frm.doc.approved_by], ["Approved At", frm.doc.approved_at], ["Fallback Acknowledged By", frm.doc.fallback_ack_by], ["Fallback Acknowledged At", frm.doc.fallback_ack_at]]);
            if (frm.doc.status === "Draft" && p && ["Manufacturing Manager", "System Manager"].some(role => frappe.user.has_role(role))) {
                frm.add_custom_button(__("Approve"), () => {
                    const message = p.fallback ? __("Approve and acknowledge the displayed forecast fallback?") : __("Approve this Forecast Version?");
                    frappe.confirm(message, async () => {
                        // Preserve the reviewed record identity even if navigation occurs.
                        if (frm.doc.name !== name || frm.doc.modified !== modified) return;
                        await frappe.xcall("led_planning.adapters.forecast_version.approve", {
                            version_name: name, expected_modified: modified, fallback_acknowledged: Boolean(p.fallback)
                        });
                        if (frm.doc.name === name) await frm.reload_doc();
                    });
                });
            }
            heading(panel, "Daily Forecast Details");
            for (const item of items) {
                const daily = rows.filter(row => row.item_code === item).sort((a, b) => a.forecast_date.localeCompare(b.forecast_date));
                dailyDetails(panel, item, daily, p, p?.stock_uom_by_item?.[item] || __("UOM unavailable"), state);
            }
            const methodology = $("<details class='mb-3'>").appendTo(panel);
            $("<summary>").text(__("Forecast Parameters & Methodology")).appendTo(methodology);
            const settings = p?.settings || {};
            facts(methodology, [["PPC Width (δ)", settings.delta], ["Review Period (days)", settings.review_days], ["Lead Time (days)", settings.lead_days], ["Rows with fallback reason", p ? fallbackRows : null], ["Rows marked recursive extension", p ? extensions : null], ["Model Configuration Reference", frm.doc.model_config_reference]]);
            const reasons = [...new Set(rows.map(row => row.fallback_reason).filter(Boolean))];
            for (const reason of reasons) $("<p class='text-muted small'>").text(reason).appendTo(methodology);
            const source = $("<details class='mb-3'>").appendTo(panel);
            $("<summary>").text(__("Data Source & Provenance")).appendTo(source);
            facts(source, [["Data Source", frm.doc.data_source], ["Dataset", p ? frm.doc.dataset : null]]);
            if (p) {
                // Only the existing permission-checked API may resolve optional Evaluation identity.
                frappe.xcall("led_planning.adapters.forecast_version.evaluation_reference", {name}, "GET")
                    .then(evaluation => {
                        if (evaluation && frm.doc.name === name && frm.doc.modified === modified && frm.__feature01Review === state && panel[0].isConnected) {
                            $("<button type='button' class='btn btn-default btn-sm'>").text(__("Historical Evaluation"))
                                .on("click", () => frappe.set_route("forecast-evaluation", evaluation)).appendTo(source);
                        }
                    }).catch(() => {});
            }
        }
    });
})();
