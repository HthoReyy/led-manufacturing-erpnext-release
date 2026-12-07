frappe.pages["generate-forecast"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Generate Forecast"), single_column: true});
    const api = "led_planning.adapters.forecast_generation";
    const asset = frappe.require("/assets/led_planning/js/led_planning_ui.js");
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    const filters = $("<section class='led-panel'>").appendTo(root);
    const form = $("<div class='led-fields'>").appendTo(filters);
    const availability = $("<p class='led-meta text-muted' aria-live='polite'>").appendTo(filters);
    const advanced = $("<details>").appendTo(filters);
    $("<summary>").text(__("Advanced Details")).appendTo(advanced);
    const tuning = $("<div class='led-fields'>").appendTo(advanced);
    const lineage = $("<div>").appendTo(advanced);
    const panel = $("<section aria-live='polite'>").appendTo(root);
    const methods = {seasonal_naive: "Seasonal Naive", weekday_mean: "Weekday Mean", ols: "OLS", wls: "WLS", ppc_wls: "PPC-WLS"};
    const quantityFormat = new Intl.NumberFormat(undefined, {maximumFractionDigits: 2});
    const dateFormat = new Intl.DateTimeFormat(undefined, {month: "short", day: "numeric", timeZone: "UTC"});
    const longDateFormat = new Intl.DateTimeFormat(undefined, {year: "numeric", month: "short", day: "numeric", timeZone: "UTC"});
    const monthFormat = new Intl.DateTimeFormat(undefined, {year: "numeric", month: "long", timeZone: "UTC"});
    const quantity = value => quantityFormat.format(Number(value));
    let token;
    let chart;
    let suggestedEvaluation;
    let revision = 0;
    let historyRevision = 0;
    let historyKey;
    let historyPending;
    let history;
    let saving = false;

    function control(host, fieldname, label, fieldtype, props = {}) {
        return frappe.ui.form.make_control({
            parent: $("<div>").appendTo(host), render_input: true,
            doc: {[fieldname]: props.default ?? ""},
            df: {fieldname, label: __(label), fieldtype, ...props, change: inputChanged}
        });
    }
    function getList(doctype, args) {
        return frappe.xcall("frappe.client.get_list", {doctype, ...args}, "GET");
    }
    function selection(host, label) {
        const wrap = $("<label class='control-label'>").text(__(label)).appendTo(host);
        return $("<select class='form-control'>").appendTo(wrap);
    }
    function option(select, value, label) {
        $("<option>").val(value).text(label).appendTo(select);
    }
    function monthDescription(value) {
        return monthFormat.format(new Date(value + "-01"));
    }

    const company = control(form, "company", "Company", "Link", {options: "Company", reqd: 1});
    const items = control(form, "items", "Items", "MultiSelectList", {
        reqd: 1, get_data: search => getList("Item", {fields: ["name", "item_name"], filters: [
            ["disabled", "=", 0], ["name", "like", "%" + search + "%"]
        ], limit_page_length: 20}).then(rows => rows.map(row => ({
            value: row.name, label: frappe.utils.escape_html(row.name),
            description: frappe.utils.escape_html(row.item_name || "")
        }))).catch(() => [])
    });
    const controlsReady = asset.then(() => window.ledPlanningUI.safeMultiSelect(items, inputChanged));
    const monthLabel = $("<label class='control-label'>").text(__("Forecast Month")).appendTo(form);
    const month = $("<input class='form-control' type='month' name='forecast_month' required>").appendTo(monthLabel);
    const method = selection(form, "Forecasting Method").attr("required", true);
    Object.entries(methods).forEach(([value, label]) => option(method, value, __(label)));
    method.val("weekday_mean");

    const delta = control(tuning, "delta", "PPC width (δ)", "Select", {options: "0\n0.025\n0.05\n0.10", default: "0.05"});
    const review = control(tuning, "review_days", "Review period (days)", "Int", {default: 7});
    const lead = control(tuning, "lead_days", "Lead time (days)", "Int", {default: 7});
    $("<p class='led-meta text-muted'>").text(__("Compatible evaluation references are available after generation.")).appendTo(advanced);
    form.add(tuning).on("input", "input", invalidate);
    month.on("change", invalidate);
    method.on("change", inputChanged);

    function clearResult() {
        chart?.destroy?.();
        chart = null;
        panel.empty();
        lineage.empty();
    }
    function status(message) {
        clearResult();
        $("<p class='led-notice text-muted'>").text(__(message)).appendTo(panel);
    }
    function invalidate() {
        revision++;
        token = null;
        page.clear_secondary_action();
        clearResult();
    }
    function inputChanged() {
        invalidate();
        tuning.toggle(method.val() === "ppc_wls");
        updateHistory();
    }
    function updateHistory() {
        const selectedCompany = company.get_value();
        const selectedItems = items.get_value() || [];
        const key = JSON.stringify([selectedCompany, [...selectedItems].sort()]);
        if (key === historyKey) return historyPending;
        historyKey = key;
        historyPending = null;
        history = null;
        const request = ++historyRevision;
        availability.empty();
        if (!selectedCompany || !selectedItems.length || selectedItems.length > 3) return;
        availability.text(__("Checking verified demand history…"));
        historyPending = frappe.xcall(api + ".history_summary", {company: selectedCompany, items: selectedItems}, "GET")
            .then(summary => {
                if (request !== historyRevision) return;
                history = summary;
                availability.text(history.coverage_end ? __("Verified demand history · {0} to {1}",
                    [longDateFormat.format(new Date(history.coverage_start)), longDateFormat.format(new Date(history.coverage_end))])
                    : __("Verified demand history is unavailable for this selection."));
            }).catch(() => {
                if (request === historyRevision) availability.text(__("Verified demand history could not be confirmed for this selection."));
            });
        return historyPending;
    }
    function button(host, text, action) {
        return $("<button class='btn btn-default btn-sm' type='button'>").text(__(text)).appendTo(host).on("click", action);
    }

    function render(result, evaluation) {
        clearResult();
        const scope = result.provenance;
        $("<p class='led-meta'>").text(__("Forecast origin {0} · Planning coverage {1} to {2}",
            [longDateFormat.format(new Date(scope.origin)), longDateFormat.format(new Date(result.coverage_start)),
                longDateFormat.format(new Date(scope.to))])).appendTo(lineage);
        if (result.calibration_dates?.length) {
            $("<p class='led-meta'>").text(__("Calibration dates · {0}", [
                result.calibration_dates.map(date => longDateFormat.format(new Date(date))).join(", ")
            ])).appendTo(lineage);
        }
        const choices = result.evaluation_choices || [];
        if (choices.length) {
            const select = selection(lineage, "Related evaluation (optional)");
            option(select, "", __("No evaluation reference"));
            choices.forEach(record => option(select, record.name, __("{0} · {1} to {2}",
                [__(methods[record.method]), record.start, record.end])));
            select.val(evaluation || "").on("change", () => generate(select.val()));
            if (!evaluation && suggestedEvaluation && choices.some(record => record.name === suggestedEvaluation)) {
                button(lineage, "Use linked evaluation", () => generate(suggestedEvaluation));
            }
        } else {
            $("<p class='text-muted'>").text(__("No compatible evaluation is available.")).appendTo(lineage);
        }

        const card = $("<section class='led-panel'>").appendTo(panel);
        $("<h3>").text(monthDescription(scope.forecast_month)).appendTo(card);
        const series = Object.entries(result.stock_uom_by_item);
        const selected = series.length > 1 ? selection(card, "Item") : null;
        series.forEach(([item, unit]) => { if (selected) option(selected, item, item + " · " + unit); });
        const itemPanel = $("<div>").appendTo(card);

        function showItem() {
            chart?.destroy?.();
            chart = null;
            itemPanel.empty();
            const item = selected?.val() || series[0][0];
            const unit = result.stock_uom_by_item[item];
            const stats = result.summaries[item];
            const rows = result.rows.filter(row => row.item_code === item && row.forecast_date >= scope.from &&
                row.forecast_date <= scope.to);
            $("<p class='led-meta'>").text(__("{0} · {1}", [item, __(methods[scope.method])])).appendTo(itemPanel);
            const summary = $("<dl class='led-fields'>").appendTo(itemPanel);
            [["Total Forecast Quantity", quantity(stats.total) + " " + unit],
                ["Average Daily Forecast", __("{0} {1}/day", [quantity(stats.average), unit])]].forEach(([label, text]) => {
                const entry = $("<div>").appendTo(summary);
                $("<dt>").text(__(label)).appendTo(entry);
                $("<dd>").text(text).appendTo(entry);
            });
            $("<h4>").text(__("Daily Demand Forecast")).appendTo(itemPanel);
            if (frappe.Chart) {
                const host = $("<div class='led-chart'>").appendTo(itemPanel);
                chart = new frappe.Chart(host[0], {type: "line", height: 220, animate: 0, disableEntryAnimation: 1,
                    axisOptions: {xIsSeries: 1, numberFormatter: quantity}, tooltipOptions: {formatTooltipY: quantity},
                    data: {labels: rows.map(row => dateFormat.format(new Date(row.forecast_date))), datasets: [
                        {name: __("Forecast"), values: rows.map(row => Number(row.forecast_qty))}
                    ]}});
            }
            const scroll = $("<div class='led-table-scroll'>").appendTo(itemPanel);
            const grid = $("<table class='table table-sm led-table'>").appendTo(scroll);
            const heading = $("<tr>").appendTo($("<thead>").appendTo(grid));
            [__("Date"), __("Quantity ({0})", [unit])].forEach(label => $("<th scope='col'>").text(label).appendTo(heading));
            const body = $("<tbody>").appendTo(grid);
            const pager = $("<div>").appendTo(itemPanel);
            function paint(pageNumber) {
                const start = (pageNumber - 1) * 25;
                body.empty();
                rows.slice(start, start + 25).forEach(row => {
                    const tr = $("<tr>").appendTo(body);
                    $("<td>").text(longDateFormat.format(new Date(row.forecast_date))).appendTo(tr);
                    $("<td class='led-number'>").text(quantity(row.forecast_qty)).appendTo(tr);
                });
                pager.empty();
                window.ledPlanningUI.pager(pager, pageNumber, 25, rows.length, paint);
            }
            paint(1);
        }
        selected?.on("change", showItem);
        showItem();
    }

    async function save(request) {
        if (!token || saving || request !== revision) return;
        const reviewed = token;
        saving = true;
        try {
            const saved = await frappe.xcall(api + ".save", {preview_token: reviewed});
            if (request === revision) frappe.set_route("Form", "LED Forecast Version", saved.version);
        } catch {
            if (request === revision) {
                panel.find(".led-save-error").remove();
                $("<p class='led-notice led-warning led-save-error'>").text(
                    __("Save could not be confirmed. Retry Save Draft, or generate again if the forecast is stale.")).prependTo(panel);
            }
        } finally {
            saving = false;
        }
    }

    async function generate(evaluation) {
        if (saving) return;
        const request = ++revision;
        token = null;
        page.clear_secondary_action();
        const args = {company: company.get_value(), items: items.get_value(), forecast_month: month.val(), method: method.val()};
        if (!args.company || !args.items?.length || args.items.length > 3 || !args.forecast_month) {
            status("Select a company, one to three items and a forecast month.");
            return;
        }
        if (args.method === "ppc_wls") args.settings = {delta: Number(delta.get_value()),
            review_days: Number(review.get_value()), lead_days: Number(lead.get_value())};
        if (evaluation) args.optional_evaluation = evaluation;
        status("Generating forecast…");
        try {
            const result = await frappe.xcall(api + ".preview", args);
            if (request !== revision) return;
            token = result.preview_token;
            render(result, evaluation);
            page.set_secondary_action(__("Save Draft"), () => save(request));
        } catch {
            if (request === revision) {
                token = null;
                status("Forecast unavailable. Review the validation message and check the selected month and history.");
            }
        }
    }

    wrapper.showGeneration = async () => {
        const request = revision;
        try {
            await controlsReady;
            if (request !== revision || frappe.get_route()[0] !== "generate-forecast") return;
            const scope = window.ledPlanningUI.take("generate-forecast");
            if (!scope?.company) {
                if (company.get_value()) return updateHistory();
                const preferred = frappe.defaults.get_user_default("Company");
                let permitted = preferred ? await getList("Company", {filters: {name: preferred}, fields: ["name"], limit_page_length: 1}) : [];
                if (!permitted.length) permitted = await getList("Company", {fields: ["name"], limit_page_length: 2});
                if (request === revision && permitted.length === 1) await company.set_value(permitted[0].name);
                return;
            }
            const requested = Array.isArray(scope.items) ? scope.items.slice(0, 3) : [];
            const [permitted, matching] = await Promise.all([
                getList("Company", {filters: {name: scope.company}, fields: ["name"], limit_page_length: 1}),
                requested.length ? getList("Item", {
                    filters: {name: ["in", requested], disabled: 0}, fields: ["name"], limit_page_length: 3
                }) : []
            ]);
            if (request !== revision) return;
            if (!permitted.length) return status("The linked scope is unavailable. Select a company and items.");
            suggestedEvaluation = scope.evaluation || null;
            company.set_input(permitted[0].name);
            items.set_value(matching.map(row => row.name));
            month.val("");
            if (Object.hasOwn(methods, scope.method)) method.val(scope.method);
            if (scope.settings) {
                const {delta: width, review_days: interval, lead_days: leadTime} = scope.settings;
                if ([0, 0.025, 0.05, 0.10].includes(width)) delta.set_input(width === 0.10 ? "0.10" : String(width));
                if (Number.isInteger(interval)) review.set_input(interval);
                if (Number.isInteger(leadTime)) lead.set_input(leadTime);
            }
            inputChanged();
            const linkedRevision = revision;
            await updateHistory();
            if (linkedRevision !== revision) return;
            const first = scope.from_date || scope.forecast_from || scope.date_from;
            const last = scope.to_date || scope.forecast_to || scope.date_to;
            if (history?.coverage_end && first && last && first.endsWith("-01") &&
                    first > history.business_date && first > history.coverage_end) {
                const [year, monthNumber] = first.split("-").map(Number);
                const monthEnd = new Date(Date.UTC(year, monthNumber, 0)).toISOString().slice(0, 10);
                if (last === monthEnd && (new Date(last) - new Date(history.coverage_end)) / 86400000 <= 366) {
                    month.val(first.slice(0, 7));
                }
            }
            if (matching.length !== requested.length) status("Some linked items are unavailable. Review the selection before generating.");
        } catch {
            if (request === revision) status("The linked scope is unavailable. Select a company and items.");
        }
    };
    $(wrapper).on("hide.ledGeneration", () => {
        suggestedEvaluation = null;
        historyKey = null;
        historyRevision++;
        invalidate();
    });
    page.set_primary_action(__("Generate Forecast"), () => generate(null));
    tuning.hide();
};

frappe.pages["generate-forecast"].on_page_show = function (wrapper) {
    wrapper.showGeneration?.();
};
