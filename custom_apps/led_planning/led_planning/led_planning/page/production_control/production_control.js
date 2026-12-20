frappe.pages["production-control"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Production Control"), single_column: true});
    const assets = frappe.require(["led_planning_ui", "led_production_ui", "led_production_replan"].map(name => `/assets/led_planning/js/${name}.js`));
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    const orders = $("<div>").appendTo(root);
    const plans = $("<div aria-live='polite'>").appendTo(root);
    const fields = $("<div class='led-fields'>").appendTo(orders);
    const notices = $("<p class='led-notice' aria-live='polite'>").appendTo(orders);
    const operational = $("<section>").appendTo(orders);
    const capacity = $("<section>").appendTo(orders);
    const esc = value => frappe.utils.escape_html(String(value ?? ""));
    const unavailable = () => __("Unavailable");
    const display = value => value == null || value === "" ? unavailable() : String(value);
    const planner = frappe.user.has_role("LED Production Planner");
    const decides = planner || frappe.user.has_role("LED Production Manager");
    const seesCost = ["System Manager", "Manufacturing Manager", "LED Production Manager"].some(role => frappe.user.has_role(role));
    const hasComparison = frappe.session.user === "Administrator" || [
        "System Manager", "Manufacturing Manager", "Manufacturing User", "LED Production Planner", "LED Production Manager",
    ].some(role => frappe.user.has_role(role));
    // The five questions of the page. Each one is a filter over the same result.
    const questions = [
        ["can_start", "Can run now", row => row.can_start_now],
        ["waiting", "Waiting for delivery", row => row.material_state === "Awaiting Receipt"],
        ["short", "Short of material", row => ["Awaiting Receipt", "Shortage"].includes(row.material_state)],
        ["late", "Late or at risk", row => ["Late", "At Risk"].includes(row.schedule_state)],
        ["review", "Needs review", row => row.material_state === "Needs Review"],
    ];

    let revision = 0;
    let initialized = false;
    let filter = "";
    let selected = "";
    let ui, replan;
    const company = control(fields, "company", "Company", "Link", {options: "Company", reqd: 1, change: refresh});
    const from = control(fields, "from_date", "From date", "Date", {change: refresh});
    const to = control(fields, "to_date", "To date", "Date", {change: refresh});
    const status = control(fields, "status", "Work Order status", "Select",
        {options: "\nDraft\nNot Started\nIn Process\nStock Reserved\nStock Partially Reserved\nStopped", change: refresh});
    const invalidateComparison = hasComparison ? addComparison() : () => {};

    page.set_primary_action(__("Refresh"), () => open());
    $(wrapper).off(".ledProductionControl")
        .on("hide.ledProductionControl", () => { revision++; replan?.leave(); invalidateComparison(); })
        .on("show.ledProductionControl", () => { if (initialized) open(); });
    const preferredCompany = frappe.defaults.get_default("company");
    Promise.all([assets, preferredCompany ? company.set_value(preferredCompany) : null])
        .catch(() => {})
        .then(() => {
            ui = window.ledProductionUI;
            if (!ui) {
                notices.text(__("The page controls could not load. Refresh Desk to retry."));
                return;
            }
            replan = window.ledProductionReplan(plans, {company: () => company.get_value(), back: () => frappe.set_route("production-control")});
            initialized = true;
            open();
        });

    /** production-control / replan [plan] | order NAME | day DATE | show FILTER */
    async function open() {
        const [, view, value] = frappe.get_route();
        const planning = view === "replan" && decides;
        orders.toggle(!planning);
        plans.toggle(planning);
        if (planning) {
            revision++;
            if (value) replan.show(value);
            else if (company.get_value()) replan.open();
            else plans.empty().append($("<p class='led-notice'>").text(__("Select a Company in Production Control first.")));
            return;
        }
        replan.leave();
        selected = view === "order" ? value : "";
        filter = view === "show" && questions.some(([key]) => key === value) ? value : view === "order" ? "" : filter;
        if (view === "day") {
            initialized = false;  // Two date changes are one request.
            await Promise.all([from.set_value(value), to.set_value(value)]).catch(() => {});
            initialized = true;
        }
        load();
    }

    function control(parent, fieldname, label, fieldtype, properties = {}) {
        return frappe.ui.form.make_control({parent: $("<div>").appendTo(parent), render_input: true,
            df: {fieldname, label: __(label), fieldtype, ...properties}});
    }

    function refresh() {
        if (initialized) load();
    }

    function entity(doctype, name) {
        return name ? $("<button type='button' class='btn btn-link btn-sm p-0'>").text(name)
            .on("click", () => frappe.set_route("Form", doctype, name)) : unavailable();
    }

    function read(method, args) {
        return frappe.call({method: "led_planning.adapters.execution." + method, args, silent: true})
            .then(response => response.message);
    }

    function load() {
        const active = ++revision;
        invalidateComparison();
        const args = {company: company.get_value(), from_date: from.get_value(), to_date: to.get_value()};
        operational.empty();
        capacity.empty();
        if (!args.company) {
            notices.text(__("Select a Company to see work orders and workstation capacity."));
            return;
        }
        if (args.from_date && args.to_date && args.from_date > args.to_date) {
            notices.text(__("Choose an end date on or after the start date."));
            return;
        }
        notices.text(__("Loading work orders…"));
        $("<p class='text-muted'>").text(__("Loading workstation capacity…")).appendTo(capacity);
        read("production_control", {...args, status: status.get_value()})
            .then(data => {
                if (active !== revision) return;
                if (!Array.isArray(data?.work_orders)) {
                    notices.text(__("Work orders are unavailable for this scope."));
                    return;
                }
                notices.text(__("Analysis in order of precedence: running orders, approved priority, then earlier planned end. No stock is reserved in ERPNext. Read at {0}.",
                    [ui.time(data.read_at)]));
                renderOperations(data);
            })
            .catch(() => {
                if (active === revision) notices.text(__("Work orders could not be loaded. Refresh or check the selected scope."));
            });
        read("capacity_by_day", args)
            .then(data => {
                if (active !== revision) return;
                capacity.empty();
                $("<h4>").text(__("Daily workstation capacity")).appendTo(capacity);
                if (!Array.isArray(data?.rows)) {
                    $("<p class='text-muted'>").text(__("Workstation capacity is unavailable for this scope.")).appendTo(capacity);
                    return;
                }
                renderCapacity(data.rows);
            })
            .catch(() => {
                if (active === revision) capacity.empty().append(
                    $("<p class='text-muted'>").text(__("Capacity could not be loaded. Refresh or check the selected scope."))
                );
            });
    }

    function renderCapacity(rows) {
        const moved = rows.some(row => row.job_cards.some(card => card.card_date));
        ui.table(capacity, ["Date", "Workstation", "Planned hours#", "Recorded hours#", "Available hours#", "Utilization#", "State", "Job Cards"],
            rows.map(row => [row.date === "Unscheduled" ? __("No date") : ui.day(row.date), row.workstation === "Unassigned" ? __(row.workstation) : cell => ui.record(cell, "Workstation", row.workstation),
                row.planned_hours, row.actual_hours, row.available_hours, row.utilization_pct == null ? null : row.utilization_pct + "%",
                cell => $("<span class='led-status'>").toggleClass("led-warning", row.state !== "Scheduled").text(__(row.state)).appendTo(cell),
                cell => row.job_cards.forEach(card => {
                    const line = $("<div>").appendTo(cell);
                    ui.record(line, "Job Card", card.name);
                    if (card.card_date) $("<span class='small text-muted'>").text(" " + __("card shows {0}", [ui.day(card.card_date)])).appendTo(line);
                })]), "No scheduled job cards for this period.");
        if (moved) ui.notice(capacity, __("Orders that have not started use the dates of the Work Order. ERPNext does not move their Job Cards."));
    }

    function renderOperations(data) {
        const question = questions.find(([key]) => key === filter);
        const rows = data.work_orders.filter(row => selected ? row.name === selected : !question || question[2](row));
        operational.empty();
        ui.tiles(operational, questions.map(([key, label, test]) => [label, data.work_orders.filter(test).length, () => {
            filter = filter === key ? "" : key;
            selected = "";
            renderOperations(data);
        }, filter === key && !selected]));
        const bar = $("<div class='led-toolbar'>").appendTo(operational);
        $("<h4 class='m-0'>").text(selected ? __("Work Order {0}", [selected]) : question ? __(question[1]) : __("All open Work Orders")).appendTo(bar);
        if (selected || question) ui.button(bar, "Show All", () => { filter = ""; selected = ""; renderOperations(data); });
        if (planner) ui.button(bar, "Plan Again", () => frappe.set_route("production-control", "replan"), true);
        else if (decides) ui.button(bar, "Review Plans", () => frappe.set_route("production-control", "replan"), true);
        if (data.priority_plan && decides) {
            $("<span class='text-muted'>").text(__("Approved priority:")).appendTo(bar);
            $("<button type='button' class='btn btn-link btn-sm p-0'>").text(data.priority_plan)
                .on("click", () => frappe.set_route("production-control", "replan", data.priority_plan)).appendTo(bar);
        }
        const detail = $("<div>");
        ui.table(operational, ["Work Order", "Materials", "Can it run?", "Schedule", "Completed#", "Materials ready", "Planned end", "Customer date", "Details"], rows.map(row => [
            cell => { ui.record(cell, "Work Order", row.name); $("<div class='small text-muted'>").text(`${row.item} · ${__(row.status)}`).appendTo(cell); },
            cell => { ui.chip(cell, row.material_state); missing(cell, row); },
            cell => running(cell, row),
            cell => ui.chip(cell, row.schedule_state),
            `${ui.qty(row.produced)} / ${ui.qty(row.qty, row.uom)}`,
            row.material_state === "Ready" ? __("Now") : ui.day(row.ready_date),
            ui.day(row.planned_end),
            cell => { $("<div>").text(ui.day(row.customer_date)).appendTo(cell); if (row.sales_order) ui.record(cell, "Sales Order", row.sales_order); },
            cell => ui.button(cell, "Materials", () => renderMaterials(detail, row)).attr("aria-label", __("Materials of {0}", [row.name])),
        ]), selected ? "This Work Order is closed or not available to you." : "No Work Order matches this view.");
        detail.appendTo(operational);
        if (selected && rows.length) renderMaterials(detail, rows[0]);
    }

    function missing(cell, row) {
        if (row.reason) $("<div class='small'>").text(__(row.reason)).appendTo(cell);
        row.missing.forEach(part => $("<div class='small'>").text(__("Missing {0} of {1}", [ui.qty(part.qty, part.uom), part.item])
            + (part.no_date ? " · " + __("no delivery date") : "")).appendTo(cell));
    }

    function running(cell, row) {
        const part = Number(row.can_make_now) > 0;
        $("<strong class='text-nowrap'>").text(row.can_start_now ? (row.started ? __("Yes, continue") : __("Yes, all of it"))
            : row.material_state === "Needs Review" ? __("Check the data first") : part ? __("Only part of it") : __("Not now")).appendTo(cell);
        if (row.material_state !== "Needs Review") $("<div class='small text-muted text-nowrap'>")
            .text(__("{0} of {1}", [ui.qty(row.can_make_now), ui.qty(row.remaining, row.uom)])).appendTo(cell);
    }

    function renderMaterials(parent, row) {
        parent.empty();
        const host = $("<section class='led-panel'>").appendTo(parent);
        $("<h3>").text(__("Materials of {0}", [row.name])).appendTo(host);
        const links = $("<div class='led-toolbar'>").appendTo(host);
        if (row.production_plan) ui.record(links, "Production Plan", row.production_plan);
        row.job_cards.forEach(card => { ui.record(links, "Job Card", card.name); $("<span class='small text-muted'>").text(`${card.operation} ${ui.qty(card.completed)}/${ui.qty(card.qty)}`).appendTo(links); });
        if (seesCost && row.status !== "Draft") ui.button(links, "Production Cost", () => frappe.set_route("production-cost", row.name));
        ui.table(host, ["Material", "Needed#", "In production#", "Can use now#", "Short#", "Comes from"], [...row.materials].sort((x, y) => Number(y.short_now) - Number(x.short_now)).map(line => [
            cell => { $("<div>").text(line.item).appendTo(cell); $("<div class='small text-muted'>").text(line.warehouse || __("No warehouse")).appendTo(cell); },
            ui.qty(line.required, line.uom), ui.qty(line.in_wip), ui.qty(line.from_stock), ui.qty(line.short_now), cell => supply(cell, line)]));
        $("<p class='text-muted small'>").text(__("“Can use now” follows the order of precedence. It is not a reservation.")).appendTo(host);
        if (decides) {
            const origin = $("<div aria-live='polite'>");
            const open = ui.button(links, "Planning Origin", () => ui.act(open, "led_planning.adapters.planning_origin.get_origin",
                {work_order: row.name}, data => renderOrigin(origin.empty(), data), "GET"));
            origin.appendTo(host);
        }
        if (!selected) host[0]?.scrollIntoView?.({behavior: "smooth", block: "nearest"});
    }

    /** The stored path from the forecast plan to the purchase that was planned for this order. */
    function renderOrigin(parent, data) {
        $("<h4>").text(__("Planning origin of {0}", [data.work_order])).appendTo(parent);
        if (data.state !== "Planned") {
            ui.notice(parent, __({"No customer order": "This Work Order has no Sales Order, so its plan cannot be traced.",
                Hidden: "A part of this path is not available to you."}[data.state]
                || "No released purchase was planned for this Sales Order. Its material comes from stock or other purchases."));
            return;
        }
        const link = (doctype, name) => cell => ui.record(cell, doctype, name, __("Not available to you"));
        const path = $("<p>").appendTo(parent);
        for (const [label, doctype, name] of [["Customer order", "Sales Order", data.sales_order], ["Production Plan", "Production Plan", data.production_plan]]) {
            if (name) link(doctype, name)($("<span class='mr-3'>").text(__(label) + " · ").appendTo(path));
        }
        ui.table(parent, ["Material", "Purchased for this order#", "Forecast", "Material plan", "Purchase proposal", "Material Request", "Purchase Order and receipts"],
            data.rows.map(line => [
                cell => { $("<div>").text(line.item).appendTo(cell); $("<div class='small text-muted'>").text(__("needed {0}", [ui.day(line.required_date)])).appendTo(cell); },
                ui.qty(line.qty, line.uom),
                cell => {
                    link("LED Forecast Version", line.forecast_version)(cell);
                    if (Number(line.forecast_replaced)) $("<div class='small text-muted'>").text(__("the order replaced {0} of the forecast for {1}",
                        [ui.qty(line.forecast_replaced), ui.day(line.demand_date)])).appendTo(cell);
                },
                link("LED MRP Run", line.run), line.proposal ? link("LED Procurement Proposal", line.proposal) : "–", link("Material Request", line.material_request),
                cell => {
                    if (!line.orders.length) $("<span class='text-muted'>").text(__("Not ordered yet")).appendTo(cell);
                    line.orders.forEach(order => {
                        const text = $("<div>").appendTo(cell);
                        link("Purchase Order", order.name)(text);
                        $("<span class='small text-muted'>").text(" " + __("received {0} of {1}", [ui.qty(order.received), ui.qty(order.qty)])).appendTo(text);
                        order.receipts.forEach(name => link("Purchase Receipt", name)($("<div>").appendTo(cell)));
                    });
                },
            ]));
        $("<p class='text-muted small'>").text(__("This shows what was bought for the customer order. Received stock is shared: the order of precedence decides who uses it.")).appendTo(parent);
    }

    function supply(cell, line) {
        const say = text => $("<div class='small'>").text(text).appendTo(cell);
        say(__("Stock {0}", [ui.qty(line.stock, line.uom)]));
        if (Number(line.reserved)) say(__("Reserved in ERPNext for this order: {0}", [ui.qty(line.reserved)]));
        line.held_earlier.forEach(row => say(__("{0} goes first to {1}", [ui.qty(row.qty), row.name || __("another order")])));
        for (const [rows, label] of [[line.incoming, "{0} expected {1}"], [line.overdue, "{0} was due {1}; not counted"]]) rows.forEach(row => {
            const text = say(__(label, [ui.qty(row.qty), ui.day(row.date)]) + " ");
            if (row.name) ui.record(text, row.doctype, row.name);
        });
        if (Number(line.uncovered)) say(__("{0} has no delivery date", [ui.qty(line.uncovered)]));
    }

    function paged(parent, rows, headings, values, empty) {
        if (!rows.length) {
            $("<p class='text-muted'>").text(__(empty)).appendTo(parent);
            return;
        }
        const scroll = $("<div class='led-table-scroll'>").appendTo(parent);
        const table = $("<table class='table table-sm led-table'>").appendTo(scroll);
        const header = $("<tr>").appendTo($("<thead>").appendTo(table));
        for (const name of headings) $("<th scope='col'>").text(__(name)).appendTo(header);
        const body = $("<tbody>").appendTo(table);
        const toolbar = $("<div class='led-toolbar led-result-pager'>").appendTo(parent);
        const previous = $("<button type='button' class='btn btn-default btn-sm'>").text(__("Previous")).appendTo(toolbar);
        const next = $("<button type='button' class='btn btn-default btn-sm'>").text(__("Next")).appendTo(toolbar);
        const range = $("<span class='text-muted small' aria-live='polite'>").appendTo(toolbar);
        const pageSize = 25;
        let page = 0;

        function draw() {
            const start = page * pageSize;
            body.empty();
            for (const entry of rows.slice(start, start + pageSize)) {
                const row = $("<tr>").appendTo(body);
                for (const value of values(entry)) {
                    const cell = $("<td>").appendTo(row);
                    if (value?.jquery) cell.append(value);
                    else cell.text(display(value));
                }
            }
            previous.prop("disabled", page === 0);
            next.prop("disabled", start + pageSize >= rows.length);
            range.text(__("Rows {0}–{1} of {2}", [start + 1, Math.min(rows.length, start + pageSize), rows.length]));
            toolbar.toggle(rows.length > pageSize);
        }

        previous.on("click", () => { page--; draw(); });
        next.on("click", () => { page++; draw(); });
        draw();
    }

    function addComparison() {
        const details = $("<details class='led-panel'>").appendTo(orders);
        $("<summary>").text(__("Capacity comparison · hypothetical")).appendTo(details);
        $("<p class='text-muted'>").text(__("Compare two Draft or Not Started Work Orders at one workstation. The result is a read-only proposal.")).appendTo(details);
        const grid = $("<div class='led-fields'>").appendTo(details);
        const run = $("<button class='btn btn-primary btn-sm pc-run' type='button'>").text(__("Compare schedules")).appendTo(details);
        const result = $("<div class='pc-result'>").appendTo(details);
        let active = 0;

        function invalidate() {
            active++;
            result.empty();
            run.prop("disabled", false);
        }

        const workstation = control(grid, "workstation", "Workstation", "Link",
            {options: "Workstation", get_query: () => ({filters: {disabled: 0, production_capacity: 1}}), reqd: 1, change: invalidate});
        const start = control(grid, "start_date", "Start date", "Date", {reqd: 1, change: invalidate});
        const orderFilter = () => ({filters: {company: company.get_value(), status: ["in", ["Draft", "Not Started"]]}});
        const a = control(grid, "work_order_a", "First Work Order", "Link",
            {options: "Work Order", get_query: orderFilter, reqd: 1, change: invalidate});
        const b = control(grid, "work_order_b", "Second Work Order", "Link",
            {options: "Work Order", get_query: orderFilter, reqd: 1, change: invalidate});
        const selectedOrders = () => ({filters: {name: ["in", [a.get_value(), b.get_value()].filter(Boolean)]}});
        const priority = control(grid, "priority", "Priority Work Order", "Link",
            {options: "Work Order", get_query: selectedOrders, change: invalidate});
        const split = control(grid, "split_order", "Split Work Order", "Link",
            {options: "Work Order", get_query: selectedOrders, change: invalidate});
        const size = control(grid, "split_qty", "Batch quantity", "Int", {change: invalidate});
        const materialDate = control(grid, "hypothetical_date", "Hypothetical material date", "Date", {change: invalidate});
        start.set_value(frappe.datetime.get_today());
        run.on("click", async () => {
            const ticket = ++active;
            const args = {company: company.get_value(), workstation: workstation.get_value(), start_date: start.get_value(),
                work_orders: [a.get_value(), b.get_value()], priority: priority.get_value(), split_order: split.get_value(),
                split_qty: size.get_value(), hypothetical_date: materialDate.get_value()};
            if (!args.company || !args.workstation || !args.start_date || args.work_orders.some(value => !value) ||
                new Set(args.work_orders).size !== 2) {
                result.text(__("Select a Company, workstation, start date and two different eligible Work Orders."));
                return;
            }
            run.prop("disabled", true);
            result.text(__("Comparing schedules…"));
            try {
                const comparison = await read("compare_capacity", args);
                if (ticket !== active) return;
                if (!comparison) {
                    result.text(__("Schedule comparison is unavailable."));
                    return;
                }
                result.html(comparisonPresentation(comparison));
                splitTimeline(result, comparison);
            } catch (_) {
                if (ticket === active) result.text(__("Schedule comparison could not be loaded. Check the selected work orders and retry."));
            } finally {
                if (ticket === active) run.prop("disabled", false);
            }
        });
        return invalidate;
    }

    function splitTimeline(parent, data) {
        if (!data.split?.daily?.length) return;
        const details = $("<details class='mt-3'>").appendTo(parent);
        $("<summary>").text(__("Split batches and daily capacity")).appendTo(details);
        details.one("toggle", () => {
            const units = new Map((data.jobs || []).map(job => [job.name, job.stock_uom]));
            paged(details, data.split.batches || [], ["Work Order", "Quantity", "Stock UOM", "Hours", "Start", "Completion"],
                batch => [entity("Work Order", batch.work_order), batch.qty, units.get(batch.work_order), batch.hours,
                    batch.start, batch.completion], "No batches in this proposal.");
            paged(details, data.split.daily, ["Date", "Planned hours", "Committed hours", "Available hours"],
                day => [day.date, day.planned_hours, day.committed_hours, day.available_hours],
                "No daily capacity in this proposal.");
        });
    }

    function comparisonPresentation(data) {
        const cell = value => value == null || value === "" ? __("N/A") : esc(value);

        function unit(name, item, warehouse) {
            const job = data.jobs.find(row => row.name === name);
            return item ? job?.materials?.find(row => row.item === item && row.warehouse === warehouse)?.stock_uom
                : job?.stock_uom;
        }

        function grid(columns, rows) {
            return '<div class="led-table-scroll"><table class="table table-sm led-table"><thead><tr>' +
                columns.map(label => "<th scope='col'>" + esc(__(label)) + "</th>").join("") +
                "</tr></thead><tbody>" + rows.map(row => "<tr>" +
                    row.map(value => "<td>" + cell(value) + "</td>").join("") + "</tr>").join("") +
                "</tbody></table></div>";
        }

        function schedule(title, value) {
            if (!value) return "";
            const metrics = value.metrics;
            // The engine omits undated_orders on a wholly dated successful result.
            const percent = value => value == null ? null : Number(value).toFixed(1) + "%";
            const facts = [["Undated orders", metrics.undated_orders ?? 0],
                ["Scheduled hours", metrics.scheduled_hours], ["Blocked orders", metrics.blocked_orders],
                ["Delayed work orders", metrics.delayed_orders], ["On time", metrics.on_time_orders],
                ["Utilization", percent(metrics.period_utilization_pct)]];
            const breakdown = [["Workload hours", metrics.total_hours], ["Initial load", percent(metrics.initial_load_pct)],
                ["Initial overload hours", metrics.initial_overload_hours], ["Blocked hours", metrics.blocked_hours],
                ["Total late days", metrics.total_lateness_days],
                ["Lateness evaluated", metrics.lateness_evaluated_orders ?? value.rows.filter(row => row.lateness_days != null).length]];
            const summary = entries => entries.map(([label, amount]) => esc(__(label)) + ": " + cell(amount)).join(" · ");
            return "<h5>" + esc(__(title)) + "</h5><p class='text-muted'>" + summary(facts) + "</p>" +
                grid(["Work Order", "Quantity", "Stock UOM", "Due date", "Start", "Completion", "First batch", "Late days"],
                    value.rows.map(row => [row.name, row.qty, unit(row.name), row.due, row.start,
                        row.completion, row.first_batch_completion, row.lateness_days])) +
                disclosure("Scheduling metrics", "<p class='text-muted'>" + summary(breakdown) + "</p>");
        }

        function materials(title, value) {
            if (!value) return "";
            return "<h5>" + esc(__(title)) + "</h5>" +
                grid(["Work Order", "State", "Component", "Warehouse", "Stock UOM", "Required", "Eligible", "Shortage", "Available date"],
                    value.orders.flatMap(order => order.materials.length
                        ? order.materials.map(component =>
                            [order.work_order, order.status, component.item, component.warehouse,
                                unit(order.work_order, component.item, component.warehouse), component.required,
                                component.eligible_now, component.shortage_now, order.available_date])
                        : [[order.work_order, order.status, __("Materials require review")]]));
        }

        function disclosure(title, content) {
            return "<details class='mt-3'><summary>" + esc(__(title)) + "</summary>" + content + "</details>";
        }

        const hours = data.working_hours.map(slot => slot.start + "–" + slot.end).join(", ");
        return "<h4>" + cell(data.workstation) + " · " + cell(data.start_date) + "</h4>" +
            "<p class='text-muted'>" + esc(__("Configured hours")) + ": " + cell(hours) + " · " +
            esc(__("Daily capacity hours")) + ": " + cell(data.capacity_hours) + "</p>" +
            schedule("Actual material constraints · proposed schedule", data.material_schedule) +
            disclosure("Current material assumptions", materials("Actual material availability", data.material_actual) +
                grid(["Purchase Order", "Item", "Date"], (data.visible_future_receipts || []).map(row =>
                    [row.purchase_order, row.item, row.date]))) +
            disclosure("Hypothetical material, priority and split",
                materials("Hypothetical materials", data.hypothetical_material) +
                schedule("Hypothetical schedule", data.hypothetical_schedule) +
                schedule("Priority with material constraints", data.material_priority_schedule) +
                schedule("Split with material constraints", data.material_split_schedule)) +
            disclosure("Capacity-only priority and split", schedule("Baseline · materials assumed", data.baseline) +
                schedule("Priority adjustment", data.priority) + schedule("Split batch proposal", data.split)) +
            disclosure("Job Card commitments and assumptions",
                "<p class='text-muted'>" + esc(__("Overdue Job Cards reserved at start")) + ": " +
                cell((data.overdue_job_cards || []).join(", ")) + "</p>" + grid(["Job Card", "Work Order", "Planned minutes", "Recorded minutes", "Reserved minutes"],
                    data.job_card_load.map(row => [row.name, row.work_order, row.planned_minutes, row.actual_minutes, row.reserved_minutes])) +
                    "<ul>" + data.assumptions.map(assumption => "<li>" + esc(assumption) + "</li>").join("") + "</ul>");
    }
};
