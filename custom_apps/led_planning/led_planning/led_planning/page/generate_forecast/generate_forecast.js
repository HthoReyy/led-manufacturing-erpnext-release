frappe.pages["generate-forecast"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Generate Forecast"), single_column: true});
    const api = "led_planning.adapters.forecast_generation";
    const asset = frappe.require("/assets/led_planning/js/led_planning_ui.js");
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    const filters = $("<section class='led-panel'>").appendTo(root);
    const form = $("<div class='led-fields'>").appendTo(filters);
    const availability = $("<p class='led-meta text-muted' aria-live='polite'>").appendTo(filters);
    const duration = $("<p class='led-meta' aria-live='polite'>").appendTo(filters);
    const advice = $("<section aria-live='polite'>").appendTo(filters);
    const advanced = $("<details>").appendTo(filters);
    $("<summary>").text(__("Advanced Details")).appendTo(advanced);
    const tuning = $("<div class='led-fields'>").appendTo(advanced);
    const lineage = $("<div>").appendTo(advanced);
    const panel = $("<section aria-live='polite'>").appendTo(root);
    const methods = {seasonal_naive: "Seasonal Naive", weekday_mean: "Weekday Mean", ols: "OLS", wls: "WLS", ppc_wls: "PPC-WLS"};
    const quantityFormat = new Intl.NumberFormat(undefined, {maximumFractionDigits: 2});
    const dateFormat = new Intl.DateTimeFormat(undefined, {month: "short", day: "numeric", timeZone: "UTC"});
    const longDateFormat = new Intl.DateTimeFormat(undefined, {year: "numeric", month: "short", day: "numeric", timeZone: "UTC"});
    const quantity = value => quantityFormat.format(Number(value));
    let token;
    let chart;
    let evaluationContext;
    let compatibleContext;
    let datesEdited = false;
    let settingDates = false;
    let settingScope = false;
    let linkedSettings = false;
    let revision = 0;
    let historyRevision = 0;
    let handoffRevision = 0;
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
    const dayMilliseconds = 86400000;
    function isoDay(value) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(value || "")) return null;
        const date = new Date(value);
        return Number.isFinite(date.valueOf()) && date.toISOString().slice(0, 10) === value ? date : null;
    }
    function daysBetween(first, last) {
        const start = isoDay(first), end = isoDay(last);
        return start && end ? (end - start) / dayMilliseconds : null;
    }
    function shiftDay(value, days) {
        const day = isoDay(value);
        return day ? new Date(day.valueOf() + days * dayMilliseconds).toISOString().slice(0, 10) : null;
    }
    function rangeText(first, last) {
        return __("{0} to {1}", [longDateFormat.format(new Date(first)), longDateFormat.format(new Date(last))]);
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
    const from = control(form, "from_date", "From Date", "Date", {reqd: 1, change: dateChanged});
    const to = control(form, "to_date", "To Date", "Date", {reqd: 1, change: dateChanged});
    const monthLabel = $("<label class='control-label'>").text(__("Fill dates from a month (optional)")).appendTo(advanced);
    const month = $("<input class='form-control' type='month' name='forecast_month'>").appendTo(monthLabel);
    const method = selection(form, "Forecasting Method").attr("required", true);
    Object.entries(methods).forEach(([value, label]) => option(method, value, __(label)));
    method.val("weekday_mean");

    const delta = control(tuning, "delta", "PPC width (δ)", "Select", {options: "0\n0.025\n0.05\n0.10", default: "0.05"});
    const review = control(tuning, "review_days", "Review period (days)", "Int", {default: 7});
    const lead = control(tuning, "lead_days", "Lead time (days)", "Int", {default: 7});
    $("<p class='led-meta text-muted'>").text(__("Compatible evaluation references are available after generation.")).appendTo(advanced);
    form.add(tuning).on("input", "input", event => {
        if (event.target === from.$input?.[0] || event.target === to.$input?.[0]) dateChanged();
        else invalidate();
    });
    month.on("change", () => {
        const first = month.val() + "-01";
        if (!isoDay(first)) return;
        const next = new Date(first);
        next.setUTCMonth(next.getUTCMonth() + 1);
        setDates(first, shiftDay(next.toISOString().slice(0, 10), -1), true);
    });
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
        compatibleContext = null;
        page.clear_secondary_action();
        clearResult();
        showRange();
        showAdvice();
    }
    function inputChanged() {
        if (settingScope) return;
        invalidate();
        tuning.toggle(method.val() === "ppc_wls");
        updateHistory();
    }
    function dateChanged() {
        if (settingDates) return;
        datesEdited = true;
        month.val("");
        invalidate();
    }
    function setDates(first, last, edited = false) {
        settingDates = true;
        from.set_input(first);
        to.set_input(last);
        settingDates = false;
        if (edited) datesEdited = true;
        invalidate();
    }
    function currentRange() {
        return {first: from.get_value(), last: to.get_value()};
    }
    function showRange() {
        const {first, last} = currentRange();
        const requested = daysBetween(first, last);
        const coverage = daysBetween(history?.coverage_end, last);
        duration.empty();
        if (requested === null || requested < 0) return;
        duration.text(__("Requested period: {0} days", [requested + 1]));
        if (coverage > 0 && coverage <= 366) {
            duration.append(document.createTextNode(__(" · Full coverage from the certified origin: {0} days", [coverage])));
        }
    }
    function selectedSettings() {
        return method.val() === "ppc_wls" || linkedSettings ? {delta: Number(delta.get_value()),
            review_days: Number(review.get_value()), lead_days: Number(lead.get_value())} : undefined;
    }
    function evaluationFit() {
        const provenance = evaluationContext?.provenance;
        if (!provenance || provenance.company !== company.get_value()) return null;
        const selected = [...(items.get_value() || [])].sort();
        const source = [...(provenance.items || [])].sort();
        if (!selected.some(item => source.includes(item))) return null;
        const {first, last} = currentRange();
        const leadDays = daysBetween(history?.coverage_end, first);
        const days = daysBetween(first, last);
        const profile = provenance.lead_profiles;
        const sameItems = selected.length === source.length && selected.every((item, index) => item === source[index]);
        const sameProfile = leadDays > 0 && days >= 0 && Array.isArray(profile) && profile.length === 1 &&
            profile[0][0] === leadDays && profile[0][1] === days + 1;
        const winners = selected.map(item => evaluationContext.recommendation?.items?.[item]?.winner);
        const unanimous = winners[0] && winners.every(winner => winner === winners[0]) ? winners[0] : null;
        const compatible = sameItems && sameProfile && compatibleContext === evaluationContext.name;
        return {selected, sameItems, sameProfile, compatible, unanimous};
    }
    function offerEvaluation() {
        const {first, last} = currentRange();
        const origin = history?.coverage_end;
        const leadDays = daysBetween(origin, first);
        const days = daysBetween(first, last);
        const companyName = company.get_value(), itemSelection = items.get_value() || [];
        if (!companyName || !itemSelection.length || leadDays <= 0 || days < 0 || days === null || leadDays + days > 366) return;
        const source = evaluationContext?.provenance?.company === companyName ? evaluationContext : null;
        window.ledPlanningUI.go("forecast-evaluation", {company: companyName, items: itemSelection,
            mode: "profile", forecast_from: first, forecast_to: last, planning_date: origin,
            date_from: source?.range_start, date_to: source?.range_end, settings: selectedSettings() || source?.provenance?.settings});
    }
    function showAdvice(failed = false) {
        advice.empty();
        const fit = evaluationFit();
        if (!fit && !failed) return;
        if (fit) {
            const recommendations = fit.selected.flatMap(item => {
                const winner = evaluationContext.recommendation?.items?.[item]?.winner;
                return Object.hasOwn(methods, winner) ? [__("{0}: {1}", [item, __(methods[winner])])] : [];
            });
            const label = fit.compatible ? __("Compatible evaluation") :
                __("Historical advice only · Compatibility has not been verified");
            $("<p class='led-meta'>").text(recommendations.length ? label + " · " + recommendations.join(" · ") :
                __("No recommendation is available for the selected items.")).appendTo(advice);
            if (!fit.sameItems || !fit.sameProfile) {
                $("<p class='text-muted'>").text(!fit.sameItems ?
                    __("The evaluation covers a different item selection.") :
                    __("The evaluation uses a different lead profile.")).appendTo(advice);
            } else if (fit.compatible && fit.unanimous === method.val()) {
                const name = evaluationContext.name;
                button(advice, "Use recommended model", () => generate(name, "recommended"));
            } else if (fit.unanimous && fit.unanimous !== method.val()) {
                button(advice, "Preview recommended method", () => {
                    method.val(fit.unanimous);
                    inputChanged();
                    return generate();
                });
            }
        }
        if (failed) $("<p class='led-notice led-warning'>").text(
            __("The linked evaluation or recommendation is unavailable for these inputs.")).appendTo(advice);
        const {first, last} = currentRange();
        if (daysBetween(history?.coverage_end, first) > 0 && daysBetween(first, last) >= 0 && isoDay(last) &&
                daysBetween(history.coverage_end, last) <= 366) {
            button(advice, "Run compatible evaluation", offerEvaluation);
        }
        button(advice, "Continue with manual selection", () => generate());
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
                if (!datesEdited && isoDay(history.coverage_end) && isoDay(history.business_date)) {
                    const first = shiftDay(history.business_date, 1);
                    const max = shiftDay(history.coverage_end, 366);
                    if (history.coverage_end <= history.business_date && first <= max) {
                        const proposed = shiftDay(first, 27);
                        setDates(first, proposed < max ? proposed : max);
                    } else {
                        setDates("", "");
                        availability.append(document.createTextNode(__(" · No future range is available within the coverage limit.")));
                    }
                } else {
                    showRange();
                    showAdvice();
                }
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
        } else {
            $("<p class='text-muted'>").text(__("No compatible evaluation is available.")).appendTo(lineage);
        }

        const card = $("<section class='led-panel'>").appendTo(panel);
        $("<h3>").text(rangeText(scope.from, scope.to)).appendTo(card);
        $("<p class='led-meta'>").text(__("Requested period: {0} days · Full coverage: {1} days ({2})", [
            result.requested_days ?? daysBetween(scope.from, scope.to) + 1, scope.horizon,
            rangeText(result.coverage_start, scope.to)] )).appendTo(card);
        $("<p class='led-meta'>").text(result.decision?.mode === "recommended" ?
            __("Recommended model selected: {0}", [__(methods[scope.method])]) :
            __("Manual selection: {0}", [__(methods[scope.method])])).appendTo(card);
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

    async function generate(evaluation, selectionMode = "manual") {
        if (saving) return;
        invalidate();
        const request = revision;
        const {first, last} = currentRange();
        const args = {company: company.get_value(), items: items.get_value(), from_date: first,
            to_date: last, method: method.val(), selection_mode: selectionMode};
        if (!args.company || !args.items?.length || args.items.length > 3 || !isoDay(first) || !isoDay(last)) {
            status("Select a company, one to three items, a From Date and a To Date.");
            return;
        }
        if (first > last) return status("To Date must be on or after From Date.");
        if (history) {
            if (first <= history.business_date || first <= history.coverage_end) {
                return status("From Date must be after the business date and the certified origin.");
            }
            if (daysBetween(history.coverage_end, last) > 366) {
                return status("To Date exceeds 366 days of full coverage from the certified origin.");
            }
        }
        const settings = selectedSettings();
        if (settings) args.settings = settings;
        if (evaluation) args.optional_evaluation = evaluation;
        status("Generating forecast…");
        try {
            const result = await frappe.xcall(api + ".preview", args);
            if (request !== revision) return;
            if (evaluationContext && result.compatible_evaluations?.includes(evaluationContext.name)) {
                compatibleContext = evaluationContext.name;
            }
            render(result, evaluation);
            token = result.preview_token;
            showAdvice();
            page.set_secondary_action(__("Save Draft"), () => save(request));
        } catch {
            if (request === revision) {
                token = null;
                status("Forecast unavailable. Check the selected dates, method and verified demand history.");
                if (evaluation) showAdvice(true);
            }
        }
    }

    wrapper.showGeneration = async () => {
        const handoff = ++handoffRevision;
        const request = ++revision;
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
            evaluationContext = null;
            settingScope = true;
            company.set_input(permitted[0].name);
            items.set_value(matching.map(row => row.name));
            month.val("");
            datesEdited = false;
            if (Object.hasOwn(methods, scope.method)) method.val(scope.method);
            linkedSettings = Boolean(scope.settings);
            if (scope.settings) {
                const {delta: width, review_days: interval, lead_days: leadTime} = scope.settings;
                if ([0, 0.025, 0.05, 0.10].includes(width)) delta.set_input(width === 0.10 ? "0.10" : String(width));
                if (Number.isInteger(interval)) review.set_input(interval);
                if (Number.isInteger(leadTime)) lead.set_input(leadTime);
            }
            settingScope = false;
            historyKey = null;
            const first = scope.from_date || scope.forecast_from || scope.date_from;
            const last = scope.to_date || scope.forecast_to || scope.date_to;
            setDates(isoDay(first) && isoDay(last) ? first : "", isoDay(first) && isoDay(last) ? last : "",
                Boolean(isoDay(first) && isoDay(last)));
            inputChanged();
            if (matching.length !== requested.length) status("Some linked items are unavailable. Review the selection before generating.");
            if (!scope.evaluation) return;
            // Fetch the source under current permissions. Route state is only a hint.
            const selectedScope = JSON.stringify([company.get_value(), [...(items.get_value() || [])].sort(), method.val()]);
            const evaluation = await frappe.xcall("led_planning.adapters.forecast_evaluation.get", {name: scope.evaluation}, "GET")
                .catch(() => null);
            if (handoff !== handoffRevision || frappe.get_route()[0] !== "generate-forecast" ||
                    selectedScope !== JSON.stringify([company.get_value(), [...(items.get_value() || [])].sort(), method.val()])) return;
            if (evaluation?.provenance?.company === company.get_value()) {
                evaluationContext = evaluation;
                showAdvice();
            }
        } catch {
            if (request === revision) status("The linked scope is unavailable. Select a company and items.");
        }
    };
    $(wrapper).on("hide.ledGeneration", () => {
        handoffRevision++;
        evaluationContext = null;
        historyKey = null;
        history = null;
        historyRevision++;
        invalidate();
    });
    page.set_primary_action(__("Generate Forecast"), () => generate());
    tuning.hide();
};

frappe.pages["generate-forecast"].on_page_show = function (wrapper) {
    wrapper.showGeneration?.();
};
