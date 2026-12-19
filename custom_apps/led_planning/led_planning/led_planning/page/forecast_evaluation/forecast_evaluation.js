frappe.pages["forecast-evaluation"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Forecast Evaluation"), single_column: true});
    const api = "led_planning.adapters.forecast_evaluation";
    const asset = frappe.require("/assets/led_planning/js/led_planning_ui.js");
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    $("<p class='led-intro'>").text(__("Compare forecasting methods against certified historical demand.")).appendTo(root);
    const filters = $("<section class='led-panel'>").appendTo(root);
    const form = $("<div class='led-fields led-evaluation-fields'>").appendTo(filters);
    const panel = $("<section aria-live='polite'>").appendTo(root);
    const methods = {
        seasonal_naive: "Seasonal Naive", weekday_mean: "Weekday Mean", ols: "OLS", wls: "WLS", ppc_wls: "PPC-WLS"
    };
    const behavior = {
        direct: "Direct", fallback: "Baseline used", recursive_extension: "Continued with Weekday Mean",
        native_reconciliation: "Reconciled", reconciled: "Reconciled"
    };
    const exclusions = {
        PARTIAL_TARGET: "Partial target window", UNVERIFIED_TARGET: "Target demand is unverified",
        INSUFFICIENT_HISTORY: "Insufficient history", INVALID_HISTORY: "Incomplete historical demand",
        LEAD_OUTSIDE_COVERAGE: "Lead time exceeds forecast coverage", METHOD_FAILED: "Method could not generate a valid forecast"
    };
    const quantityFormat = new Intl.NumberFormat(undefined, {maximumFractionDigits: 2});
    const dateFormat = new Intl.DateTimeFormat(undefined, {month: "short", day: "numeric", timeZone: "UTC"});
    const fullDateFormat = new Intl.DateTimeFormat(undefined, {month: "short", day: "numeric", year: "numeric", timeZone: "UTC"});
    const shortDate = value => dateFormat.format(new Date(value));
    const readableDate = value => fullDateFormat.format(new Date(value));
    let revision = 0;
    let chart;
    let generationDates;
    const canGenerate = () => frappe.user.has_role(["LED Demand Planner", "Manufacturing Manager", "System Manager"]);
    function day(value) {
        if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value) || !Number.isFinite(Date.parse(value))) return false;
        return new Date(value).toISOString().slice(0, 10) === value;
    }
    const daysBetween = (first, last) => day(first) && day(last) ? (Date.parse(last) - Date.parse(first)) / 86400000 : null;

    function control(host, fieldname, label, fieldtype, properties = {}) {
        const {change = reset, ...rest} = properties;
        return frappe.ui.form.make_control({
            parent: $("<div>").appendTo(host), render_input: true,
            doc: {[fieldname]: properties.default ?? ""},
            df: {fieldname, label: __(label), fieldtype, ...rest, change}
        });
    }
    function getList(doctype, args) {
        return frappe.xcall("frappe.client.get_list", {doctype, ...args}, "GET");
    }

    const company = control(form, "company", "Company", "Link", {options: "Company", reqd: 1});
    const items = control(form, "items", "Items", "MultiSelectList", {
        reqd: 1,
        get_data: search => getList("Item", {fields: ["name", "item_name"], filters: [
            ["disabled", "=", 0], ["name", "like", "%" + search + "%"]
        ], limit_page_length: 20}).then(rows => rows.map(row => ({
            value: row.name, label: frappe.utils.escape_html(row.name),
            description: frappe.utils.escape_html(row.item_name || "")
        }))).catch(() => [])
    });
    const controlsReady = asset.then(() => window.ledPlanningUI.safeMultiSelect(items, reset));
    const periodGroup = $("<fieldset class='led-evaluation-period'>").appendTo(form);
    $("<legend class='control-label'>").text(__("Historical Evaluation Period")).appendTo(periodGroup);
    const mode = selection(periodGroup, "Evaluation window", [
        ["calendar", __("Calendar months")], ["profile", __("Exact lead profile")]
    ]);
    const months = $("<div class='led-fields led-evaluation-months'>").appendTo(periodGroup);
    const startLabel = $("<label class='control-label'>").text(__("From month")).appendTo(months);
    const from = $("<input type='month' class='form-control' name='start_month' required>").appendTo(startLabel);
    const endLabel = $("<label class='control-label'>").text(__("Through month (optional)")).appendTo(months);
    const to = $("<input type='month' class='form-control' name='end_month'>").appendTo(endLabel);
    const profile = $("<div class='led-fields'>").appendTo(periodGroup).hide();
    const profileFrom = control(profile, "evaluation_start", "Historical From Date", "Date");
    const profileTo = control(profile, "evaluation_end", "Historical To Date", "Date");
    const targetDays = control(profile, "target_days", "Target days", "Int", {default: 28});
    $("<p class='led-meta text-muted'>").text(__("For an exact profile, use the requested duration as Target days and count the days before the first target as the lead gap.")).appendTo(profile);
    mode.on("change", () => {
        months.toggle(mode.val() !== "profile");
        profile.toggle(mode.val() === "profile");
        if (mode.val() === "profile") details.prop("open", true);
        reset();
    });
    const methodGroup = $("<fieldset class='led-toolbar led-evaluation-methods'>").appendTo(filters);
    $("<legend class='control-label'>").text(__("Forecasting Methods")).appendTo(methodGroup);
    const methodChecks = Object.entries(methods).map(([value, label]) => {
        const choice = $("<label class='led-inline'>").appendTo(methodGroup);
        const check = $("<input type='checkbox'>").val(value).prop("checked", true).appendTo(choice);
        choice.append(document.createTextNode(__(label)));
        return check;
    });
    const details = $("<details>").appendTo(filters);
    $("<summary>").text(__("Advanced Details")).appendTo(details);
    const advanced = $("<div class='led-fields'>").appendTo(details);
    const gap = control(advanced, "gap_days", "Days before the evaluation period", "Int", {default: 0});
    $("<p class='led-meta text-muted'>").text(__("Use zero for a forecast made the day before the target starts. Add a gap to test forecasts made further ahead.")).appendTo(details);
    const tuning = $("<div class='led-fields'>").appendTo(details);
    const delta = control(tuning, "delta", "PPC width (δ)", "Select", {options: "0\n0.025\n0.05\n0.10", default: "0.05"});
    const review = control(tuning, "review_days", "Review period (days)", "Int", {default: 7});
    const lead = control(tuning, "lead_days", "Lead time (days)", "Int", {default: 7});
    filters.on("input", "input", reset);
    from.add(to).on("change", reset);
    methodGroup.on("change", "input", () => {
        tuning.toggle(methodChecks.some(check => check.val() === "ppc_wls" && check.prop("checked")));
        reset();
    });

    function status(message) {
        chart?.destroy?.();
        chart = null;
        panel.empty();
        $("<p class='led-notice text-muted'>").text(__(message)).appendTo(panel);
    }
    function reset() {
        revision++;
        chart?.destroy?.();
        chart = null;
        panel.empty();
    }
    function format(value) {
        return value == null ? __("N/A") : typeof value === "number" ? quantityFormat.format(value) : value;
    }
    function table(host, headers) {
        const scroller = $("<div class='led-table-scroll'>").appendTo(host);
        const grid = $("<table class='table table-sm led-table'>").appendTo(scroller);
        const heading = $("<tr>").appendTo($("<thead>").appendTo(grid));
        headers.forEach(label => $("<th scope='col'>").text(__(label)).appendTo(heading));
        return $("<tbody>").appendTo(grid);
    }
    function row(body, values, numeric = []) {
        const tr = $("<tr>").appendTo(body);
        values.forEach((value, i) => $("<td>").toggleClass("led-number", numeric.includes(i)).text(format(value)).appendTo(tr));
    }
    function block(title, host = panel) {
        const card = $("<section class='led-panel'>").appendTo(host);
        $("<h3>").text(__(title)).appendTo(card);
        return card;
    }
    function selection(host, label, options) {
        const wrap = $("<label>").text(__(label)).appendTo(host);
        const select = $("<select class='form-control'>").appendTo(wrap);
        options.forEach(([value, title]) => $("<option>").val(value).text(title).appendTo(select));
        return select;
    }
    function metricTable(host, groups, description = {}) {
        if (!Object.keys(groups || {}).length) {
            $("<p class='text-muted'>").text(__("No items share a compatible stock unit.")).appendTo(host);
            return;
        }
        const body = table(host, ["Method", "Item or UOM", "Pairs", "MAE", "RMSE", "WAPE (%)", "Bias"]);
        Object.entries(groups).forEach(([method, records]) => {
            Object.entries(records).forEach(([item, values]) => {
                const label = __(methods[method] || method);
                const effective = description[method]?.pure === false ? __(" · effective outputs") : "";
                row(body, [label + effective, values.uom ? item + " · " + values.uom : item,
                    values.count, values.mae, values.rmse, values.wape, values.bias], [2, 3, 4, 5, 6]);
            });
        });
    }

    function renderRecommendation(host, result) {
        const advisory = Object.entries(result.recommendation?.items || {});
        const reasons = {
            NO_VALID_PERIOD: "No complete verified period could be scored.",
            INSUFFICIENT_COMMON_PERIODS: "At least two common periods are needed.",
            INSUFFICIENT_ELIGIBLE_METHODS: "At least two eligible methods are needed.",
            EVIDENCE_UNAVAILABLE: "The evidence is unavailable for recommendation."
        };
        const ties = {
            rmse: "The primary scores tied. Lower RMSE determined the ranking.",
            absolute_bias: "The primary scores and RMSE tied. Lower absolute Bias determined the ranking.",
            method_id: "The primary scores, RMSE and absolute Bias tied. A stable method order determined the ranking."
        };
        for (const [item, entry] of advisory) {
            const line = $("<div class='mb-2'>").appendTo(host);
            const label = methods[entry.winner];
            if (entry.status === "recommended" && label) {
                $("<strong>").text(__("{0} · Recommended model: {1}", [item, __(label)])).appendTo(line);
                $("<p class='led-meta mb-1'>").text(__("Best among evaluated eligible models")).appendTo(line);
                const metric = entry.metric === "wape" ? __("WAPE") : __("MAE");
                const score = format(Number(entry.score)) + (entry.metric === "wape" ? "%" : "");
                $("<p class='led-meta mb-1'>").text(__("Ranking score: {0} {1} · {2} common periods · {3} daily pairs",
                    [metric, score, entry.common_periods, entry.pairs])).appendTo(line);
                if (!entry.tie_break) {
                    const alternativeScores = (entry.eligible_methods || []).filter(method => method !== entry.winner)
                        .map(method => entry.scores?.[method]?.[entry.metric])
                        .filter(value => value != null && Number.isFinite(Number(value))).map(Number);
                    const difference = Math.min(...alternativeScores) - Number(entry.score);
                    if (Number.isFinite(difference) && difference > 0) {
                        const margin = difference < 0.01 ? __("less than {0}", [format(0.01)]) : format(difference);
                        $("<p class='led-meta mb-1'>").text(entry.metric === "wape"
                            ? __("Next eligible model: {0} percentage points higher.", [margin])
                            : __("Next eligible score is {0} higher.", [margin])).appendTo(line);
                    }
                }
                if (entry.metric === "mae") $("<p class='led-meta mb-1'>").text(
                    __("WAPE is undefined because observed demand is zero. MAE is used for ranking.")).appendTo(line);
                if (ties[entry.tie_break]) $("<p class='led-meta mb-1'>").text(
                    __(ties[entry.tie_break]) + " " + __("A ranking tie does not establish greater forecast accuracy.")).appendTo(line);
            } else {
                $("<p class='led-meta mb-1'>").text(__("{0} · {1}", [item,
                    __(reasons[entry.reason] || "The evidence is unavailable for recommendation.")])).appendTo(line);
            }
            const excluded = Object.entries(entry.excluded_methods || {}).map(([method, reason]) =>
                __("{0} ({1})", [__(methods[method] || method), __(exclusions[reason] || "Could not be scored")]));
            if (excluded.length) $("<p class='led-meta text-muted mb-1'>").text(
                __("Excluded from the recommendation: {0}", [excluded.join(", ")])).appendTo(line);
        }
        const names = Object.keys(result.recommendation?.items || {});
        const winners = names.map(name => result.recommendation.items[name]?.winner);
        const unanimous = winners[0] && winners.every(winner => winner === winners[0]) ? winners[0] : null;
        if (!canGenerate() || !result.provenance || !result.name) return;
        const scope = result.provenance;
        const actions = $("<div class='led-toolbar'>").appendTo(host);
        const open = async (method, selectedItems, mode) => {
            const request = revision;
            await asset;
            if (request !== revision) return;
            window.ledPlanningUI.go("generate-forecast", {company: scope.company, items: selectedItems,
                method, settings: scope.settings, evaluation: result.name, mode, ...generationDates});
        };
        if (unanimous) {
            $("<button class='btn btn-primary btn-sm' type='button'>").text(__("Review recommended model")).appendTo(actions)
                .on("click", () => open(unanimous, scope.items, "recommended"));
        } else if (winners.some(Boolean) && names.length > 1) {
            $("<p class='led-meta'>").text(__("The items do not share one recommendation. Choose a method for the full selection or review one item.")).appendTo(host);
            const picker = selection(actions, "Item to review", names.map(name => [name, name]));
            $("<button class='btn btn-default btn-sm' type='button'>").text(__("Review selected item")).appendTo(actions)
                .on("click", () => {
                    const selected = picker.val();
                    return open(result.recommendation.items[selected]?.winner || scope.methods[0], [selected], "advisory");
                });
        }
    }

    function render(result) {
        chart?.destroy?.();
        chart = null;
        panel.empty();
        const summary = block("Historical comparison");
        $("<p class='led-meta'>").text(__("{0} to {1} · Valid periods {2} · Excluded {3}",
            [readableDate(result.range_start), readableDate(result.range_end), result.valid_period_count, result.excluded_periods.length])).appendTo(summary);
        if (result.provenance) {
            const {company, horizon, period_mode, gap_days, observed_through, lead_profiles} = result.provenance;
            const timing = period_mode === "calendar" ? __("Lead gap {0} days", [gap_days]) :
                __("{0} target days · Lead gap {1} days", [lead_profiles?.[0]?.[1] ?? horizon, gap_days]);
            $("<p class='led-meta text-muted'>").text(__("{0} · {1} · Certified through {2}",
                [company, timing, readableDate(observed_through)])).appendTo(summary);
        }
        if (result.warning) $("<p class='led-notice led-warning'>").text(__("Only one period was scored.")).appendTo(summary);
        if (result.excluded_periods.length) {
            const excluded = $("<details>").prop("open", !result.valid_period_count).appendTo(summary);
            $("<summary>").text(__("Excluded periods")).appendTo(excluded);
            const list = $("<ul>").appendTo(excluded);
            result.excluded_periods.forEach(period => {
                const reason = __(exclusions[period.reason] || "Excluded");
                const method = methods[period.method] ? `${__(methods[period.method])} · ` : "";
                $("<li>").text(`${readableDate(period.start)} – ${readableDate(period.end)} · ${method}${reason}`).appendTo(list);
            });
        }
        if (!result.valid_period_count) {
            if (Object.keys(result.recommendation?.items || {}).length) renderRecommendation(summary, result);
            else $("<p class='text-muted'>").text(__("No complete verified period could be scored.")).appendTo(summary);
            return;
        }

        renderRecommendation(block("Model recommendation"), result);
        const comparison = block("Method comparison");
        metricTable(comparison, result.item_metrics, result.method_behavior);
        const metricsHelp = $("<details>").appendTo(comparison);
        $("<summary>").text(__("How to read the metrics")).appendTo(metricsHelp);
        const help = $("<ul>").appendTo(metricsHelp);
        [
            "MAE is the average size of the daily error in stock units.",
            "RMSE gives larger daily errors more weight.",
            "WAPE shows total absolute error as a share of observed demand. It is unavailable when total demand is zero.",
            "Bias is the average forecast minus actual quantity. Positive bias indicates overforecasting."
        ].forEach(message => $("<li>").text(__(message)).appendTo(help));
        const priorBehaviors = Object.entries(result.method_behavior || {}).filter(([, profile]) => profile.pure === false);
        if (priorBehaviors.length || Object.keys(result.compatible_uom_metrics || {}).length) {
            const pooled = $("<details>").appendTo(comparison);
            $("<summary>").text(__("Stock unit totals and historical method details")).appendTo(pooled);
            if (Object.keys(result.compatible_uom_metrics || {}).length) {
                metricTable(pooled, result.compatible_uom_metrics, result.method_behavior);
            }
            priorBehaviors.forEach(([method, profile]) => {
                $("<p class='led-meta'>").text(__("{0} · {1} rows used a baseline · {2} rows continued with Weekday Mean",
                    [__(methods[method] || method), profile.counts.fallback || 0, profile.counts.recursive_extension || 0])).appendTo(pooled);
            });
        }

        const plot = block("Actual versus Forecast");
        const choices = $("<div class='led-fields'>").appendTo(plot);
        const item = selection(choices, "Finished item", Object.entries(result.stock_uom_by_item).map(([name, uom]) => [name, name + " · " + uom]));
        const method = selection(choices, "Method", Object.keys(result.item_metrics).map(name => [name, __(methods[name] || name)]));
        const period = selection(choices, "Evaluation period", result.periods.map(p => [p.origin, readableDate(p.start) + " – " + readableDate(p.end)]));
        const data = $("<div aria-live='polite'>").appendTo(plot);
        const view = revision;
        let seriesRevision = 0;

        async function showSeries(pageIndex = 0) {
            const request = ++seriesRevision;
            chart?.destroy?.();
            chart = null;
            data.text(__("Loading selected series…"));
            try {
                const selected = await frappe.xcall(api + ".get_series",
                    {name: result.name, item_code: item.val(), method: method.val(), origin: period.val(), page: pageIndex}, "GET");
                if (view !== revision || request !== seriesRevision) return;
                data.empty();
                if (!selected.rows.length) return data.text(__("No rows are available for this series."));
                const rows = selected.rows;
                if (selected.total > selected.page_size) {
                    const navigation = $("<nav class='led-toolbar' aria-label='Observed and forecast series pages'>").appendTo(data);
                    window.ledPlanningUI.pager(navigation, pageIndex + 1, selected.page_size, selected.total,
                        nextPage => showSeries(nextPage - 1));
                }
                const uom = selected.stock_uom;
                if (frappe.Chart) {
                    const host = $("<div class='led-chart'>").appendTo(data);
                    chart = new frappe.Chart(host[0], {type: "line", height: 225, animate: 0, disableEntryAnimation: 1,
                        axisOptions: {xIsSeries: 1, numberFormatter: value => quantityFormat.format(value)},
                        tooltipOptions: {formatTooltipY: value => quantityFormat.format(value)},
                        data: {labels: rows.map(r => shortDate(r.forecast_date)), datasets: [
                            {name: __("Actual"), values: rows.map(r => Number(r.actual))},
                            {name: __("Forecast"), values: rows.map(r => Number(r.forecast_qty))}
                        ]}});
                }
                const daily = $("<details>").prop("open", !chart).appendTo(data);
                $("<summary>").text(__("Daily quantities ({0})", [uom])).appendTo(daily);
                const body = table(daily, ["Date", "Forecast", "Observed", "Effective method", "Behavior"]);
                const pager = $("<div class='led-toolbar'>").appendTo(daily);
                const previous = $("<button class='btn btn-default btn-sm' type='button'>").text(__("Previous")).appendTo(pager);
                const count = $("<span class='text-muted'>").appendTo(pager);
                const next = $("<button class='btn btn-default btn-sm' type='button'>").text(__("Next")).appendTo(pager);
                let start = 0;
                function paint() {
                    body.empty();
                    rows.slice(start, start + 25).forEach(r => row(body, [readableDate(r.forecast_date), Number(r.forecast_qty), Number(r.actual),
                        __(methods[r.method] || r.method), __(behavior[r.phase] || "Unavailable")], [1, 2]));
                    previous.prop("disabled", start === 0);
                    next.prop("disabled", start + 25 >= rows.length);
                    count.text(__("{0}–{1} of {2}", [start + 1, Math.min(start + 25, rows.length), rows.length]));
                }
                previous.on("click", () => { start -= 25; paint(); });
                next.on("click", () => { start += 25; paint(); });
                paint();
            } catch {
                if (view === revision && request === seriesRevision) {
                    data.text(__("Selected series is unavailable."));
                    $("<button class='btn btn-default btn-sm ml-2' type='button'>").text(__("Retry")).appendTo(data)
                        .on("click", () => showSeries(pageIndex));
                }
            }
        }
        choices.on("change", "select", () => showSeries());
        showSeries();

        if (canGenerate() && result.provenance) {
            const footer = $("<div class='led-toolbar'>").appendTo(plot);
            $("<button class='btn btn-default btn-sm' type='button'>").text(__("Continue to forecast generation")).appendTo(footer)
                .on("click", async () => {
                    const selectedMethod = method.val();
                    await asset;
                    if (view !== revision) return;
                    window.ledPlanningUI.go("generate-forecast", {company: result.provenance.company,
                        items: result.provenance.items, method: selectedMethod, settings: result.provenance.settings,
                        evaluation: result.provenance.algorithm === "operational-forecast-v2" ? result.name : undefined,
                        ...generationDates});
                });
        }
    }

    async function run() {
        if (!frappe.user.has_role(["LED Demand Planner", "Manufacturing Manager", "System Manager"])) return;
        const isProfile = mode.val() === "profile";
        const args = {company: company.get_value(), items: items.get_value() || [], gap_days: Number(gap.get_value()),
            methods: methodChecks.filter(check => check.prop("checked")).map(check => check.val())};
        if (isProfile) {
            Object.assign(args, {period_mode: "profile", target_days: Number(targetDays.get_value()),
                evaluation_start: profileFrom.get_value(), evaluation_end: profileTo.get_value()});
        } else {
            Object.assign(args, {start_month: from.val(), end_month: to.val() || from.val()});
        }
        if (args.methods.includes("ppc_wls")) args.settings = {delta: Number(delta.get_value()),
            review_days: Number(review.get_value()), lead_days: Number(lead.get_value())};
        const request = ++revision;
        if (!args.company || !args.items.length || args.items.length > 3 || !args.methods.length) {
            status("Select a company, one to three items and at least one method.");
            return;
        }
        if (isProfile) {
            if (!day(args.evaluation_start) || !day(args.evaluation_end) || args.evaluation_end < args.evaluation_start ||
                    !Number.isInteger(args.target_days) || args.target_days < 1 || !Number.isInteger(args.gap_days) ||
                    args.gap_days < 0 || args.target_days + args.gap_days > 366) {
                status("Choose valid historical dates and a lead gap plus target duration of at most 366 days.");
                return;
            }
        } else if (!args.start_month || args.end_month < args.start_month) {
            status("Select valid historical months.");
            return;
        }
        status("Evaluating selected methods…");
        try {
            const result = await frappe.xcall(api + ".run", args);
            if (request === revision) render(result);
        } catch {
            if (request === revision) status("Evaluation failed. Check inputs and source access.");
        }
    }

    async function loadSaved(name) {
        const retrieval = ++revision;
        status("Loading evaluation…");
        try {
            const result = await frappe.xcall(api + ".get", {name}, "GET");
            if (retrieval === revision) render(result);
        } catch {
            if (retrieval === revision) status("Evaluation unavailable.");
        }
    }

    async function prior(start = 0) {
        const request = ++revision;
        status("Loading saved evaluations…");
        try {
            const records = await frappe.xcall(api + ".list_records", {start}, "GET");
            if (request !== revision) return;
            panel.empty();
            const saved = block("Saved evaluations");
            if (!records.length) $("<p class='text-muted'>").text(__("No saved evaluations are available on this page.")).appendTo(saved);
            records.forEach(record => {
                $("<button class='btn btn-default d-block mb-2' type='button'>").text(
                    __("{0} · {1} – {2}", [record.company, readableDate(record.range_start), readableDate(record.range_end)])
                ).appendTo(saved).on("click", () => loadSaved(record.name));
            });
            const bar = $("<div class='led-toolbar'>").appendTo(saved);
            if (start > 0) $("<button class='btn btn-default btn-sm' type='button'>").text(__("Previous")).appendTo(bar)
                .on("click", () => prior(start - 20));
            if (records.length === 20) $("<button class='btn btn-default btn-sm' type='button'>").text(__("Next")).appendTo(bar)
                .on("click", () => prior(start + 20));
        } catch {
            if (request === revision) status("Saved evaluations unavailable.");
        }
    }

    async function acceptContext() {
        generationDates = undefined;
        const name = frappe.get_route()[1];
        if (name) return loadSaved(name);
        const request = ++revision;
        try {
            await controlsReady;
            if (request !== revision || frappe.get_route()[0] !== "forecast-evaluation") return;
            const scope = window.ledPlanningUI.take("forecast-evaluation");
            if (!scope?.company) return;
            const requested = Array.isArray(scope.items) ? scope.items.slice(0, 3) : [];
            const [permitted, matching] = await Promise.all([
                getList("Company", {filters: {name: scope.company}, fields: ["name"], limit_page_length: 1}),
                requested.length ? getList("Item", {
                    filters: {name: ["in", requested], disabled: 0}, fields: ["name"], limit_page_length: 3
                }) : []
            ]);
            if (request !== revision) return;
            if (!permitted.length) return status("The linked scope is unavailable. Select a company and items.");
            company.set_input(permitted[0].name);
            items.set_value(matching.map(row => row.name));
            if (scope.mode === "profile") {
                const length = daysBetween(scope.forecast_from, scope.forecast_to);
                const lead = daysBetween(scope.planning_date, scope.forecast_from);
                if (length != null && length >= 0 && lead > 0 && length + lead <= 366) {
                    generationDates = {from_date: scope.forecast_from, to_date: scope.forecast_to};
                    mode.val("profile").trigger("change");
                    targetDays.set_input(length + 1);
                    gap.set_input(lead - 1);
                    details.prop("open", true);
                    profileFrom.set_input(day(scope.date_from) ? scope.date_from : "");
                    profileTo.set_input(day(scope.date_to) ? scope.date_to : "");
                }
            }
            if (scope.settings) {
                const {delta: width, review_days: reviewDays, lead_days: leadDays} = scope.settings;
                if ([0, 0.025, 0.05, 0.10].includes(width)) delta.set_input(width === 0.10 ? "0.10" : String(width));
                if (Number.isInteger(reviewDays)) review.set_input(reviewDays);
                if (Number.isInteger(leadDays)) lead.set_input(leadDays);
            }
            reset();
            if (matching.length !== requested.length) {
                status("Some linked items are unavailable. Review the scope before evaluating.");
            }
        } catch {
            if (request === revision) status("The linked scope is unavailable. Select a company and items.");
        }
    }

    wrapper.showEvaluation = acceptContext;
    $(wrapper).on("hide.ledEvaluation", reset);
    if (frappe.user.has_role(["LED Demand Planner", "Manufacturing Manager", "System Manager"])) {
        page.set_primary_action(__("Run Evaluation"), run);
        page.set_secondary_action(__("Saved evaluations"), () => prior());
    } else page.set_primary_action(__("Saved evaluations"), () => prior());
    reset();
};

frappe.pages["forecast-evaluation"].on_page_show = function (wrapper) {
    wrapper.showEvaluation?.();
};
