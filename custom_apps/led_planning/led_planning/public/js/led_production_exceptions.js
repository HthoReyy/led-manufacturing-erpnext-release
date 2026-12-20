/** Exception list of the Planning Dashboard. Only the source documents close a problem. */
(() => {
    if (window.ledProductionExceptions) return;
    const api = "led_planning.adapters.production_exceptions.";
    const roles = ["LED Production Planner", "LED Production Manager", "LED Purchasing Officer", "LED Warehouse Officer", "LED Shop Floor Operator", "LED Auditor"];

    window.ledProductionExceptions = function (parent) {
        const ui = window.ledProductionUI;
        if (!roles.some(role => frappe.user.has_role(role))) return {load() {}, clear() {}};
        const {node, button, notice, chip, day, qty, record, table, tiles, act} = ui;
        const revision = window.ledPlanningUI.revision();
        const controls = ui.has("LED Production Planner", "LED Production Manager", "LED Shop Floor Operator");  // Page access of Production Control
        const host = node("section class='led-panel led-exceptions'", parent).attr("aria-label", __("Production problems"));
        let company = "", rule = "", resolved = false, checked = "";

        const sentence = {
            "Material shortage": row => row.missing.map(part => __("Missing {0} of {1}", [qty(part.qty, part.uom), part.item])).join("; ")
                + " · " + (row.expected ? __("expected {0}", [day(row.expected)]) : __("no delivery date")),
            "Late order": row => __(row.state) + ": " + __("{0} still open", [qty(row.remaining, row.uom)]) + " · " + (row.expected ? __("expected {0}", [day(row.expected)]) : __("no expected date"))
                + (row.planned_end ? " · " + __("planned end {0}", [day(row.planned_end)]) : "") + (row.customer_date ? " · " + __("customer date {0}", [day(row.customer_date)]) : ""),
            "Late purchase": row => __("{0} of {1} needed by {2}", [qty(row.qty, row.uom), row.item, day(row.date)]) + " · "
                + (row.overdue ? __("was due {0}", [day(row.expected)]) : __("expected {0}", [day(row.expected)])),
            Overload: row => __("{0} hours planned on {1}, {2} available", [row.hours, day(row.date), row.available]),
            "Demand differs from plan": row => __("{0}: ordered {1}, planned {2}", [row.item, qty(row.ordered, row.uom), qty(row.planned, row.uom)]),
            "Approved plan not carried out": row => __("Dates in ERPNext still differ: {0}", [row.orders.join(", ")]),
            "Data needs review": row => __(row.reason),
        };
        const form = row => () => frappe.set_route("Form", row.source_doctype, row.source_name);
        const main = {
            "Material shortage": row => controls ? ["View Materials", () => frappe.set_route("production-control", "order", row.source_name)] : ["Open Work Order", form(row)],
            "Late order": row => ["Open Work Order", form(row)],
            "Late purchase": row => ["Open Purchase Order", form(row)],
            Overload: row => controls ? ["View Workload", () => frappe.set_route("production-control", "day", row.source_row)] : ["Open Workstation", form(row)],
            "Demand differs from plan": row => ["Open Sales Order", form(row)],
            "Approved plan not carried out": row => controls ? ["Open Plan", () => frappe.set_route("production-control", "replan", row.source_name)] : ["Open Plan", form(row)],
            "Data needs review": row => ["Open Work Order", form(row)],
        };

        async function load(name, {fresh = false} = {}) {
            if (name !== company) { rule = ""; resolved = false; checked = ""; }
            company = name;
            const ticket = revision.next();
            host.empty();
            node("h3", host, __("Production problems"));
            notice(host, __("Checking orders, stock and deliveries…"));
            let data, note = "";
            try {
                data = await frappe.xcall(api + "get_view", {company, rule, resolved: resolved ? 1 : 0}, "GET");
                if (!revision.current(ticket)) return;
                // One check when a responsible user opens the list, so that solved problems are recorded.
                if (data.can_check && data.state === "ready" && (fresh || checked !== company)) {
                    checked = company;
                    const result = await frappe.xcall(api + "check_now", {company});
                    if (!revision.current(ticket)) return;
                    note = __("{0} new, {1} opened again, {2} solved", [result.found, result.reopened, result.resolved]);
                    data = await frappe.xcall(api + "get_view", {company, rule, resolved: resolved ? 1 : 0}, "GET");
                    if (!revision.current(ticket)) return;
                }
            } catch (error) {
                if (!revision.current(ticket)) return;
                host.empty();
                node("h3", host, __("Production problems"));
                notice(host, error?.message || __("The problems could not be loaded."), true);
                button(host, "Try Again", () => load(company));
                return;
            }
            draw(data, note);
        }

        function draw(data, note) {
            host.empty();
            const heading = node("div class='led-section-heading'", host);
            node("h3", heading, __("Production problems"));
            node("span class='text-muted small'", heading, (note ? note + " · " : "") + (data.last_checked ? __("Last check {0}", [ui.time(data.last_checked)]) : __("Not checked yet")));
            if (data.state !== "ready") notice(host, __("Not every source could be read. Open problems stay open; nothing was closed."), true);
            const numbers = data.tiles;
            const to = filter => controls && numbers ? () => frappe.set_route("production-control", "show", filter) : null;
            if (numbers || data.state !== "ready") tiles(host, [["Orders that can run now", numbers?.can_start, to("can_start")], ["Orders short of material", numbers?.short, to("short")],
                ["Orders late or at risk", numbers?.late, to("late")], ...(numbers && numbers.sales_orders === null ? [] : [["Customer orders at risk", numbers?.sales_orders, to("late")]])]);
            const bar = node("div class='led-toolbar'", host);
            const select = node("select class='form-control input-sm'", bar).attr("aria-label", __("Problem type"));
            node("option", select).val("").text(__("All problems"));
            data.rules.forEach(name => node("option", select).val(name).text(data.by_rule && !resolved ? `${__(name)} (${data.by_rule[name]})` : __(name)));
            select.val(rule).on("change", () => { rule = select.val(); load(company); });
            button(bar, "Open", () => { resolved = false; load(company); }).attr("aria-pressed", String(!resolved));
            button(bar, "Resolved", () => { resolved = true; load(company); }).attr("aria-pressed", String(resolved));
            if (data.can_check) button(bar, "Check Now", () => load(company, {fresh: true}), true);
            if (data.count === null) return;
            if (resolved) past(data);
            else current(data);
        }

        function current(data) {
            const list = node("div", host);
            table(list, ["When", "Problem", "Source", "Responsible", "Status", "Actions"], data.rows.map(row => [
                cell => { chip(cell, row.severity); node("div class='small'", cell, day(row.date)); },
                cell => { node("strong", cell, __(row.rule)); node("div", cell, sentence[row.rule](row)); },
                cell => record(cell, row.source_doctype, row.source_name),
                __(row.owner_role.replace("LED ", "")),
                cell => {
                    chip(cell, row.record?.state || "New");
                    if (row.record?.taken_by) node("div class='small'", cell, row.record.taken_by);
                    if (row.record?.times_opened > 1) node("div class='small text-muted'", cell, __("Opened {0} times", [row.record.times_opened]));
                },
                cell => actions(cell, row, data),
            ]), "No open problem. Every source was read.");
        }

        function actions(cell, row, data) {
            const line = node("div class='led-toolbar m-0'", cell);
            const [label, go] = main[row.rule](row);
            button(line, label, go, true);
            if (row.rule === "Late order" && data.can_plan) button(line, "Plan Again", () => frappe.set_route("production-control", "replan"));
            if (row.actions.take) button(line, row.record?.assigned_to ? "Take Over" : "Take", event => act($(event.currentTarget), api + "take", {company, key: row.key}, () => load(company)));
            if (row.actions.note) button(line, "Add Note", event => frappe.prompt([{fieldname: "note", fieldtype: "Small Text", label: __("Note"), reqd: 1}],
                values => act($(event.currentTarget), api + "add_note", {name: row.record.name, note: values.note, modified: row.record.modified}, () => load(company)), __("Add Note"), __("Save")));
            if (row.record?.history.length > 1) history(cell, row.record);
        }

        function history(parent, card) {
            const box = node("details", parent);
            node("summary class='small'", box, __("History"));
            card.history.forEach(entry => node("div class='small'", box, `${ui.time(entry.at)} · ${entry.user} · ${__(entry.action)}${entry.note ? ": " + entry.note : ""}`));
        }

        function past(data) {
            table(node("div", host), ["Resolved", "Problem", "Source", "History"], data.rows.map(row => [ui.time(row.record.closed_at), __(row.rule),
                cell => record(cell, row.source_doctype, row.source_name), cell => history(cell, row.record)]), "No resolved problem yet.");
        }

        return {load, clear() { revision.next(); company = ""; host.empty(); }};
    };
})();
