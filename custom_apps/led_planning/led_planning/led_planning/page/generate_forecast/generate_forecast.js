frappe.pages["generate-forecast"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Generate Forecast"), single_column: true});
    const fields = {};
    const panel = $("<div>");
    let token;
    let selection;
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
    const scope = section(form, "Forecast Scope");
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
    control(scope, "from_date", "Forecast From Date", "Date", {reqd: 1});
    control(scope, "to_date", "Forecast To Date", "Date", {reqd: 1});
    const settings = section(form, "Forecast Settings");
    const methodCell = $("<div class='col-12 col-md-6 mb-3'>").appendTo(settings);
    const methodId = "led-generate-forecast-method";
    $("<label class='control-label'>").attr("for", methodId).text(__("Forecasting Method *")).appendTo(methodCell);
    const methodSelect = $("<select class='form-control'>").attr("id", methodId).prop("required", true).appendTo(methodCell);
    for (const [value, label] of methods) $("<option>").val(value).text(__(label)).appendTo(methodSelect);
    methodSelect.val("weekday_mean");
    fields.method = {get_value: () => methodSelect.val()};
    $("<p class='text-muted mt-2'>").text(__("A compatible saved evaluation can be selected after Preview. It is optional.")).appendTo(methodCell);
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
        panel.empty().append($("<p class='text-muted p-3'>").text(__("Complete the forecast settings, then select Preview Forecast.")));
    }
    function changed() { invalidate(); emptyState(); }
    emptyState();
    function invalidate() {
        revision++;
        token = null;
        selection = null;
        if (typeof panel !== "undefined") panel.empty();
        page.clear_secondary_action();
    }

    async function preview(evaluation) {
        const request = ++revision;
        token = null;
        page.clear_secondary_action();
        panel.empty().text(__("Computing preview…"));
        const values = Object.fromEntries(Object.entries(fields).map(([key, field]) => [key, field.get_value()]));
        values.settings = {};
        for (const key of ["delta", "review_days", "lead_days"]) {
            values.settings[key] = Number(values[key]);
            delete values[key];
        }
        values.items = (values.items || "").split(",").map(value => value.trim()).filter(Boolean);
        if (evaluation) values.optional_evaluation = evaluation;
        if (!values.company || !values.items.length || !values.from_date || !values.to_date || !values.method) {
            panel.text(__("Complete Company, Items, forecast dates and method."));
            return;
        }
        try {
            const result = await frappe.xcall("led_planning.adapters.forecast_generation.preview", values);
            if (request !== revision) return;
            token = result.preview_token;
            selection = evaluation;
            render(result);
            page.set_secondary_action(__("Save Draft"), async () => {
                if (!token) return;
                try {
                    const saved = await frappe.xcall("led_planning.adapters.forecast_generation.save", {preview_token: token});
                    frappe.set_route("Form", "LED Forecast Version", saved.version);
                } catch (error) {
                    token = null;
                    page.clear_secondary_action();
                    $("<p class='text-danger'>").text(__("Save failed. Preview again to review current history.")).prependTo(panel);
                }
            });
        } catch (error) {
            if (request === revision) panel.text(__("Preview failed. Check your inputs and source access."));
        }
    }

    function render(result) {
        const p = result.provenance;
        panel.empty();
        $("<p class='text-muted'>").text(__("Synthetic ordered demand for planning; not revenue or actual customer sales.")).appendTo(panel);
        $("<p>").text(__("Origin {0}. Requested {1} to {2}. Full forecast through {2}.", [p.origin, p.from, p.to])).appendTo(panel);
        if (result.compatible_evaluations.length) {
            const id = "led-compatible-evaluation";
            $("<label class='control-label'>").attr("for", id).text(__("Related Evaluation (Optional)")).appendTo(panel);
            const select = $("<select class='form-control mb-3'>").attr("id", id).appendTo(panel);
            $("<option>").val("").text(__("No evaluation reference")).appendTo(select);
            for (const name of result.compatible_evaluations) $("<option>").val(name).text(name).appendTo(select);
            select.val(selection || "").on("change", () => preview(select.val()));
        } else {
            $("<p class='text-muted'>").text(__("No compatible evaluation is available. You can save without an evaluation reference.")).appendTo(panel);
        }
        for (const [item, uom] of Object.entries(result.stock_uom_by_item)) {
            const rows = result.rows.filter(row => row.item_code === item);
            const total = rows.reduce((sum, row) => sum + Number(row.forecast_qty), 0);
            $("<h5>").text(`${item} · ${__("Full coverage total")}: ${total.toLocaleString()} ${uom}`).appendTo(panel);
            $("<p class='text-muted'>").text(__("Chart: full coverage. Table: requested period only.")).appendTo(panel);
            const chart = $("<div>").appendTo(panel);
            if (frappe.Chart) new frappe.Chart(chart[0], {type: "line", height: 170,
                data: {labels: rows.map(row => row.forecast_date),
                       datasets: [{name: uom, values: rows.map(row => Number(row.forecast_qty))}]}});
            const table = $("<table class='table table-sm'>").appendTo(panel);
            const header = $("<tr>").appendTo(table);
            for (const label of [__("Date"), __("Quantity ({0})", [uom]), __("Effective method"), __("Behavior")]) {
                $("<th>").text(label).appendTo(header);
            }
            for (const row of rows.filter(row => row.forecast_date >= p.from)) {
                const tr = $("<tr>").appendTo(table);
                for (const value of [row.forecast_date, row.forecast_qty, row.method, row.fallback_reason || row.phase]) {
                    $("<td>").text(value).appendTo(tr);
                }
            }
        }
    }

    page.set_primary_action(__("Preview Forecast"), () => preview(null));
};
