(() => {
    const route = "planning-dashboard";
    const method = "led_planning.adapters.planning_dashboard.get_view";
    const currentQueues = ["forecast_drafts", "approved_forecasts", "claim_attention", "native_requests"];
    const snapshotQueues = ["material_shortages", "uncovered"];
    const labels = {
        forecast_drafts: "Forecast drafts for review",
        approved_forecasts: "Approved forecasts",
        claim_attention: "Claims requiring attention",
        native_requests: "Linked material requests",
        material_shortages: "Material shortage lines",
        uncovered: "Uncovered purchase lines",
    };
    const recordTypes = new Set([
        "LED Forecast Version", "LED MRP Run", "LED Replenishment Claim", "Material Request",
    ]);
    const text = value => value == null || value === "" ? __("Not available") : String(value);
    const date = value => value ? frappe.datetime.str_to_user(String(value).slice(0, 10)) : __("Not available");
    const quantity = (value, uom) => value == null ? __("Not available") : [value, uom].filter(Boolean).join(" ");
    const dateRange = (start, end) => start && end ? __("From {0} to {1}", [date(start), date(end)]) : __("Not available");

    function action(parent, label, click, kind = "btn-default") {
        return $("<button type='button'>").addClass("btn btn-sm " + kind)
            .text(__(label)).on("click", click).appendTo(parent);
    }

    function record(parent, value, label) {
        if (!recordTypes.has(value?.doctype) || typeof value.name !== "string" || !value.name) return;
        action(parent, label || value.name, () => frappe.set_route("Form", value.doctype, value.name), "btn-link");
    }

    function panel(parent, title) {
        const section = $("<section class='led-panel'>").appendTo(parent);
        $("<h3>").text(__(title)).appendTo(section);
        return section;
    }

    function note(parent, message, error = false) {
        return $("<p class='led-dashboard-state'>").attr("role", error ? "alert" : "status")
            .text(__(message)).appendTo(parent);
    }

    function retryable(parent, response, emptyMessage, retry) {
        if (response?.state === "ready") return false;
        if (response?.state === "empty") {
            note(parent, emptyMessage);
        } else if (response?.state === "unavailable") {
            note(parent, response.message || "Unavailable for this scope. Try a narrower permitted selection.");
        } else {
            note(parent, response?.message || "Could not load this result.", true);
            if (retry) action(parent, "Retry", retry);
        }
        return true;
    }

    function inputSelect(parent, label) {
        const holder = $("<div class='frappe-control form-group'>").appendTo(parent);
        const id = "led-dashboard-" + label.toLowerCase().replaceAll(" ", "-");
        $("<label class='control-label'>").attr("for", id).text(__(label)).appendTo(holder);
        return $("<select class='form-control'>").attr("id", id).appendTo(holder);
    }

    function option(select, value, label) {
        $("<option>").val(value).text(label).appendTo(select);
    }

    function table(parent, headings) {
        const scroll = $("<div class='led-table-scroll' tabindex='0'>").attr("aria-label", __("Result rows")).appendTo(parent);
        const element = $("<table class='table table-sm led-table'>").appendTo(scroll);
        const header = $("<tr>").appendTo($("<thead>").appendTo(element));
        for (const entry of headings) $("<th scope='col'>").text(__(entry)).appendTo(header);
        return $("<tbody>").appendTo(element);
    }

    function cells(body, values) {
        const row = $("<tr>").appendTo(body);
        for (const value of values) $("<td>").text(text(value)).appendTo(row);
        return row;
    }

    function rowStatus(row, value) {
        $("<span class='led-status'>").text(text(value)).appendTo($("<td>").appendTo(row));
    }

    async function warehouseOptions(company, search) {
        if (!company) return [];
        const options = await frappe.db.get_link_options("Warehouse", search, {company, is_group: 0, disabled: 0}, 20);
        return options.map(entry => ({
            value: entry.value,
            label: frappe.utils.escape_html(entry.label || entry.value),
            description: frappe.utils.escape_html(entry.description || ""),
        }));
    }

    function mount(wrapper, ui) {
        const page = frappe.ui.make_app_page({parent: wrapper, title: __("Planning Dashboard"), single_column: true});
        page.wrapper.addClass("led-planning-desk");
        const root = $("<div class='led-planning-ui led-experience led-dashboard'>").appendTo(page.main);
        $("<p class='led-intro'>").text(__("Review forecast work, dated requirements, and linked material requests.")).appendTo(root);
        const filters = $("<section class='led-panel led-scope-panel'>").attr("aria-label", __("Planning Scope")).appendTo(root);
        const fields = $("<div class='led-fields'>").appendTo(filters);
        const company = ui.control(fields, scopeChanged, "dashboard_company", "Company", "Link", {options: "Company", reqd: 1});
        const workflow = ui.control(fields, scopeChanged, "dashboard_workflow", "Workflow", "Select", {options: "\nMM\nMTS"});
        const warehouses = ui.control(fields, scopeChanged, "dashboard_warehouses", "Planning Warehouses", "MultiSelectList", {
            get_data: search => warehouseOptions(company.get_value(), search),
        });
        const periodStart = ui.control(fields, scopeChanged, "dashboard_from", "Effective From", "Date");
        const periodEnd = ui.control(fields, scopeChanged, "dashboard_to", "Effective To", "Date");
        const runSelect = inputSelect(fields, "Saved Run");
        runSelect.prop("disabled", true);
        const runNote = $("<div class='led-scope-summary' aria-live='polite'>").appendTo(filters);

        const problems = window.ledProductionExceptions($("<div>").appendTo(root));
        const grid = $("<div class='led-dashboard-grid'>").appendTo(root);
        const current = panel(grid, "Current Work");
        const currentTotals = $("<div class='led-dashboard-totals'>").appendTo(current);
        const snapshot = panel(grid, "Selected Plan Snapshot");
        const snapshotTotals = $("<div class='led-dashboard-totals'>").appendTo(snapshot);

        const details = panel(root, "Work Requiring Attention").addClass("led-dashboard-detail");
        const detailToolbar = $("<div class='led-toolbar'>").appendTo(details);
        const queueSelect = inputSelect(detailToolbar, "Work Queue");
        const detailBody = $("<div aria-live='polite'>").appendTo(details);
        const outlook = panel(root, "Historical Demand and Forecast Outlook");
        const outlookFields = $("<div class='led-fields'>").appendTo(outlook);
        const item = ui.control(outlookFields, clearOutlook, "dashboard_item", "Item", "Link", {options: "Item"});
        const forecastSelect = inputSelect(outlookFields, "Approved Forecast");
        forecastSelect.on("change", clearOutlook);
        const forecastActions = $("<div>").appendTo(forecastSelect.parent());
        const grain = ui.control(outlookFields, clearOutlook, "dashboard_grain", "Period", "Select", {
            options: "Day\nWeek\nMonth", default: "Month",
        });
        const outlookStart = ui.control(outlookFields, clearOutlook, "outlook_from", "From", "Date");
        const outlookEnd = ui.control(outlookFields, clearOutlook, "outlook_to", "To", "Date");
        const outlookControls = $("<div class='led-toolbar'>").appendTo(outlook);
        const loadOutlook = action(outlookControls, "View Outlook", openOutlook);
        const chartBody = $("<div aria-live='polite'>").appendTo(outlook);

        let active = false;
        let lifecycleRevision = 0;
        let scopeRevision = 0;
        let detailRevision = 0;
        let outlookRevision = 0;
        let forecastRevision = 0;
        let previousCompany = "";
        let currentScope = null;
        let runReference = null;
        let runIntent = "";
        let scopeTimer = null;
        let updating = false;
        let charts = [];
        let outlookResult = null;
        let available = [];
        let inflight = 0;
        const waiting = [];
        const cards = new Map();
        const received = new Map();

        const currentTicket = ticket => active && ticket === scopeRevision;
        // Limit transport across scope changes as well as within one set of cards.
        function service(section, scope, ticket, pageNumber = 1, size = 25) {
            return new Promise(resolve => {
                waiting.push({section, scope, ticket, pageNumber, size, resolve});
                dispatch();
            });
        }

        function dispatch() {
            while (inflight < 2 && waiting.length) {
                const req = waiting.shift();
                if (!currentTicket(req.ticket)) {
                    req.resolve(null);
                    continue;
                }
                inflight++;
                frappe.xcall(method, {
                    section: req.section,
                    scope: JSON.stringify(req.scope),
                    page: req.pageNumber,
                    page_size: req.size,
                }, "GET").then(req.resolve, () => req.resolve({state: "error"})).finally(() => {
                    inflight--;
                    dispatch();
                });
            }
        }

        function resetCharts() {
            for (const chart of charts) chart.destroy?.();
            charts = [];
        }

        function clearOutlook() {
            outlookRevision++;
            outlookResult = null;
            resetCharts();
            chartBody.empty();
            note(chartBody, "Select an item, an approved forecast, and a date range.");
        }

        function invalidate() {
            scopeRevision++;
            detailRevision++;
            forecastRevision++;
            window.clearTimeout(scopeTimer);
            waiting.splice(0).forEach(request => request.resolve(null));
            clearOutlook();
        }

        function scopeChanged() {
            if (!active || updating) return;
            invalidate();
            const name = company.get_value();
            runIntent = "";
            if (previousCompany !== name) {
                previousCompany = name;
                if (name) problems.load(name);
                else problems.clear();
                // Clear the native selector before reading dependent fields.
                updating = true;
                Promise.resolve(warehouses.set_value([])).finally(() => {
                    updating = false;
                });
            }
            clearScope(name ? "Updating scope…" : "Select a company to view planning work.");
            scopeTimer = window.setTimeout(() => refresh(), 160);
        }

        function clearScope(message) {
            currentScope = null;
            runReference = null;
            available = [];
            cards.clear();
            received.clear();
            for (const element of [runSelect, queueSelect, forecastSelect]) element.empty().prop("disabled", true);
            loadOutlook.prop("disabled", true);
            runNote.empty();
            note(runNote, message);
            detailBody.empty();
            currentTotals.empty();
            snapshotTotals.empty();
            forecastActions.empty();
            forecastSelect.off(".ledDashboardForecast");
        }

        function dates(startField, endField) {
            const start = startField.get_value();
            const end = endField.get_value();
            return {start, end, valid: Boolean(start) === Boolean(end) && (!start || start <= end)};
        }

        function queueScope(section) {
            if (snapshotQueues.includes(section)) {
                // The effective date filter chooses the snapshot, not its component due dates.
                return {company: currentScope.company, workflow: currentScope.workflow,
                    warehouses: currentScope.warehouses, run_id: runReference.name};
            }
            const scope = {company: currentScope.company};
            if (["claim_attention", "native_requests"].includes(section) && currentScope.warehouses?.length)
                scope.warehouses = currentScope.warehouses;
            return scope;
        }

        function setRun(response) {
            runReference = response?.run_reference || null;
            runNote.empty();
            if (!runReference) {
                if (!(currentScope.workflow && currentScope.warehouses?.length)) {
                    note(runNote, "Choose a workflow and its planning warehouses to view a saved plan.");
                } else if (response?.run_state === "empty") {
                    note(runNote, "No compatible saved plan was found.");
                } else {
                    note(runNote, "Saved plan results are unavailable for this scope.");
                    if (runIntent) action(runNote, "Use Latest Compatible Run", () => refresh(""));
                }
                return;
            }
            $("<p>").appendTo(runNote).text(__("Plan as of {0} · Created {1} · {2}", [
                date(runReference.as_of_date), date(runReference.creation), runReference.workflow,
            ]));
            if (runReference.saved_at || runReference.saved_date) $("<p>").appendTo(runNote)
                .text(__("Saved {0}", [date(runReference.saved_at || runReference.saved_date)]));
            $("<p>").appendTo(runNote).text(__("Scope: {0}", [runReference.warehouses.join(", ")]));
            const receiving = runReference.purchase_warehouse || runReference.fg_warehouse;
            if (receiving) $("<p>").appendTo(runNote).text(__("Receiving warehouse: {0}", [receiving]));
            if (runReference.forecast_version) record(runNote, {doctype: "LED Forecast Version", name: runReference.forecast_version}, "Open Source Forecast");
            if (runReference.forecast_window?.start && runReference.forecast_window?.end) $("<p>").appendTo(runNote)
                .text(__("Forecast window: {0}", [dateRange(runReference.forecast_window.start, runReference.forecast_window.end)]));
            if (runReference.horizon_days != null) $("<p>").appendTo(runNote)
                .text(__("Planning horizon: {0} days", [runReference.horizon_days]));
            record(runNote, {doctype: "LED MRP Run", name: runReference.name}, "Open Run");
        }

        async function refresh(selectedRun = runIntent) {
            if (!active) return;
            runIntent = selectedRun;
            const name = company.get_value();
            if (!name) {
                invalidate();
                clearScope("Select a company to view planning work.");
                return;
            }
            invalidate();
            const ticket = scopeRevision;
            clearScope("Loading planning scope…");
            const windowValue = dates(periodStart, periodEnd);
            if (!windowValue.valid) {
                runNote.empty();
                note(runNote, "Enter a valid effective date range.", true);
                return;
            }
            const wh = warehouses.get_value() || [];
            const type = workflow.get_value();
            currentScope = {company: name, ...(wh.length ? {warehouses: wh} : {}),
                ...(type ? {workflow: type} : {}),
                ...(windowValue.start ? {window: {start: windowValue.start, end: windowValue.end}} : {})};
            const planScope = type && wh.length ? currentScope : {company: name};
            // Even a stale or denied selected run must not obscure authorized current work.
            const result = await service("overview", {...planScope, ...(selectedRun ? {run_id: selectedRun} : {})}, ticket);
            if (!currentTicket(ticket)) return;
            if (result?.state === "error") {
                runNote.empty();
                retryable(runNote, result, "", () => refresh(selectedRun));
                return;
            }
            setRun(result);
            if (runReference) runIntent = runReference.name;
            const allowed = new Set(Array.isArray(result?.sections) ? result.sections : []);
            available = [...currentQueues.filter(key => allowed.has(key)), ...(runReference ? snapshotQueues : [])];
            createCards(ticket);
            if (!available.some(key => currentQueues.includes(key))) note(currentTotals, "No current work queues are available for this scope.");
            if (!available.some(key => snapshotQueues.includes(key))) note(snapshotTotals, "No saved plan results are available for this scope.");
            if (!available.length) note(detailBody, "No work queues are available for this scope.");

            if (type && wh.length) loadRuns(ticket);
            if (allowed.has("demand_outlook") || allowed.has("approved_forecasts")) {
                loadOutlook.prop("disabled", false);
                option(forecastSelect, "", __("Choose an approved forecast"));
                forecastSelect.prop("disabled", false);
                action(forecastActions, "Load Approved Forecasts", () => loadForecastChoices(1), "btn-link");
                forecastSelect.off(".ledDashboardForecast").one("focus.ledDashboardForecast", () => loadForecastChoices(1));
            } else {
                chartBody.empty();
                note(chartBody, "Forecast outlook is unavailable for this scope.");
            }
        }

        async function loadRuns(ticket) {
            const requestedScope = currentScope;
            const response = await service("run_choices", requestedScope, ticket, 1, 50);
            if (!currentTicket(ticket)) return;
            runSelect.empty();
            option(runSelect, "", __("Latest compatible run"));
            const rows = response?.rows || [];
            const choices = [...rows];
            if (runReference && !rows.some(row => row.name === runReference.name)) choices.unshift(runReference);
            for (const row of choices) option(runSelect, row.name, `${row.name} · ${date(row.as_of_date)}`);
            runSelect.val(runReference?.name || "").prop("disabled", choices.length === 0);
            if (response?.state === "error") action(runNote, "Retry Run Choices", () => loadRuns(ticket));
            if (response?.count > rows.length) note(runNote, "Apply effective dates to narrow the list of saved runs.");
        }

        function createCards(ticket) {
            for (const section of available) {
                const parent = currentQueues.includes(section) ? currentTotals : snapshotTotals;
                const card = $("<div class='led-dashboard-metric'>").appendTo(parent);
                $("<span class='led-metric-caption'>").text(__(labels[section])).appendTo(card);
                const value = $("<output aria-live='polite'>").text(__("Loading…")).appendTo(card);
                const button = action(card, "Open Queue", () => {
                    if (received.get(section)?.state === "error") {
                        loadCard(section, scopeRevision);
                        return;
                    }
                    selectQueue(section);
                }, "btn-link");
                button.prop("disabled", true);
                cards.set(section, {value, button});
                option(queueSelect, section, __(labels[section]));
                loadCard(section, ticket);
            }
            queueSelect.prop("disabled", !available.length);
            if (available.length) {
                queueSelect.val(available[0]);
                note(detailBody, "Loading work queue…");
            }
        }

        async function loadCard(section, ticket) {
            const card = cards.get(section);
            card.value.text(__("Loading…"));
            card.button.prop("disabled", true);
            const response = await service(section, queueScope(section), ticket, 1, 5);
            if (!currentTicket(ticket)) return;
            const count = response?.count;
            const readable = ["ready", "empty"].includes(response?.state);
            card.value.text(readable && Number.isInteger(count) ? String(count)
                : response?.state === "error" ? __("Error") : __("Unavailable"));
            card.button.prop("disabled", !readable && response?.state !== "error")
                .text(response?.state === "error" ? __("Retry") : __("Open Queue"));
            received.set(section, response);
            if (queueSelect.val() === section && !detailBody.find("[data-full-queue]").length)
                renderQueue(section, response);
        }

        function selectQueue(section) {
            if (!available.includes(section)) return;
            queueSelect.val(section);
            openQueue(1);
        }

        async function openQueue(pageNumber) {
            const section = queueSelect.val();
            if (!available.includes(section)) return;
            const attempt = ++detailRevision;
            const ticket = scopeRevision;
            detailBody.empty().append($("<span hidden data-full-queue>"));
            note(detailBody, "Loading work queue…");
            const response = await service(section, queueScope(section), ticket, pageNumber);
            if (!currentTicket(ticket) || attempt !== detailRevision || queueSelect.val() !== section) return;
            renderQueue(section, response, pageNumber);
        }

        function renderQueue(section, response, pageNumber) {
            detailBody.empty();
            if (pageNumber) detailBody.append($("<span hidden data-full-queue>"));
            if (retryable(detailBody, response, "No matching records in this scope.", () => openQueue(pageNumber || 1))) return;
            const dated = snapshotQueues.includes(section);
            if (dated && runReference)
                note(detailBody, __("Saved plan {0} as of {1}.", [runReference.name, date(runReference.as_of_date)]));
            else if (response.retrieved_at)
                note(detailBody, __("Current record states read at {0}.", [response.retrieved_at]));

            if (section === "forecast_drafts" || section === "approved_forecasts") renderForecasts(response.rows);
            else if (section === "material_shortages" || section === "uncovered") {
                renderMaterials(section, response.rows);
                if (section === "uncovered" && runReference?.workflow === "MTS" && response.replenishment_proposals?.length) {
                    const supporting = $("<details>").appendTo(detailBody);
                    $("<summary>").text(__("Proposed New Replenishment")).appendTo(supporting);
                    const proposals = table(supporting, ["Finished Item", "Required", "Proposed Quantity", "State"]);
                    for (const proposal of response.replenishment_proposals) {
                        const row = cells(proposals, [proposal.item_code, date(proposal.required_date)]);
                        $("<td class='led-number'>").text(quantity(proposal.quantity, proposal.uom)).appendTo(row);
                        rowStatus(row, proposal.status);
                    }
                }
            }
            else if (section === "claim_attention") renderClaims(response.rows);
            else renderRequests(response.rows, response.groups);

            if (pageNumber) ui.pager(detailBody, pageNumber, 25, response.count, openQueue);
            else if (Number.isInteger(response.count) && response.count > (response.rows || []).length)
                action(detailBody, "View Full Queue", () => openQueue(1));
        }

        function renderForecasts(rows = []) {
            const body = table(detailBody, ["Forecast Version", "Origin", "Covered Dates", "Status", "Eligibility"]);
            for (const forecast of rows) {
                const row = cells(body, []);
                record($("<td>").appendTo(row), {doctype: "LED Forecast Version", name: forecast.name});
                $("<td>").text(date(forecast.forecast_origin)).appendTo(row);
                $("<td>").text(dateRange(forecast.coverage_start, forecast.coverage_end)).appendTo(row);
                rowStatus(row, forecast.status);
                $("<td>").text(forecast.eligibility || (forecast.status === "Approved" ? __("Verify in Planning") : __("Review Draft"))).appendTo(row);
            }
        }

        function renderMaterials(section, rows = []) {
            const shortage = section === "material_shortages";
            const headings = shortage ? ["Item", "Required", "Release", "Gross", "Allocated", "Net Shortage", "State", "Saved Run"]
                : ["Item", "Required", "Release", "Uncovered", "State", "Saved Run"];
            const body = table(detailBody, headings);
            for (const entry of rows) {
                const row = cells(body, [entry.item_code, date(entry.required_date), date(entry.release_date)]);
                for (const key of shortage ? ["gross_qty", "allocated_qty", "net_qty"] : ["outstanding_qty"])
                    $("<td class='led-number'>").text(quantity(entry[key], entry.uom)).appendTo(row);
                rowStatus(row, entry.status);
                record($("<td>").appendTo(row), {doctype: "LED MRP Run", name: runReference?.name}, "Open Run");
            }
        }

        function renderClaims(rows = []) {
            const body = table(detailBody, ["Claim", "Item", "Warehouse", "Required", "Covered", "Reason",
                "Claim State", "Native Request", "Native Status"]);
            for (const claim of rows) {
                const row = cells(body, []);
                record($("<td>").appendTo(row), {doctype: "LED Replenishment Claim", name: claim.name});
                for (const value of [claim.item_code, claim.warehouse, date(claim.required_date)])
                    $("<td>").text(text(value)).appendTo(row);
                $("<td class='led-number'>").text(quantity(claim.covered_qty, claim.uom)).appendTo(row);
                $("<td>").text(text(claim.reason)).appendTo(row);
                rowStatus(row, claim.state);
                record($("<td>").appendTo(row), claim.request);
                rowStatus(row, claim.request?.status);
            }
        }

        function renderRequests(rows = [], groups = []) {
            const states = {0: __("Draft"), 1: __("Submitted"), 2: __("Cancelled")};
            if (groups.length) {
                const summary = $("<div class='led-toolbar led-native-groups'>").appendTo(detailBody);
                for (const group of groups) $("<span class='led-status'>").text(__("{0} · {1} · {2}: {3}", [
                    text(group.request_type), text(states[group.docstatus]), text(group.status), text(group.count),
                ])).appendTo(summary);
            }
            const body = table(detailBody, ["Material Request", "Type", "Required", "Document State", "Native Status"]);
            for (const req of rows) {
                const row = cells(body, []);
                record($("<td>").appendTo(row), req);
                $("<td>").text(text(req.request_type)).appendTo(row);
                $("<td>").text(date(req.date)).appendTo(row);
                rowStatus(row, states[req.docstatus]);
                rowStatus(row, req.status);
            }
        }

        async function loadForecastChoices(pageNumber) {
            if (!currentScope) return;
            const ticket = scopeRevision;
            const request = ++forecastRevision;
            const selected = forecastSelect.val();
            const response = await service("approved_forecasts", {company: currentScope.company}, ticket, pageNumber, 25);
            if (!currentTicket(ticket) || request !== forecastRevision) return;
            forecastActions.empty();
            if (retryable(forecastActions, response, "No approved forecasts are available.", () => loadForecastChoices(pageNumber))) return;
            forecastSelect.empty();
            option(forecastSelect, "", __("Choose an approved forecast"));
            for (const entry of response.rows)
                option(forecastSelect, entry.name, `${entry.name} · ${date(entry.forecast_origin)}`);
            if (response.rows.some(entry => entry.name === selected)) forecastSelect.val(selected);
            else if (selected) clearOutlook();
            ui.pager(forecastActions, pageNumber, 25, response.count, loadForecastChoices);
        }

        async function openOutlook() {
            if (!currentScope) return;
            const interval = dates(outlookStart, outlookEnd);
            const itemCode = item.get_value();
            const version = forecastSelect.val();
            if (!(interval.valid && interval.start && itemCode && version)) {
                chartBody.empty();
                note(chartBody, "Choose an item, an approved forecast, and a valid date range.", true);
                return;
            }
            const ticket = scopeRevision;
            const request = ++outlookRevision;
            resetCharts();
            chartBody.empty();
            note(chartBody, "Loading demand and forecast…");
            const response = await service("demand_outlook", {
                company: currentScope.company, item_code: itemCode, forecast_version: version,
                grain: grain.get_value() || "Month", window: {start: interval.start, end: interval.end},
            }, ticket);
            if (!currentTicket(ticket) || request !== outlookRevision) return;
            chartBody.empty();
            if (retryable(chartBody, response, "No observations or forecast values are available for these dates.", openOutlook)) return;
            outlookResult = response;
            renderOutlook();
        }

        function renderOutlook() {
            resetCharts();
            chartBody.empty();
            const response = outlookResult;
            if (!response) return;
            note(chartBody, __("Certified through {0} · Forecast origin {1} · Forecast coverage {2} · Unit {3}", [
                date(response.certified_through), date(response.forecast_origin),
                dateRange(response.coverage_start, response.coverage_end), text(response.uom),
            ]));
            record(chartBody, response.drill_down, "Open Forecast Version");
            const series = Array.isArray(response.series) ? response.series : response.rows || [];
            if (frappe.Chart) {
                const container = $("<div class='led-outlook-charts'>").appendTo(chartBody);
                for (const [key, label] of [["actual", "Certified Demand"], ["forecast", "Forecast"]]) {
                    // Frappe chart normalizes invalid values to zero. Plot only periods that have a verified value.
                    const known = series.filter(row => row[key] != null && Number.isFinite(Number(row[key])));
                    if (!known.length) continue;
                    const section = $("<section>").appendTo(container);
                    $("<h4>").text(__(label)).appendTo(section);
                    if (known.length < series.length) note(section, "Only periods with known values are charted.");
                    const target = $("<div class='led-chart'>").appendTo(section);
                    const nativeColor = getComputedStyle(root[0])
                        .getPropertyValue(key === "actual" ? "--blue-500" : "--green-500").trim();
                    charts.push(new frappe.Chart(target[0], {
                        data: {labels: known.map(row => frappe.utils.escape_html(String(row.period))),
                            datasets: [{name: __(label), values: known.map(row => Number(row[key]))}]},
                        type: "bar", height: 175, ...(nativeColor ? {colors: [nativeColor]} : {}),
                    }));
                }
            }
            const detail = $("<details open>").appendTo(chartBody);
            $("<summary>").text(__("Period Values and Coverage")).appendTo(detail);
            const values = $("<div>").appendTo(detail);
            renderOutlookTable(values, series, response.uom, 1);
        }

        function renderOutlookTable(target, series, uom, pageNumber) {
            target.empty();
            const pageSize = 25;
            const body = table(target, ["Period", "Certified Demand", "History Coverage", "Forecast", "Forecast Coverage"]);
            for (const row of series.slice((pageNumber - 1) * pageSize, pageNumber * pageSize)) {
                const tr = cells(body, [row.period]);
                $("<td class='led-number'>").text(quantity(row.actual, uom)).appendTo(tr);
                rowStatus(tr, row.actual_coverage);
                $("<td class='led-number'>").text(quantity(row.forecast, uom)).appendTo(tr);
                rowStatus(tr, row.forecast_coverage);
            }
            ui.pager(target, pageNumber, pageSize, series.length, next => renderOutlookTable(target, series, uom, next));
        }

        queueSelect.on("change", () => {
            const key = queueSelect.val();
            detailRevision++;
            if (received.has(key)) renderQueue(key, received.get(key));
            else openQueue(1);
        });
        runSelect.on("change", () => refresh(runSelect.val()));
        page.set_primary_action(__("Refresh"), () => {
            if (company.get_value()) problems.load(company.get_value(), {fresh: true});
            refresh();
        });

        return {
            async show() {
                active = true;
                const lifecycle = ++lifecycleRevision;
                const options = ui.take(route);
                updating = true;
                try {
                    const preferred = options.company || company.get_value() || frappe.defaults.get_user_default("Company");
                    if (preferred) await company.set_value(preferred);
                    if (!active || lifecycle !== lifecycleRevision) return;
                    previousCompany = company.get_value();
                    if (options.warehouses?.length) await warehouses.set_value(options.warehouses);
                } finally {
                    if (lifecycle === lifecycleRevision) updating = false;
                }
                if (active && lifecycle === lifecycleRevision) {
                    if (company.get_value()) problems.load(company.get_value());
                    refresh();
                }
            },
            hide() {
                active = false;
                lifecycleRevision++;
                updating = false;
                invalidate();
            },
        };
    }

    frappe.pages[route].on_page_load = function (wrapper) {
        frappe.require(["led_planning_ui", "led_production_ui", "led_production_exceptions"].map(name => `/assets/led_planning/js/${name}.js`)).then(() => {
            if (wrapper.ledDashboard) return;
            if (!window.ledPlanningUI || !window.ledProductionExceptions) {
                const errorPage = frappe.ui.make_app_page({parent: wrapper, title: __("Planning Dashboard"), single_column: true});
                note(errorPage.main, "The dashboard controls could not load. Refresh Desk to retry.", true);
                return;
            }
            wrapper.ledDashboard = mount(wrapper, window.ledPlanningUI);
            $(wrapper).on("hide.ledPlanningDashboard", () => wrapper.ledDashboard.hide());
            if (frappe.get_route()[0] === route) wrapper.ledDashboard.show();
        });
    };
    frappe.pages[route].on_page_show = function (wrapper) {
        wrapper.ledDashboard?.show();
    };
})();
