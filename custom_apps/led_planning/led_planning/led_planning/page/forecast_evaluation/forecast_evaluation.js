frappe.pages["forecast-evaluation"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Forecast Evaluation"), single_column: true});
    const api = "led_planning.adapters.forecast_evaluation";
    const fields = {};
    const panel = $("<div>");
    let revision = 0;
    const form = $("<div class='frappe-card p-4 mb-4'>").appendTo(page.main);
    $("<p class='text-muted mb-3'>").text(__("Synthetic ordered demand from verified Sales Orders; not revenue or actual customer sales.")).appendTo(form);
    function section(parent, title) {
        $("<h5 class='mt-3 mb-3'>").text(__(title)).appendTo(parent);
        return $("<div class='row'>").appendTo(parent);
    }
    function control(parent, fieldname, label, fieldtype, props = {}, register = true) {
        const cell = $("<div class='col-12 col-md-6 col-xl-4 mb-2'>").appendTo(parent);
        const doc = {[fieldname]: props.default ?? ""};
        const field = frappe.ui.form.make_control({
            parent: cell, doc, render_input: true, only_input: false,
            df: {fieldname, label: __(label), fieldtype, ...props, change: changed}
        });
        if (register) fields[fieldname] = field;
        return field;
    }
    const methods = [
        ["seasonal_naive", "Seasonal Naive"], ["weekday_mean", "Weekday Mean"],
        ["ols", "OLS"], ["wls", "WLS"], ["ppc_wls", "PPC-WLS"]
    ];
    const scope = section(form, "Historical Data");
    control(scope, "company", "Company", "Link", {options: "Company", reqd: 1});
    const itemCell = $("<div class='col-12 col-md-6 col-xl-8 mb-3'>").appendTo(scope);
    const picker = frappe.ui.form.make_control({
        parent: itemCell, render_input: true, only_input: false,
        df: {fieldname: "item_picker", label: __("Items"), fieldtype: "Link", options: "Item",
            description: __("Search for an eligible finished product, then select Add Item. At least one item is required."), reqd: 1}
    });
    const selected = [];
    const itemList = $("<div class='mt-2'>").appendTo(itemCell);
    function showItems() {
        itemList.empty();
        for (const item of selected) {
            const chip = $("<span class='border rounded d-inline-flex align-items-center mr-2 mb-2 p-2'>").appendTo(itemList);
            $("<span>").text(item).appendTo(chip);
            $("<button type='button' class='btn btn-xs btn-default ml-2'>").text(__("Remove"))
                .attr("aria-label", __("Remove {0}", [item])).appendTo(chip).on("click", () => {
                    selected.splice(selected.indexOf(item), 1); showItems(); changed();
                });
        }
        if (!selected.length) $("<small class='text-muted'>").text(__("No items selected.")).appendTo(itemList);
    }
    $("<button type='button' class='btn btn-sm btn-default'>").text(__("Add Item")).insertBefore(itemList)
        .on("click", async () => {
            const item = picker.get_value();
            if (!item || selected.includes(item)) return;
            selected.push(item); showItems(); changed();
            await picker.set_value("");
        });
    fields.items = {get_value: () => selected.join(",")};
    showItems();
    control(scope, "evaluation_start", "Historical Start Date", "Date", {reqd: 1});
    control(scope, "evaluation_end", "Historical End Date", "Date", {reqd: 1});
    const settings = section(form, "Evaluation Settings");
    control(settings, "horizon", "Evaluation Horizon (days)", "Select", {options: "28\n31\n90", default: "28", reqd: 1});
    const methodCell = $("<fieldset class='col-12 col-md-8 mb-3'>").appendTo(settings);
    $("<legend class='control-label' style='font-size:inherit'>").text(__("Forecasting Methods *")).appendTo(methodCell);
    const checks = methods.map(([value, label]) => {
        const row = $("<label class='d-block mb-2'>").appendTo(methodCell);
        const check = $("<input type='checkbox' class='mr-2'>").val(value).prop("checked", true).appendTo(row);
        $("<span>").text(__(label)).appendTo(row);
        return check;
    });
    fields.methods = {get_value: () => checks.filter(c => c.prop("checked")).map(c => c.val()).join(",")};
    const advanced = $("<details class='mt-3'>").appendTo(form);
    $("<summary class='font-weight-bold mb-2'>").text(__("Advanced Parameters")).appendTo(advanced);
    const advancedFields = $("<div class='row mt-3'>").appendTo(advanced);
    control(advancedFields, "delta", "PPC Width (δ)", "Select", {
        options: "0\n0.025\n0.05\n0.10", default: "0.05",
        description: __("PPC reconciliation width parameter. Keep the default unless changing the evaluation settings intentionally.")
    });
    control(advancedFields, "review_days", "Review Period (days)", "Int", {default: 7,
        description: __("Review interval used by the forecast settings.")});
    control(advancedFields, "lead_days", "Lead Time (days)", "Int", {default: 7,
        description: __("Lead time used by the forecast settings.")});
    form.on("input change", "input, select", changed);
    panel.appendTo(page.main);
    function emptyState() {
        panel.empty().append($("<p class='text-muted p-3'>").text(__("Select historical data and methods, then run an evaluation.")));
    }
    function changed() { revision++; emptyState(); }
    emptyState();
    const split = text => (text || "").split(",").map(x => x.trim()).filter(Boolean);

    async function run() {
        const request = ++revision;
        panel.empty().text(__("Evaluating…"));
        const args = Object.fromEntries(Object.entries(fields).map(([key, field]) => [key, field.get_value()]));
        args.settings = {};
        for (const key of ["delta", "review_days", "lead_days"]) {
            args.settings[key] = Number(args[key]);
            delete args[key];
        }
        args.items = split(args.items);
        args.methods = split(args.methods);
        args.dataset_version = "SYN-SO-20270101-v1";
        if (!args.company || !args.items.length || !args.evaluation_start || !args.evaluation_end || !args.methods.length) {
            panel.text(__("Complete Company, Items, historical dates and at least one method."));
            return;
        }
        try {
            const result = await frappe.xcall(api + ".run", args);
            if (request === revision) render(result);
        } catch (error) {
            if (request === revision) panel.text(__("Evaluation failed. Check inputs and source access."));
        }
    }

    function metricTable(title, groups, composition = {}) {
        $("<h5>").text(title).appendTo(panel);
        const table = $("<table class='table table-sm'>").appendTo(panel);
        const header = $("<tr>").appendTo(table);
        for (const label of ["Method", "Item or UOM", "Pairs", "MAE", "RMSE", "WAPE (%)", "Bias"]) {
            $("<th>").text(__(label)).appendTo(header);
        }
        for (const [method, metrics] of Object.entries(groups)) {
            for (const [item, values] of Object.entries(metrics)) {
                const row = $("<tr>").appendTo(table);
                const label = composition[method]?.pure === false ? `${method} (${__("effective outputs")})` : method;
                for (const value of [label, values.uom ? `${item} · ${values.uom}` : item,
                    values.count, values.mae, values.rmse, values.wape, values.bias]) {
                    $("<td>").text(value == null ? __("N/A") : typeof value === "number"
                        ? value.toLocaleString(undefined, {maximumFractionDigits: 4}) : value).appendTo(row);
                }
            }
        }
    }

    function render(result) {
        panel.empty();
        $("<p class='text-muted'>").text(__("Synthetic ordered demand for planning evaluation; not revenue or actual customer sales.")).appendTo(panel);
        $("<p>").text(__("{0} to {1}. Verified periods scored: {2}. Excluded: {3}.",
            [result.range_start, result.range_end, result.valid_period_count, result.excluded_periods.length])).appendTo(panel);
        if (result.warning) $("<p>").text(__("Only one period was scored.")).appendTo(panel);
        for (const exclusion of result.excluded_periods) {
            $("<div>").text(`${exclusion.start} – ${exclusion.end}: ${__(exclusion.reason)}`).appendTo(panel);
        }
        if (!result.valid_period_count) {
            $("<p>").text(__("No complete verified period could be scored.")).appendTo(panel);
            return;
        }
        metricTable(__("Item metrics"), result.item_metrics, result.method_behavior);
        metricTable(__("Compatible stock units"), result.compatible_uom_metrics, result.method_behavior);
        for (const [method, behavior] of Object.entries(result.method_behavior)) {
            $("<p>").text(__("{0}: {1} fallback pairs, {2} recursive extension pairs.",
                [method, behavior.counts.fallback || 0, behavior.counts.recursive_extension || 0])).appendTo(panel);
        }
        $("<p>").text(__("Source {0}. Verified observations through {1}.",
            [result.provenance.dataset, result.provenance.observed_through])).appendTo(panel);
        const detail = $("<div>").appendTo(panel);
        const request = revision;
        async function showPage(number) {
            const data = await frappe.xcall(api + ".get", {name: result.name, page: number}, "GET");
            if (request !== revision) return;
            detail.empty();
            const sample = data.rows[0];
            if (sample && frappe.Chart) {
                const rows = data.rows.filter(row => row.item_code === sample.item_code &&
                    row.requested_method === sample.requested_method && row.forecast_origin === sample.forecast_origin);
                const chart = $("<div>").appendTo(detail);
                new frappe.Chart(chart[0], {type: "line", height: 190,
                    title: `${sample.item_code} · ${sample.requested_method}`,
                    data: {labels: rows.map(row => row.forecast_date), datasets: [
                        {name: __("Forecast"), values: rows.map(row => Number(row.forecast_qty))},
                        {name: __("Observed"), values: rows.map(row => Number(row.actual))}
                    ]}});
            }
            $("<h5>").text(__("Daily Details")).appendTo(detail);
            const table = $("<table class='table table-sm'>").appendTo(detail);
            const header = $("<tr>").appendTo(table);
            for (const label of ["Item", "Date", "Requested Method", "Effective Method", "Forecast Quantity", "Observed Quantity", "Behavior"]) {
                $("<th>").text(__(label)).appendTo(header);
            }
            for (const row of data.rows) {
                const tr = $("<tr>").appendTo(table);
                for (const value of [row.item_code, row.forecast_date, row.requested_method, row.method,
                    row.forecast_qty, row.actual, row.fallback_reason || row.phase]) $("<td>").text(value).appendTo(tr);
            }
            if (number > 0) $("<button class='btn btn-default'>").text(__("Previous")).appendTo(detail)
                .on("click", () => showPage(number - 1));
            if ((number + 1) * 200 < data.total) $("<button class='btn btn-default'>").text(__("Next")).appendTo(detail)
                .on("click", () => showPage(number + 1));
        }
        showPage(0).catch(() => detail.text(__("Daily detail unavailable.")));
    }

    async function loadSaved(name) {
        const retrieval = ++revision;
        panel.empty().text(__("Loading evaluation…"));
        try {
            const result = await frappe.xcall(api + ".get", {name}, "GET");
            if (retrieval === revision) render(result);
        } catch (error) {
            if (retrieval === revision) panel.text(__("Evaluation unavailable."));
        }
    }

    async function prior() {
        const request = ++revision;
        panel.empty().text(__("Loading saved evaluations…"));
        try {
            const records = await frappe.xcall(api + ".list_records", {}, "GET");
            if (request !== revision) return;
            panel.empty();
            if (!records.length) panel.text(__("No saved evaluations are available."));
            for (const record of records) {
                $("<button class='btn btn-default d-block mb-2'>").text(
                    `${record.company} · ${record.range_start} – ${record.range_end} · ${record.horizon}`
                ).appendTo(panel).on("click", () => loadSaved(record.name));
            }
        } catch (error) {
            if (request === revision) panel.text(__("Saved evaluations unavailable."));
        }
    }

    wrapper.loadSavedEvaluation = loadSaved;
    page.set_primary_action(__("Run evaluation"), run);
    page.set_secondary_action(__("Saved evaluations"), prior);
};

frappe.pages["forecast-evaluation"].on_page_show = function (wrapper) {
    const name = frappe.get_route()[1];
    if (name) wrapper.loadSavedEvaluation(name);
};
