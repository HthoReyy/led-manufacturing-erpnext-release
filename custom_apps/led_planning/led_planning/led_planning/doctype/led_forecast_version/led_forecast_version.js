(() => {
    const sectionClass = "feature01-forecast-detail";
    const hiddenClass = "feature01-forecast-native-hidden";
    const asset = "/assets/led_planning/js/led_planning_ui.js";
    const nativeFields = ["company", "forecast_origin", "planning_horizon", "method", "variant",
        "data_source", "model_config_reference", "reconciliation_json", "calibration_json",
        "verification_status", "status", "forecast_json", "requested_from", "requested_to", "dataset",
        "provenance_json", "legacy_seal", "approved_by", "approved_at", "fallback_ack_by",
        "fallback_ack_at", "preview_id"];
    const methodNames = {seasonal_naive: "Seasonal Naive", weekday_mean: "Weekday Mean",
        ols: "OLS", wls: "WLS", ppc_wls: "PPC-WLS"};
    const methodLabel = value => value ? __(methodNames[value] || String(value)) : __("Unavailable");
    const display = value => value == null || value === "" ? __("Unavailable") : String(value);
    const quantity = value => Number.isFinite(value) ? value.toLocaleString(undefined, {maximumFractionDigits: 2}) : __("Unavailable");
    const behaviorNames = {direct: "Direct", reconciled: "Reconciled", native_reconciliation: "Reconciled",
        recursive_extension: "Continued with Weekday Mean", fallback: "Used a baseline"};
    const total = rows => rows.reduce((sum, row) => sum + Number(row.forecast_qty), 0);
    const hasRole = roles => frappe.session.user === "Administrator" || roles.some(role => frappe.user.has_role(role));
    function periodDays(first, last) {
        if (!first || !last) return null;
        const days = (Date.parse(last) - Date.parse(first)) / 86400000 + 1;
        return Number.isInteger(days) && days > 0 ? days : null;
    }

    const inRequested = (row, p) => Boolean(p?.from && p?.to && row.forecast_date >= p.from && row.forecast_date <= p.to);

    function nativeVisibility(frm) {
        for (const name of nativeFields) {
            const field = frm.fields_dict[name];
            if (field?.df.read_only && field.$wrapper) field.$wrapper.addClass(hiddenClass);
        }
    }

    function heading(parent, text) {
        return $("<h4 class='mt-3 mb-2'>").text(__(text)).appendTo(parent);
    }

    function facts(parent, entries) {
        const grid = $("<dl class='row mb-0'>").appendTo(parent);
        for (const [label, value] of entries) {
            const cell = $("<div class='col-6 col-lg-3 mb-2'>").appendTo(grid);
            $("<dt class='text-muted small'>").text(__(label)).appendTo(cell);
            $("<dd class='mb-0'>").text(display(value)).appendTo(cell);
        }
    }

    function table(parent, labels) {
        const scroll = $("<div class='led-table-scroll'>").appendTo(parent);
        const grid = $("<table class='table table-sm led-table'>").appendTo(scroll);
        const head = $("<tr>").appendTo($("<thead>").appendTo(grid));
        for (const label of labels) $("<th scope='col'>").text(__(label)).appendTo(head);
        return $("<tbody>").appendTo(grid);
    }

    function row(body, values) {
        const tr = $("<tr>").appendTo(body);
        for (const value of values) $("<td>").text(display(value)).appendTo(tr);
    }

    function section(panel, label) {
        const details = $("<details class='mb-3'>").appendTo(panel);
        $("<summary>").text(__(label)).appendTo(details);
        return details;
    }

    function forecastDetail(panel, byItem, p, state) {
        heading(panel, "Daily forecast");
        const selectId = "led-forecast-version-item";
        const toolbar = $("<div class='led-toolbar'>").appendTo(panel);
        $("<label>").attr("for", selectId).text(__("Item")).appendTo(toolbar);
        const select = $("<select class='form-control input-sm'>").attr("id", selectId).appendTo(toolbar);
        for (const item of byItem.keys()) $("<option>").val(item).text(item).appendTo(select);
        const chart = $("<div class='mb-2'>").appendTo(panel);
        const grid = $("<div>").appendTo(panel);
        const nav = $("<div class='led-toolbar'>").appendTo(panel);
        const prev = $("<button type='button' class='btn btn-default btn-sm'>").text(__("Previous")).appendTo(nav);
        const next = $("<button type='button' class='btn btn-default btn-sm'>").text(__("Next")).appendTo(nav);
        const range = $("<span class='text-muted small' aria-live='polite'>").appendTo(nav);
        let page = 0;
        const pageSize = 28;
        const current = () => byItem.get(select.val());
        const unit = () => p?.stock_uom_by_item?.[select.val()] || __("UOM unavailable");

        state.disposeChart = () => {
            try { state.chart?.destroy?.(); } catch (_) {}
            state.chart = null;
            chart.empty();
        };
        state.drawChart = () => {
            if (state.chart || !chart[0].isConnected || !chart.is(":visible")) return;
            const daily = current();
            if (!frappe.Chart || !daily?.length) return;
            chart.empty();
            $("<div class='text-muted small'>").text(
                __("Full coverage · {0} to {1} · {2}", [daily[0].forecast_date, daily.at(-1).forecast_date, unit()])
            ).appendTo(chart);
            const host = $("<div>").attr("aria-label", __("Daily forecast for {0} ({1})", [select.val(), unit()])).appendTo(chart);
            try {
                state.chart = new frappe.Chart(host[0], {type: "line", height: 200,
                    axisOptions: {xIsSeries: 1, numberFormatter: value => quantity(Number(value))},
                    tooltipOptions: {formatTooltipY: value => quantity(Number(value))},
                    data: {labels: daily.map(entry => entry.forecast_date), datasets: [
                        {name: __("Forecast"), values: daily.map(entry => Number(entry.forecast_qty))}
                    ]}});
            } catch (_) {
                host.text(__("Chart unavailable. Daily quantities remain in the table."));
            }
        };
        function renderRows() {
            const daily = current();
            const start = page * pageSize;
            const body = table(grid.empty(), ["Forecast date", "Quantity", "Stock UOM", "Effective method", "Behavior", "Period"]);
            for (const entry of daily.slice(start, start + pageSize)) {
                const period = p?.from && p?.to ? (inRequested(entry, p) ? __("Requested period") : __("Outside requested period")) : null;
                row(body, [entry.forecast_date, quantity(Number(entry.forecast_qty)), unit(), methodLabel(entry.method),
                    __(behaviorNames[entry.phase] || "Standard"), period]);
            }
            prev.prop("disabled", page === 0);
            next.prop("disabled", start + pageSize >= daily.length);
            range.text(__("Rows {0}–{1} of {2}", [start + 1, Math.min(start + pageSize, daily.length), daily.length]));
        }

        select.on("change", () => {
            page = 0;
            renderRows();
            state.disposeChart();
            state.drawChart();
        });
        prev.on("click", () => { page--; renderRows(); });
        next.on("click", () => { page++; renderRows(); });
        renderRows();
        state.drawChart();
    }

    async function openPlanning(route, scope) {
        await frappe.require(asset);
        window.ledPlanningUI.go(route, scope);
    }

    frappe.ui.form.on("LED Forecast Version", {
        refresh(frm) {
            frm.__feature01Review?.disposeChart?.();
            frm.dashboard.parent.find(`.${sectionClass}`).remove();
            frm.$wrapper.addClass("led-experience");
            nativeVisibility(frm);
            const state = {visible: true};
            frm.__feature01Review = state;
            $(frm.page.wrapper).off(".ledForecastVersion")
                .on("hide.ledForecastVersion", () => {
                    state.visible = false;
                    state.disposeChart?.();
                })
                .on("show.ledForecastVersion", () => {
                    state.visible = true;
                    state.drawChart?.();
                });

            if (frm.is_new()) frm.disable_save();
            if (hasRole(["Manufacturing Manager", "System Manager", "LED Demand Planner"]) &&
                frappe.model.can_create("LED Forecast Version")) {
                frm.add_custom_button(__("Generate Forecast"), () => frappe.set_route("generate-forecast"));
            }
            if (frm.is_new()) return;

            const panel = $("<div class='led-planning-ui feature01-review-panel'>");
            frm.dashboard.add_section(panel, __("Forecast overview"), `custom ${sectionClass}`);
            frm.dashboard.show();
            let p, rows;
            try {
                p = JSON.parse(frm.doc.provenance_json || "null");
                rows = JSON.parse(frm.doc.forecast_json || "[]");
                if (!Array.isArray(rows) || !rows.length || rows.some(entry => !entry?.item_code ||
                    typeof entry.forecast_date !== "string" || entry.forecast_qty == null ||
                    !Number.isFinite(Number(entry.forecast_qty)))) throw new Error("Invalid rows");
            } catch (_) {
                $("<p class='led-notice led-warning'>").text(__("Forecast details are unavailable.")).appendTo(panel);
                return;
            }
            const name = frm.doc.name;
            const modified = frm.doc.modified;
            const dates = rows.map(entry => entry.forecast_date).sort();
            const byItem = new Map();
            for (const entry of rows) {
                if (!byItem.has(entry.item_code)) byItem.set(entry.item_code, []);
                byItem.get(entry.item_code).push(entry);
            }
            for (const daily of byItem.values()) daily.sort((a, b) => a.forecast_date.localeCompare(b.forecast_date));
            const current = () => state.visible && frm.doc.name === name &&
                frm.doc.modified === modified && frm.__feature01Review === state;
            facts(panel, [["Lifecycle status", frm.doc.status], ["Verification status", frm.doc.verification_status],
                ["Forecast origin", frm.doc.forecast_origin], ["Full coverage (stored rows)", `${dates[0]} – ${dates.at(-1)}`],
                ["Full coverage days", periodDays(dates[0], dates.at(-1))],
                ["Company", frm.doc.company], ["Requested dates", p?.from && p?.to ? `${p.from} – ${p.to}` : null],
                ["Requested days", periodDays(p?.from, p?.to)],
                ["Forecast method", methodLabel(frm.doc.method)], ["Source", frm.doc.data_source]]);
            if (!p) $("<p class='text-muted'>").text(__("Legacy version. Dataset and new provenance are unavailable.")).appendTo(panel);
            if (p?.fallback) $("<p class='led-notice led-warning'>")
                .text(__("This forecast used a fallback method. Review its results before approval.")).appendTo(panel);
            if (frm.doc.status === "Draft" && p && frm.has_perm("write") && ["Manufacturing Manager", "System Manager"].some(role => frappe.user.has_role(role))) {
                frm.add_custom_button(__("Approve"), () => {
                    const message = p.fallback ? __("Approve and acknowledge the displayed forecast fallback?") : __("Approve this Forecast Version?");
                    frappe.confirm(message, async () => {
                        if (!current()) return;
                        await frappe.xcall("led_planning.adapters.forecast_version.approve", {
                            version_name: name, expected_modified: modified, fallback_acknowledged: Boolean(p.fallback)
                        });
                        if (frm.doc.name === name) await frm.reload_doc();
                    });
                });
            }
            if (frm.doc.status === "Approved") {
                const scope = {company: frm.doc.company, forecast_version: name, items: [...byItem.keys()]};
                if (hasRole(["Manufacturing Manager", "System Manager", "LED Production Planner", "LED Production Manager"])) {
                    frm.add_custom_button(__("MM Planning"), () => openPlanning("demand-forecast-explorer",
                        {...scope, mode: "material", from_date: p?.from, to_date: p?.to}), __("Open in planning"));
                }
                if (hasRole(["System Manager", "LED Production Planner", "LED System Administrator"])) {
                    frm.add_custom_button(__("MTS Planning"), () => openPlanning("mts-inventory-planning", scope), __("Open in planning"));
                }
            }

            heading(panel, "Forecast by item");
            const summary = table(panel, ["Item", "Stock UOM", "Requested quantity", "Full coverage quantity", "Effective methods"]);
            for (const [item, daily] of byItem) {
                row(summary, [item, p?.stock_uom_by_item?.[item], p?.from && p?.to ?
                    quantity(total(daily.filter(entry => inRequested(entry, p)))) : null, quantity(total(daily)),
                    [...new Set(daily.map(entry => methodLabel(entry.method)))].join(", ")]);
            }
            forecastDetail(panel, byItem, p, state);

            const approval = section(panel, "Approval history");
            facts(approval, [["Approved by", frm.doc.approved_by], ["Approved at", frm.doc.approved_at],
                ["Fallback acknowledged by", frm.doc.fallback_ack_by], ["Fallback acknowledged at", frm.doc.fallback_ack_at]]);
            const methodology = section(panel, "Methodology and source");
            if (p) $("<p class='text-muted'>")
                .text(__("Sales Order quantities are synthetic ordered demand. Future forecast accuracy has yet to be measured.")).appendTo(methodology);
            const settings = p?.settings || {};
            const details = [["Dataset", p ? frm.doc.dataset : null], ["Horizon (days)", frm.doc.planning_horizon],
                ["Variant", frm.doc.variant]];
            if (frm.doc.method === "ppc_wls") details.push(["PPC width (δ)", settings.delta],
                ["Review period (days)", settings.review_days], ["Lead time (days)", settings.lead_days]);
            const baselineRows = rows.filter(entry => entry.fallback_reason).length;
            const continuationRows = rows.filter(entry => entry.phase === "recursive_extension" ||
                entry.projection_kind === "recursive_weekday_mean").length;
            if (baselineRows) details.push(["Rows using a baseline", baselineRows]);
            if (continuationRows) details.push(["Rows continued with Weekday Mean", continuationRows]);
            facts(methodology, details);
            for (const reason of new Set(rows.map(entry => entry.fallback_reason).filter(Boolean))) {
                $("<p class='text-muted small'>").text(reason).appendTo(methodology);
            }
            if (p) {
                const decision = section(panel, "Forecast selection");
                const output = $("<div aria-live='polite'>").text(__("Loading forecast selection…")).appendTo(decision);
                const active = () => current() && panel[0].isConnected;
                const openEvaluation = evaluation => {
                    if (evaluation && active()) frm.add_custom_button(__("Open Evaluation"),
                        () => frappe.set_route("forecast-evaluation", evaluation));
                };
                frappe.xcall("led_planning.adapters.forecast_version.decision", {name}, "GET")
                    .then(async result => {
                        if (!active()) return;
                        if (result?.status !== "available") {
                            output.text(__("Supporting selection evidence is unavailable."));
                            // Older verified Versions may still have a readable evaluation link.
                            openEvaluation(await frappe.xcall("led_planning.adapters.forecast_version.evaluation_reference",
                                {name}, "GET"));
                            return;
                        }
                        output.empty();
                        $("<p>").text(result.mode === "recommended" ? __("Recommended model selected: {0}", [methodLabel(result.method)]) :
                            __("Manual selection: {0}", [methodLabel(result.method)])).appendTo(output);
                        for (const [item, entry] of Object.entries(result.summary || {})) {
                            const metric = entry.metric === "wape" ? __("WAPE") : __("MAE");
                            const score = quantity(Number(entry.score)) + (entry.metric === "wape" ? "%" : "");
                            $("<p class='led-meta'>").text(__("{0} · {1} {2} · {3} common periods · {4} daily pairs",
                                [item, metric, score, entry.common_periods, entry.pairs])).appendTo(output);
                        }
                        openEvaluation(result.evaluation);
                    }).catch(() => {
                        if (active()) output.text(__("Supporting selection evidence is unavailable."));
                    });
            }
        },
    });
})();
