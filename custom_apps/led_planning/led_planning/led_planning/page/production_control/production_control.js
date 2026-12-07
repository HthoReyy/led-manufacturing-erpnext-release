frappe.pages["production-control"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Production Control"), single_column: true});
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    const fields = $("<div class='led-fields'>").appendTo(root);
    const notices = $("<p class='led-notice' aria-live='polite'>").appendTo(root);
    const operational = $("<section>").appendTo(root);
    const capacity = $("<section>").appendTo(root);
    const esc = value => frappe.utils.escape_html(String(value ?? ""));
    const unavailable = () => __("Unavailable");
    const display = value => value == null || value === "" ? unavailable() : String(value);
    const hasComparison = frappe.session.user === "Administrator" || [
        "System Manager", "Manufacturing Manager", "Manufacturing User", "LED Production Planner", "LED Production Manager",
    ].some(role => frappe.user.has_role(role));

    let revision = 0;
    let initialized = false;
    let workOrderView = "exceptions";
    const company = control(fields, "company", "Company", "Link", {options: "Company", reqd: 1, change: refresh});
    const from = control(fields, "from_date", "From date", "Date", {change: refresh});
    const to = control(fields, "to_date", "To date", "Date", {change: refresh});
    const status = control(fields, "status", "Work Order status", "Select",
        {options: "\nDraft\nNot Started\nIn Process\nStock Reserved\nCompleted\nStopped", change: refresh});
    const invalidateComparison = hasComparison ? addComparison() : () => {};

    page.set_primary_action(__("Refresh"), load);
    $(wrapper).off(".ledProductionControl")
        .on("hide.ledProductionControl", () => { revision++; invalidateComparison(); })
        .on("show.ledProductionControl", refresh);
    const preferredCompany = frappe.defaults.get_default("company");
    Promise.resolve(preferredCompany ? company.set_value(preferredCompany) : null)
        .catch(() => {})
        .then(() => {
            initialized = true;
            load();
        });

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
                notices.text(data.as_of_date ? __("Operational snapshot · {0}", [data.as_of_date]) : "");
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
                paged(capacity, data.rows, ["Date", "Workstation", "Planned hours", "Actual hours", "Available hours", "Utilization", "State"],
                    row => [row.date, row.workstation === "Unassigned" ? __(row.workstation) : entity("Workstation", row.workstation),
                        row.planned_hours, row.actual_hours, row.available_hours,
                        row.utilization_pct == null ? null : row.utilization_pct + "%", row.state && __(row.state)],
                    "No scheduled job cards for this period.");
            })
            .catch(() => {
                if (active === revision) capacity.empty().append(
                    $("<p class='text-muted'>").text(__("Capacity could not be loaded. Refresh or check the selected scope."))
                );
            });
    }

    function renderOperations(data) {
        const summary = $("<div class='led-scope-summary'>").appendTo(operational);
        const dash = data.dashboard || {};
        for (const [label, count] of [["Active", dash.total_active_work_orders], ["Ready", dash.ready],
            ["Waiting", dash.waiting], ["WIP", dash.with_wip]]) {
            $("<span>").text(__("{0} · {1}", [__(label), display(count)])).appendTo(summary);
        }

        $("<h4>").text(__("Work Order readiness")).appendTo(operational);
        const filters = $("<div class='led-toolbar'>").appendTo(operational);
        $("<label for='led-work-order-readiness-view'>").text(__("Show")).appendTo(filters);
        const select = $("<select id='led-work-order-readiness-view' class='form-control input-sm'>").appendTo(filters);
        [["exceptions", "Exceptions"], ["all", "All Work Orders"]].forEach(([value, label]) => {
            $("<option>").val(value).text(__(label)).appendTo(select);
        });
        select.val(workOrderView);
        const host = $("<div>").appendTo(operational);
        const order = ["Needs Review", "Unsupported / Needs Review", "At Risk", "Waiting for Material", "Partially Ready", "Ready"];
        const orders = [...data.work_orders].sort((left, right) => rank(left.material_readiness) - rank(right.material_readiness));

        function rank(state) {
            const index = order.indexOf(state);
            return index < 0 ? order.length : index;
        }

        function renderRows() {
            workOrderView = select.val();
            const all = workOrderView === "all";
            const rows = all ? orders : orders.filter(row => row.material_readiness !== "Ready");
            paged(host.empty(), rows, ["Work Order", "Item", "Order status", "Planned end", "Remaining", "Stock UOM", "Readiness", "WIP", "Details"],
                row => [entity("Work Order", row.name), row.production_item, row.status && __(row.status),
                    row.planned_end_date, row.remaining_qty, row.stock_uom,
                    $("<span class='led-status'>").toggleClass("led-warning", row.material_readiness !== "Ready")
                        .text(row.material_readiness ? __(row.material_readiness) : unavailable()),
                    row.has_wip ? __("Yes") : __("No"), workOrderDetail(row)],
                all ? "No work orders match this scope." : "No work order exceptions. Select All Work Orders to see the full result.");
        }

        select.on("change", renderRows);
        renderRows();
    }

    function workOrderDetail(workOrder) {
        const details = $("<details>");
        $("<summary>").text(__("Materials and records")).appendTo(details);
        details.one("toggle", () => {
            if (workOrder.needs_review_reason) {
                $("<p class='led-notice led-warning'>").text(workOrder.needs_review_reason).appendTo(details);
            }
            if (workOrder.readable_production_plan) {
                entity("Production Plan", workOrder.readable_production_plan).appendTo(details);
            }
            for (const card of workOrder.job_cards || []) entity("Job Card", card.name).appendTo(details);
            paged($("<div>").appendTo(details), workOrder.materials || [],
                ["Item", "Stock UOM", "Required", "Available", "Transferred", "Consumed", "WIP", "Shortage"],
                material => [material.item, material.stock_uom, material.required_qty, material.free_qty,
                    material.transferred_qty, material.consumed_qty, material.wip_held_qty, material.shortage_qty],
                "No material quantities in this result.");
            $("<p class='text-muted small'>").text(__("Transferred material stays with its Work Order.")).appendTo(details);
        });
        return details;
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
        const details = $("<details class='led-panel'>").appendTo(root);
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
