/** Plan Again: compare the current order of work with a proposal, send it for approval, follow it up. */
(() => {
    if (window.ledProductionReplan) return;
    const api = "led_planning.adapters.production_replan.";
    const FORECAST = "Forecast";

    window.ledProductionReplan = function (root, {company, back}) {
        const ui = window.ledProductionUI;
        const {node, button, notice, chip, day, qty, record, table, tiles, act} = ui;
        const revision = window.ledPlanningUI.revision();
        const planner = ui.has("LED Production Planner");
        const read = (method, args) => frappe.xcall(api + method, args, "GET");

        async function load(request, render) {
            const ticket = revision.next();
            root.empty();
            notice(root, __("Loading…"));
            try {
                const data = await request();
                if (!revision.current(ticket)) return;
                root.empty();
                render(data);
            } catch (error) {
                if (!revision.current(ticket)) return;
                root.empty();
                header(__("Plan Again"));
                notice(root, error?.message || __("This view could not be loaded. Check your access and try again."), true);
                button(root, "Try Again", () => load(request, render));
            }
        }

        function header(title, state) {
            const line = node("div class='led-toolbar'", root);
            button(line, "Back to Work Orders", back);
            node("h3 class='m-0'", line, title);
            if (state) chip(line, state);
            return line;
        }

        const late = value => value === null || value === undefined ? "–" : value ? __("{0} days late", [value]) : __("On time");
        function missing(cell, side) {
            chip(cell, side.material_state);
            side.missing.forEach(part => node("div class='small'", cell,
                __("Missing {0} of {1}", [qty(part.qty, part.uom), part.item]) + (part.no_date ? " · " + __("no delivery date") : "")));
        }

        function effect(parent, before, after) {
            const change = key => `${before[key]} → ${after ? after[key] : "?"}`;
            tiles(parent, [["Late orders", change("late_orders")], ["Total late days", change("late_days")],
                ["Short materials", change("short_lines")], ["Orders without a date", change("unscheduled")]]);
            if (after && after.late_days >= before.late_days && after.late_orders >= before.late_orders)
                notice(parent, __("This order of work does not reduce delays."), true);
            if (after?.short_lines) notice(parent, __("A new order of work does not create material. Short materials still need a delivery."));
        }

        function comparison(parent, rows, calculated, moves) {
            table(parent, [...(moves ? ["Order"] : ["#"]), "Work Order", "Quantity#", "Dates in ERPNext", "Customer date", "If the order is kept", "In this plan", "Materials in this plan"],
                rows.map((row, index) => [
                    moves ? cell => moves(cell, row, index) : String(row.rank),
                    cell => { record(cell, "Work Order", row.name); node("div class='small text-muted'", cell, row.item); },
                    qty(row.qty, row.uom),
                    `${day(row.native_start)} – ${day(row.native_end)}`,
                    day(row.customer_date),
                    cell => { node("div", cell, day(row.before.end)); node("div class='small'", cell, late(row.before.late_days)); },
                    calculated ? cell => {
                        node("div", cell, row.after.end ? `${day(row.after.start)} – ${day(row.after.end)}` : __("No date"));
                        node("div class='small'", cell, row.after.end ? late(row.after.late_days) : __("Material has no delivery date"));
                    } : __("Calculate first"),
                    calculated ? cell => missing(cell, row.after) : "–",
                ]), "There is no submitted Work Order that can be moved.");
        }

        function others(parent, result) {
            if (result.affected.length) {
                notice(parent, __("This plan also changes the material of other Work Orders."), true);
                table(parent, ["Work Order", "Now", "After approval"], result.affected.map(row => [cell => record(cell, "Work Order", row.name),
                    cell => { chip(cell, row.before); node("span class='small'", cell, " " + day(row.ready_before)); },
                    cell => { chip(cell, row.after); node("span class='small'", cell, " " + day(row.ready_after)); }]));
            }
            if (!result.unchanged.length) return;
            const host = node("details class='led-panel'", parent);
            node("summary", host, __("Work Orders that keep their place ({0})", [result.unchanged.length]));
            table(host, ["Work Order", "Item", "Reason"], result.unchanged.map(row => [cell => record(cell, "Work Order", row.name), row.item, __(row.reason)]));
        }

        // Planning ----------------------------------------------------------
        function open(workstation) {
            load(() => read("get_plan", {company: company(), workstation: workstation || null}), data => {
                header(__("Plan Again"));
                plans(data.plans);
                if (!data.can_plan) {
                    if (!data.plans.length) notice(root, __("No plan is waiting for a decision."));
                    return;
                }
                if (!data.plan) {
                    notice(root, __("No open Work Order uses a workstation with capacity 1 and daily hours."));
                    return;
                }
                editor(data.plan, data.stations, null);
            });
        }

        function plans(rows) {
            if (!rows.length) return;
            const host = node("section class='led-panel'", root);
            node("h3", host, __("Saved plans"));
            table(host, ["Plan", "Status", "Reason", "Workstation", "Calculated on", "Submitted by"], rows.map(row => [
                cell => node("button type='button' class='btn btn-link btn-sm p-0'", cell, row.name).on("click", () => show(row.name)),
                cell => chip(cell, row.state), __(row.reason_type), row.workstation, day(row.planning_date), row.submitted_by]));
        }

        function editor(plan, stations, draft) {
            const host = node("section class='led-panel'", root);
            node("h3", host, __("Order of work at {0}", [plan.workstation]));
            node("p class='text-muted'", host, __("Orders higher in the list get shared material and the workstation first. Running orders keep their place. Nothing changes in ERPNext."));
            if (stations.length > 1 && !draft) {
                const wrap = node("label class='control-label'", host, __("Workstation"));
                const select = node("select class='form-control input-sm'", wrap).attr("aria-label", __("Workstation"));
                stations.forEach(name => node("option", select).val(name).text(name));
                select.val(plan.workstation).on("change", () => open(select.val()));
            }
            let current = plan, calculated = true, rows = [...plan.rows];
            const body = node("div", host);

            async function calculate(control) {
                const ticket = revision.next();
                control.prop("disabled", true);
                try {
                    const result = await read("preview", {company: company(), workstation: plan.workstation, sequence: JSON.stringify(rows.map(row => row.name))});
                    if (!revision.current(ticket)) return;
                    current = result;
                    rows = [...result.rows];
                    calculated = true;
                    draw();
                } catch (error) {
                    control.prop("disabled", false);
                    if (revision.current(ticket)) notice(body, error?.message || __("The plan could not be calculated. Reload and try again."), true);
                }
            }
            function swap(index, other) {
                [rows[index], rows[other]] = [rows[other], rows[index]];
                calculated = false;
                draw();
            }
            function draw() {
                const entered = {type: kind?.val(), reason: reason?.val()};
                body.empty();
                if (!rows.length) {
                    notice(body, __("There is no submitted Work Order that can be moved."));
                    others(body, current);
                    return;
                }
                effect(body, current.before, calculated ? current.after : null);
                comparison(body, rows, calculated, (cell, row, index) => {
                    const line = node("div class='text-nowrap'", cell);
                    node("span", line, `${index + 1} `);
                    button(line, "Move Up", () => swap(index, index - 1)).attr("aria-label", __("Move {0} up", [row.name])).prop("disabled", !index);
                    button(line, "Move Down", () => swap(index, index + 1)).attr("aria-label", __("Move {0} down", [row.name])).prop("disabled", index === rows.length - 1);
                });
                const actions = node("div class='led-toolbar'", body);
                button(actions, "Calculate Plan", event => calculate($(event.currentTarget)), !calculated);
                form(body, entered);
                if (calculated) others(body, current);
            }

            let kind, reason;
            function form(parent, entered) {
                const line = node("div class='led-fields'", parent);
                const first = node("label class='control-label'", node("div", line), __("What changed?"));
                kind = node("select class='form-control input-sm'", first).attr("aria-label", __("What changed?"));
                [["", "Choose"], ["Demand", "Customer demand or date"], ["Supply", "Supply or delivery"], ["Progress", "Production progress"],
                    ["Priority", "Priority"], [FORECAST, "Forecast"]].forEach(([value, label]) => node("option", kind).val(value).text(__(label)));
                kind.val(entered.type || draft?.reason_type || "");
                const second = node("label class='control-label'", node("div", line), __("Explanation"));
                reason = node("textarea class='form-control input-sm' rows='2' maxlength='500'", second).attr("aria-label", __("Explanation"))
                    .val(entered.reason ?? draft?.reason ?? "");
                const actions = node("div", parent);
                const refresh = () => {
                    actions.empty();
                    if (kind.val() === FORECAST) {
                        notice(actions, __("A changed forecast needs a new material plan, not a new order of work. Continue in the planning page that owns it."), true);
                        const links = node("div class='led-toolbar'", actions);
                        button(links, "Open MM Planning", () => window.ledPlanningUI.go("demand-forecast-explorer", {company: company()}), true);
                        button(links, "Open MTS Planning", () => window.ledPlanningUI.go("mts-inventory-planning", {company: company()}));
                        return;
                    }
                    button(actions, "Save Draft", event => {
                        if (!kind.val() || !String(reason.val()).trim()) {
                            frappe.msgprint(__("Choose what changed and write a short explanation."));
                            return;
                        }
                        act($(event.currentTarget), api + "save_draft", {company: company(), workstation: plan.workstation, sequence: JSON.stringify(rows.map(row => row.name)),
                            reason_type: kind.val(), reason: reason.val(), digest: current.digest, name: draft?.name || null, modified: draft?.modified || null}, saved);
                    }, calculated).prop("disabled", !calculated).attr("title", calculated ? "" : __("Calculate the plan first"));
                };
                kind.on("change", refresh);
                refresh();
            }
            draw();
        }

        // Saved plan --------------------------------------------------------
        function saved(plan) {
            revision.next();
            root.empty();
            render(plan);
        }
        function show(name) {
            load(() => read("get_replan", {name}), render);
        }
        function ask(title, label, required, action) {
            frappe.prompt([{fieldname: "reason", fieldtype: "Small Text", label: __(label), reqd: required ? 1 : 0}], values => action(values.reason || ""), __(title), __(title));
        }

        function render(plan) {
            header(__("Plan {0}", [plan.name]), plan.state);
            const host = node("section class='led-panel'", root);
            node("p", host, __("{0} · {1} · calculated on {2}", [plan.workstation, __(plan.reason_type), day(plan.planning_date)]));
            node("p", host, plan.reason);
            if (plan.decision_reason) node("p class='text-muted'", host, __("Decision note: {0}", [plan.decision_reason]));
            const actions = node("div class='led-toolbar'", host);
            const run = (label, method, args, primary) => button(actions, label, event => act($(event.currentTarget), api + method, {name: plan.name, modified: plan.modified, ...args}, saved), primary);
            if (plan.actions.edit) button(actions, "Change Plan", () => load(() => {
                const scope = {company: plan.company, workstation: plan.workstation};
                // When orders were added or closed since, the server explains it and the current order is the new start.
                return read("preview", {...scope, sequence: JSON.stringify(plan.result.rows.map(row => row.name))}).catch(() => read("preview", scope));
            }, fresh => {
                header(__("Change {0}", [plan.name]), plan.state);
                editor(fresh, [plan.workstation], plan);
            }));
            if (plan.actions.submit) run("Submit for Approval", "submit", {}, true);
            if (plan.actions.withdraw) run("Withdraw", "withdraw");
            if (plan.actions.decide) {
                if (!plan.is_today) notice(host, __("This plan was calculated on another day. Ask the planner to calculate it again, or reject it."), true);
                const decide = (decision, control) => reason => act(control, api + "decide", {name: plan.name, modified: plan.modified, decision, reason}, saved);
                button(actions, "Approve", event => ask("Approve", "Note (optional). Approval changes no Work Order; you edit the dates in ERPNext afterwards.", false, decide("Approved", $(event.currentTarget))), true)
                    .prop("disabled", !plan.is_today);
                button(actions, "Reject", event => ask("Reject", "Reason", true, decide("Rejected", $(event.currentTarget))));
            } else if (plan.state === "Pending Approval") {
                notice(host, __("Waiting for a Production Manager who did not prepare this plan."));
            }
            if (plan.progress) followUp(plan);
            const compare = node("section class='led-panel'", root);
            node("h3", compare, __("Before and after"));
            effect(compare, plan.result.before, plan.result.after);
            comparison(compare, plan.result.rows, true);
            others(compare, plan.result);
            const history = node("details class='led-panel'", root);
            node("summary", history, __("History"));
            table(history, ["When", "Who", "Action", "Note"], plan.history.map(row => [ui.time(row.at), row.user, __(row.action), row.note || "–"]));
            if (plan.actions.cancel) button(node("div class='led-toolbar'", root), "Cancel Plan", event => ask("Cancel Plan", "Reason", true,
                reason => act($(event.currentTarget), api + "cancel", {name: plan.name, modified: plan.modified, reason}, saved)));
        }

        function followUp(plan) {
            const host = node("section class='led-panel'", root);
            node("h3", host, plan.progress.carried_out ? __("Carried out in ERPNext") : __("To do in ERPNext"));
            notice(host, plan.progress.carried_out ? __("Every Work Order follows this plan, has started or is closed.")
                : __("The approval did not change any Work Order. Open each one, set the planned dates below and save."), !plan.progress.carried_out);
            table(host, ["Work Order", "Planned dates in this plan", "Dates in ERPNext now", "Status"], plan.progress.rows.map(row => [
                cell => record(cell, "Work Order", row.name), row.target_start ? `${day(row.target_start)} – ${day(row.target_end)}` : "–",
                `${day(row.native_start)} – ${day(row.native_end)}`, cell => chip(cell, row.state)]));
            const line = node("div class='led-toolbar'", host);
            button(line, "Check Progress", () => show(plan.name));
            node("span class='text-muted small'", line, __("Read at {0}", [ui.time(plan.progress.read_at)]));
        }

        return {open: planner || ui.has("LED Production Manager") ? open : back, show, leave: () => revision.next()};
    };
})();
