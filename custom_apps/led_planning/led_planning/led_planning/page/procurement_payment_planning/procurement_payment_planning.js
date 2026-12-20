frappe.pages["procurement-payment-planning"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Procurement & Payment Planning"), single_column: true});
    const api = "led_planning.adapters.procurement_planning.";
    const asset = frappe.require("/assets/led_planning/js/led_planning_ui.js");
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    const fields = $("<div class='led-fields'>").appendTo(root);
    const tabs = $("<div class='led-tabs' role='tablist'>").appendTo(root);
    const body = $("<section aria-live='polite'>").appendTo(root);
    const has = (...roles) => roles.some(role => frappe.user.has_role(role));
    const planning = has("LED Production Planner", "LED Production Manager", "LED Auditor");
    const proposals = planning || has("LED Purchasing Officer");
    const views = [
        ...(planning ? [["requirements", "Purchase Requirements", openRequirements]] : []),
        ...(proposals ? [["comparison", "Supplier Comparison", openProposals]] : []),
        ["payments", "Payment Projection", openPayments],
    ];
    const answers = {Feasible: "Yes", "Not feasible": "No", "Not confirmed": "Not confirmed", Releasable: "Yes", "Advisory only": "No"};
    let company, revision, buttons = {}, view, busy = false;

    // Display helpers -----------------------------------------------------
    const grouped = value => {
        if (value === null || value === undefined || value === "") return "–";
        const [whole, part] = String(value).split(".");
        return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (part && Number(part) ? "." + part : "");
    };
    const day = value => value ? frappe.datetime.str_to_user(String(value).slice(0, 10)) : "–";
    const node = (tag, parent, text) => {
        const element = $(`<${tag}>`).appendTo(parent);
        return text === undefined ? element : element.text(text);
    };
    const panel = (title, parent = body) => {
        const host = node("section class='led-panel'", parent);
        if (title) node("h3", host, __(title));
        return host;
    };
    const notice = (parent, text, warning) => node(`p class='led-notice${warning ? " led-warning" : ""}'`, parent, text);
    const details = (parent, title) => {
        const host = node("details class='led-panel'", parent);
        node("summary", host, __(title));
        return host;
    };
    const button = (parent, label, action, primary) =>
        node(`button type='button' class='btn btn-sm ${primary ? "btn-primary" : "btn-default"}'`, parent, __(label)).on("click", action);

    /** Headings ending in # are numbers. A cell may be text or a function that fills it. */
    function table(parent, headings, rows) {
        const host = node("table class='table led-table'", node("div class='led-table-scroll'", parent));
        const head = node("tr", node("thead", host));
        headings.forEach(label => node(`th scope='col'${label.endsWith("#") ? " class='led-number'" : ""}`, head, __(label.replace("#", ""))));
        const content = node("tbody", host);
        rows.forEach(row => {
            const line = node("tr", content);
            row.forEach((value, index) => {
                const cell = node(`td${headings[index].endsWith("#") ? " class='led-number text-nowrap'" : ""}`, line);
                if (typeof value === "function") value(cell);
                else cell.text(value ?? "–");
            });
        });
        return host;
    }
    function facts(parent, rows) {
        const host = node("div class='led-kpis'", parent);
        rows.forEach(([label, value]) => {
            const card = node("div class='led-kpi'", host);
            node("div class='text-muted'", card, __(label));
            node("strong", card, value);
        });
    }
    function input(parent, label, type, value = "") {
        const wrap = node("label class='control-label'", parent, __(label));
        return node(`input type='${type}' class='form-control input-sm'`, wrap).val(value).attr("aria-label", __(label));
    }
    function select(parent, label, options, value) {
        const wrap = node("label class='control-label'", parent, __(label));
        const element = node("select class='form-control input-sm'", wrap).attr("aria-label", __(label));
        options.forEach(([key, text]) => node("option", element).val(key).text(text));
        return value === undefined ? element : element.val(value);
    }

    // Requests ------------------------------------------------------------
    const read = (method, args) => frappe.xcall(api + method, args, "GET");
    async function show(load, render) {
        const ticket = revision.next();
        body.empty();
        notice(body, __("Loading…"));
        try {
            const data = await load();
            if (!revision.current(ticket)) return;
            body.empty();
            render(data);
        } catch (error) {
            if (!revision.current(ticket)) return;
            body.empty();
            notice(body, error?.message || __("This view could not be loaded. Refresh or check your access."), true);
        }
    }
    const slow = new Set(["hand_over", "refresh_requirement", "decide"]);
    /** One action at a time. The server message explains a refusal. */
    async function act(control, method, args, done) {
        if (busy) return;
        busy = true;
        control.prop("disabled", true);
        if (slow.has(method) && args.decision !== "Rejected") frappe.show_alert({message: __("Current sources are being checked. This can take a few minutes."), indicator: "blue"}, 15);
        try {
            const result = await frappe.xcall(api + method, args);
            await done(result);
        } catch (error) {
            // Desk already shows the server message; keep the entered values.
        } finally {
            busy = false;
            control.prop("disabled", false);
        }
    }
    const message = text => frappe.show_alert({message: __(text), indicator: "green"});

    function open(name, argument) {
        const found = views.find(([key]) => key === name) || views[0];
        view = found[0];
        Object.entries(buttons).forEach(([key, tab]) => tab.attr("aria-selected", String(key === view)));
        return found[2](argument);
    }

    // Purchase Requirements -----------------------------------------------
    function openRequirements(chosen) {
        if (chosen) {
            return show(() => read("get_requirements", {run: chosen}), data => {
                const host = panel();
                const filters = node("div class='led-toolbar'", host);
                const first = input(filters, "Required from", "date"), last = input(filters, "Required to", "date");
                button(filters, "Choose another material plan", () => openRequirements());
                showRequirements(node("div", host), data, first, last);
            });
        }
        return show(() => read("find_runs", {company: company.get_value()}), runs => {
            const host = panel();
            if (!runs.length) {
                notice(host, __("No material plan is available. Save a plan in MM Planning first."));
                button(host, "Open MM Planning", () => frappe.set_route("demand-forecast-explorer"), true);
                return;
            }
            const filters = node("div class='led-toolbar'", host);
            const run = select(filters, "Material plan", runs.map(row => [row.name, `${row.name} · ${day(row.as_of_date)}`]), runs[0].name);
            const first = input(filters, "Required from", "date"), last = input(filters, "Required to", "date");
            const result = node("div", host);
            const load = async () => {
                const ticket = revision.next();
                result.empty();
                notice(result, __("Loading…"));
                try {
                    const data = await read("get_requirements", {run: run.val()});
                    if (!revision.current(ticket)) return;
                    result.empty();
                    showRequirements(result, data, first, last);
                } catch (error) {
                    if (revision.current(ticket)) notice(result.empty(), __("This material plan could not be loaded."), true);
                }
            };
            run.on("change", load);
            return load();
        });
    }

    function showRequirements(host, data, first, last) {
        const selected = new Set();
        if (!data.is_today) notice(host, __("This plan was calculated on {0}. Calculate a new plan today before you hand over.", [day(data.planning_date)]), true);
        node("p class='led-meta text-muted'", host, __("Purchase into {0}. Quantities already exclude stock, confirmed receipts and open requests.", [data.warehouse]));
        table(host, [...(data.can_hand_over ? ["Select"] : []), "Item", "To buy#", "UOM", "First needed", "Last needed", "In stock#", "Confirmed receipts#", "Open requests#", "Proposals"],
            data.items.map(item => [
                ...(data.can_hand_over ? [cell => node("input type='checkbox'", cell).attr("aria-label", __("Select {0}", [item.item]))
                    .on("change", function () { selected[this.checked ? "add" : "delete"](item.item); update(); })] : []),
                cell => {
                    node("div", cell, item.item_name || item.item);
                    if (item.item_name && item.item_name !== item.item) node("div class='text-muted'", cell, item.item);
                    if (item.excluded.length) node("div class='led-warning'", cell, __("{0} rows need review in MM Planning and are not included.", [item.excluded.length]));
                },
                grouped(item.required_qty), item.uom, day(item.first_required_date), day(item.last_required_date),
                grouped(item.available_stock), grouped(item.confirmed_receipts), grouped(item.open_requests),
                cell => item.proposals.forEach(row => node("button type='button' class='btn btn-link btn-sm p-0'", node("div", cell),
                    `${row.name} · ${__(row.state)}`).on("click", () => open("comparison", row.name))),
            ]));
        const rows = details(host, "Daily requirement rows");
        data.items.forEach(item => {
            node("h4", rows, item.item_name || item.item);
            table(rows, ["Needed on", "Quantity#", "Order by", "For product", "Note"], item.rows.map(row =>
                [day(row.required_date), grouped(row.qty), day(row.release_date), row.finished_item, row.past ? __("Required date has passed") : row.warnings.join(" ")]));
        });
        if (!data.can_hand_over) return;
        // Several approved forecasts cover the same demand: the planner chooses, the system never does.
        const choice = node("div", host);
        let conflict = false, confirmed = false;
        const actions = node("div class='led-toolbar led-selected'", host);
        const count = node("strong", actions);
        const send = button(actions, "Hand over to Purchasing", () => act(send, "hand_over",
            {run: data.run, items: [...selected], first: first.val() || null, last: last.val() || null, forecast: confirmed ? data.forecast_version : null}, result => {
                message("Handed over to Purchasing. Nothing has been ordered.");
                return open("comparison", result.length === 1 ? result[0].name : undefined);
            }), true);
        node("span class='text-muted'", actions, __("The plan is calculated again before hand-over. Leave the dates empty to include the whole plan."));
        function update() {
            const needed = data.items.some(item => selected.has(item.item) && item.other_forecasts);
            if (needed !== conflict) {
                [conflict, confirmed] = [needed, false];
                choice.empty();
                if (conflict) {
                    const label = __("Use {0} for this purchase", [data.forecast_version]);
                    notice(choice, __("More than one approved forecast covers the selected demand. This plan uses {0}. To use another one, calculate a plan with it in MM Planning.", [data.forecast_version]), true);
                    node("input type='checkbox'", node("label class='led-inline'", choice, label)).attr("aria-label", label)
                        .on("change", function () { confirmed = this.checked; update(); });
                }
            }
            count.text(__("{0} selected", [selected.size]));
            send.prop("disabled", !selected.size || (conflict && !confirmed));
        }
        update();
    }

    // Proposals -----------------------------------------------------------
    function openProposals(name) {
        return name ? openProposal(name) : listProposals({page: 1, state: ""});
    }

    function listProposals(filter) {
        return show(() => read("list_proposals", {company: company.get_value(), state: filter.state || null, page: filter.page}), data => {
            const host = panel("Purchase proposals");
            const state = select(node("div class='led-toolbar'", host), "Status", [["", __("All statuses")],
                ...["Draft", "Pending Approval", "Approved", "Rejected", "Superseded", "Cancelled"].map(value => [value, __(value)])], filter.state);
            state.on("change", () => listProposals({page: 1, state: state.val()}));
            if (!data.rows.length) return notice(host, __("No proposals. A Production Planner hands over requirements first."));
            const priced = data.rows.some(row => "net_amount" in row);
            table(host, ["Proposal", "Item", "Status", "Required#", "First needed", "Supplier", "Order quantity#", ...(priced ? ["Goods cost#"] : []), "In time", "Requirement"],
                data.rows.map(row => [cell => node("button type='button' class='btn btn-link btn-sm p-0'", cell, row.name).on("click", () => openProposal(row.name)),
                    row.item_code, __(row.state), grouped(row.required_qty), day(row.first_required_date), row.supplier, grouped(row.order_qty),
                    ...(priced ? [grouped(row.net_amount)] : []), __(answers[row.delivery_fit] || "–"), freshness(row)]));
            ledPlanningUI.pager(host, data.page, data.size, data.total, next => listProposals({...filter, page: next}));
        });
    }

    const freshness = row => row.freshness === "Changed" ? __("Changed") : row.checked_today ? __("Checked today") : __("Last checked {0}", [day(row.checked_at)]);

    function openProposal(name) {
        return show(() => read("get_proposal", {proposal: name}), data => {
            const bar = node("div class='led-toolbar'", body);
            button(bar, "All proposals", () => listProposals({page: 1, state: ""}));
            const reload = () => openProposal(name);
            const send = (control, method, args = {}, done = reload) => act(control, method, {proposal: name, modified: data.modified, ...args}, done);
            const head = panel();
            node("h3", head, `${data.name} · ${data.item_code}`);
            const nativeActivity = data.linkage?.status && data.linkage.status !== "None";
            if (nativeActivity) notice(head, __("{0}. See the purchasing records below.", [__(data.state)]));
            else notice(head, data.state === "Approved" ? __("Approved as a purchasing decision. Nothing has been ordered.")
                : __("{0}. Nothing has been ordered.", [__(data.state)]));
            facts(head, [["To buy", `${grouped(data.required_qty)} ${data.stock_uom}`], ["Needed", `${day(data.first_required_date)} – ${day(data.last_required_date)}`],
                ["Requirement", freshness(data)], ["Revision", String(data.revision)]]);
            if (data.freshness_reason) notice(head, __(data.freshness_reason), true);
            const actions = node("div class='led-toolbar'", head);
            if (data.actions.refresh) {
                const check = button(actions, "Check requirement now", () => send(check, "refresh_requirement", {}, async result => {
                    await reload();
                    if (result.changes.length) changes(result.changes);
                    else message("The requirement is unchanged.");
                }));
            }
            if (data.actions.withdraw) { const back = button(actions, "Withdraw", () => send(back, "withdraw")); }
            if (data.actions.revise) {
                const again = button(actions, "Prepare new revision", () => act(again, "revise", {proposal: name}, result => openProposal(result.name)));
            }
            if (data.actions.cancel) {
                const stop = button(actions, "Cancel proposal", () => ask("Cancel proposal", "Reason", true, reason => send(stop, "cancel", {reason})));
            }
            if (data.actions.edit) edit(data, send);
            else compare(data);
            if (data.actions.decide) decide(data, send);
            if (data.actions.decide_blocked) notice(body, __("You prepared or submitted this revision. Another manager must decide."), true);
            execution(data);
            evidence(data);
        });
    }

    function ask(title, label, required, done) {
        frappe.prompt([{fieldname: "reason", fieldtype: "Small Text", label: __(label), reqd: required ? 1 : 0}], values => done(values.reason), __(title), __("Confirm"));
    }

    function changes(rows) {
        const host = panel("What changed").prependTo(body);
        table(host, ["Needed on", "Expected#", "Now#", "Reason"], rows.map(row => [day(row.required_date), grouped(row.expected), grouped(row.current), row.reason || ""]));
    }

    const shortage = row => row.shortages.length ? row.shortages.slice(0, 3).map(part => __("{0} short from {1} to {2}",
        [grouped(part.qty), day(part.from), day(part.to)])).join("; ") + (row.shortages.length > 3 ? " …" : "")
        : row.delivery_fit === "Not confirmed" ? __("Not confirmed") : __("None");

    function compare(data, host = panel("Supplier comparison")) {
        if (!data.alternatives.length) return notice(host, __("No supplier has been compared yet."));
        const ranking = data.decision?.ranking || data.ranking || {}, pricing = data.pricing || {};
        const priced = Object.keys(pricing).length > 0;
        const label = row => [row.key === ranking.recommended ? __("Recommended") : "", row.selected ? __("Selected") : "",
            row.key === ranking.recommended_releasable && row.key !== ranking.recommended ? __("Best that fits release rules") : ""].filter(Boolean).join(" · ");
        table(host, ["Supplier", "Order quantity#", "Excess#", "First receipt", "In time", "Shortage", ...(priced ? ["Goods cost#", "With tax#"] : []), "May arrive late by#"],
            data.alternatives.map(row => [cell => {
                node("strong", cell, row.supplier);
                if (label(row)) node("div", cell).append(node("span class='led-status'", cell, label(row)));
            }, grouped(row.ordered_qty), grouped(row.excess_qty), day(row.deliveries.map(line => line.receipt_date).filter(Boolean).sort()[0]),
            __(answers[row.delivery_fit]), shortage(row),
            ...(priced ? [grouped(pricing[row.key]?.net_amount), pricing[row.key]?.gross_amount ? grouped(pricing[row.key].gross_amount) : __("Tax not determined")] : []),
            row.delay_days === null ? "–" : __("{0} days", [row.delay_days])]));
        const main = data.alternatives.find(row => row.selected) || data.alternatives.find(row => row.key === ranking.recommended);
        if (priced && ranking.recommended === null) notice(host, __("No supplier can be recommended: none is eligible, priced and in time."), true);
        (ranking.warnings || []).forEach(text => notice(host, text, true));
        if (ranking.reasons) {
            const list = node("ul", details(host, "Why"));
            data.alternatives.forEach(row => node("li", list, `${row.supplier}: ${ranking.reasons[row.key] || ""}`));
        }
        if (!main) return;
        node("h4", host, __("Five checks · {0}", [main.supplier]));
        table(host, ["Check", "Answer", "Explanation"], [
            [__("Supplier can be used"), main.eligible ? __("Yes") : __("No"), main.blocks.join(" ") || main.notices.join(" ")],
            [__("Delivers in time"), __(answers[main.delivery_fit]), main.reasons.join(" ")],
            [__("Fits the release rules"), __(answers[main.release_fit]), main.release_limits.join(" ")],
            [__("Remaining shortage"), shortage(main), Number(main.open_qty) ? __("{0} not covered from {1}", [grouped(main.open_qty), day(main.open_from)]) : ""],
            [__("Release available now"), cell => availability(cell, data.name), __("Set by the site administrator. An approval here does not change it.")],
        ]);
        const sources = details(host, "Deliveries and sources");
        data.alternatives.forEach(row => {
            node("h4", sources, row.supplier);
            table(sources, ["Order on", "Latest order date", "Expected receipt", `Quantity#`, "UOM"], row.deliveries.map(line =>
                [day(line.order_date), day(line.latest_order_date), day(line.receipt_date), grouped(line.purchase_qty), row.uom]));
            const price = pricing[row.key]?.price, known = row.evidence;
            const lines = [price ? __("Price {0} per {1} from {2} {3}{4}", [grouped(price.unit_price), price.uom, __(price.source_type), price.source_name,
                price.valid_to ? __(", valid to {0}", [day(price.valid_to)]) : ""]) : "",
            known.lead ? __("Lead time {0} days ({1})", [known.lead.days ?? "–", known.lead.source]) : __("Lead time not confirmed"),
            known.minimum ? __("Minimum {0}", [grouped(known.minimum.qty)]) : "", known.packing ? __("Packing multiple {0}", [grouped(known.packing.qty)]) : "",
            known.terms ? __("Payment terms {0}", [known.terms.template]) : __("No payment terms"),
            pricing[row.key]?.different_quantity ? __("Quoted for a different quantity") : "",
            row.history ? __("Last 12 months: {0} receipts on time, {1} late", [row.history.on_time_receipts, row.history.late_receipts]) : "", ...row.notices];
            const list = node("ul", sources);
            lines.filter(Boolean).forEach(text => node("li", list, text));
        });
        node("p class='text-muted'", sources, __("ERPNext Pricing Rules are not applied in this comparison."));
    }

    function availability(cell, name) {
        cell.text(__("Checking…"));
        read("get_release_availability", {proposal: name}).then(result => cell.text(result.available ? __("Yes") : __("No"))).catch(() => cell.text(__("Not available")));
    }

    // Preparation ---------------------------------------------------------
    function edit(data, send) {
        const host = panel("Prepare alternatives");
        const list = node("div", host);
        const rows = [];
        let outcome = {alternatives: data.alternatives, pricing: data.pricing, ranking: data.decision?.ranking || {}};
        read("get_supplier_sources", {proposal: data.name}).then(found => {
            node("datalist id='led-supplier-options'", host).append(found.suppliers.map(name => $("<option>").val(name)));
            if (!rows.length) (data.specs?.length ? data.specs : found.suppliers.map(supplier => ({supplier}))).forEach(add);
            if (!found.suppliers.length) notice(host, __("No supplier price exists. Create a Request for Quotation, then record the Supplier Quotation."), true);
        }).catch(() => notice(host, __("Suppliers could not be loaded."), true));

        function add(spec = {}) {
            if (rows.length >= 10) return;
            const box = node("div class='led-toolbar'", list), row = {key: String(spec.key || rows.reduce((top, item) => Math.max(top, Number(item.key) || 0), 0) + 1), lines: []};
            row.supplier = input(box, "Supplier", "text", spec.supplier || "").attr("list", "led-supplier-options");
            row.source = spec.price_source || null;
            row.choice = node("div", box);
            const lines = node("div", box);
            const addLine = (line = {}) => {
                const part = node("div class='led-toolbar'", lines);
                const entry = {date: input(part, "Order on", "date", line.order_date || frappe.datetime.get_today()),
                    qty: input(part, "Quantity (empty = automatic)", "number", line.qty ?? "")};
                row.lines.push(entry);
                if (row.lines.length > 1) button(part, "Remove delivery", () => { row.lines.splice(row.lines.indexOf(entry), 1); part.remove(); });
            };
            (spec.deliveries?.length ? spec.deliveries : [{}]).forEach(addLine);
            button(box, "Add delivery", () => addLine());
            button(box, "Remove supplier", () => { rows.splice(rows.indexOf(row), 1); box.remove(); });
            rows.push(row);
        }
        const specs = () => rows.filter(row => row.supplier.val().trim()).map(row => ({key: row.key, supplier: row.supplier.val().trim(),
            ...(row.source ? {price_source: row.source} : {}),
            deliveries: row.lines.map(line => ({order_date: line.date.val(), ...(line.qty.val() !== "" ? {qty: line.qty.val()} : {})}))}));

        const bar = node("div class='led-toolbar'", host);
        button(bar, "Add supplier", () => add());
        const calculate = button(bar, "Compare", () => act(calculate, "preview_alternatives", {proposal: data.name, alternatives: specs()}, result => {
            outcome = result;
            review();
        }), true);
        const shown = node("div", host), form = node("div", host);

        function review() {
            shown.empty();
            form.empty();
            if (!outcome.alternatives.length) return;
            compare({name: data.name, ...outcome, decision: {ranking: outcome.ranking}}, node("div", shown));
            outcome.alternatives.filter(row => row.needs_choice || outcome.pricing[row.key].options.length > 1).forEach(row => {
                const target = rows.find(item => item.key === row.key), options = outcome.pricing[row.key].options;
                if (!target) return;
                target.choice.empty();
                const pick = select(target.choice, "Price source", [["", __("Automatic")], ...options.map((option, index) => [String(index),
                    `${__(option.source_type)} ${option.source_name} · ${grouped(option.unit_price)} ${option.currency}/${option.uom}`])],
                String(Math.max(options.findIndex(option => option.source_name === target.source?.name && (option.source_row || null) === (target.source?.row || null)), -1)).replace("-1", ""));
                pick.on("change", () => {
                    const option = options[pick.val()];
                    target.source = option ? {type: option.source_type, name: option.source_name, row: option.source_row} : null;
                });
            });
            const fieldsHost = node("div class='led-toolbar'", form);
            const chosen = select(fieldsHost, "Selected supplier", outcome.alternatives.map(row => [row.key, row.supplier]),
                outcome.alternatives.find(row => row.selected)?.key || outcome.ranking.recommended || outcome.alternatives[0].key);
            const reason = input(fieldsHost, "Reason", "text", data.decision?.reason || "");
            const percent = input(fieldsHost, "Planned advance %", "number", data.decision?.planned_advance?.percent || "");
            const why = input(fieldsHost, "Reason for the advance", "text", data.decision?.planned_advance?.reason || "");
            node("p class='text-muted'", form, __("A reason is needed when the selection is not recommended, is late or contains excess. The planned advance is an assumption and only dates part of the amount."));
            const save = button(node("div class='led-toolbar'", form), "Save comparison", () => send(save, "save_alternatives", {alternatives: specs(), selected: chosen.val(),
                reason: reason.val(), planned_advance: percent.val() ? {percent: percent.val(), reason: why.val()} : null}));
        }
        if (data.alternatives.length) {
            review();
            if (data.actions.submit && data.alternatives.some(row => row.selected)) {
                const submit = button(node("div class='led-toolbar led-selected'", host), "Submit for approval", () => send(submit, "submit_proposal"), true);
                if (!data.checked_today || data.freshness !== "Current") {
                    submit.prop("disabled", true);
                    notice(host, __("The Production Planner must check the requirement today before you submit."), true);
                }
            }
        }
    }

    function decide(data, send) {
        const host = panel("Decision");
        const replace = new Set();
        if (data.overlapping.length) {
            notice(host, __("An approved proposal already covers this period. Select it to replace it."), true);
            data.overlapping.forEach(name => node("input type='checkbox'", node("label class='led-inline'", host, name))
                .on("change", function () { replace[this.checked ? "add" : "delete"](name); }));
        }
        const reason = input(host, "Comment", "text");
        const bar = node("div class='led-toolbar'", host);
        const yes = button(bar, "Approve", () => send(yes, "decide", {decision: "Approved", reason: reason.val(), replace: [...replace]}), true);
        const no = button(bar, "Reject", () => send(no, "decide", {decision: "Rejected", reason: reason.val()}));
        node("p class='text-muted'", host, __("The requirement and every source are checked again. Approval creates no order, request or release."));
    }

    function execution(data) {
        if (!data.approved_at) return;
        const link = data.linkage, host = panel("Requested, ordered and received");
        if (link.status === "Needs Review") notice(host, __("A linked document needs review. Quantities below may be incomplete."), true);
        if (link.other_supplier) notice(host, __("Ordered from a different supplier than approved."), true);
        table(host, ["Stage", `Quantity (${data.stock_uom})#`], [["Not requested", link.not_requested], ["Requested, not ordered", link.requested],
            ["On order, not received", link.on_order], ["Received", link.received]].map(([label, value]) => [__(label), grouped(value)]));
        if (link.invoice_review) notice(host, __("An invoice needs review before its quantity can be confirmed."), true);
        if (link.invoiced !== null && link.invoiced !== undefined)
            node("p", host, __("Invoiced separately from stock stages: {0} {1}", [grouped(link.invoiced), data.stock_uom]));
        if (link.documents.length) {
            const list = node("div class='led-toolbar'", host);
            link.documents.forEach(row => button(list, row.name, () => frappe.set_route("Form", row.doctype, row.name)));
        }
    }

    function evidence(data) {
        const need = details(body, "Requirement rows");
        table(need, ["Needed on", "Quantity#", "For product", "Note"], data.requirement.rows.map(row =>
            [day(row.required_date), grouped(row.qty), row.finished_item, row.past ? __("Required date has passed") : row.warnings.join(" ")]));
        data.requirement.excluded.forEach(row => notice(need, __("{0} on {1} is not included: {2}", [grouped(row.qty), day(row.required_date), row.reasons.join(" ")]), true));
        const past = details(body, "History");
        table(past, ["When", "Who", "Action"], data.history.map(row => [frappe.datetime.str_to_user(row.at), row.user,
            row.forecast_chosen ? __("{0}, forecast {1} chosen among {2} approved", [__(row.action), row.forecast_chosen, row.other_forecasts + 1]) : __(row.action)]));
        if (data.decision?.comment) node("p", past, __("Comment: {0}", [data.decision.comment]));
        if (data.decision?.reason) node("p", past, __("Reason for the selection: {0}", [data.decision.reason]));
    }

    // Payment Projection --------------------------------------------------
    let range = {};
    function openPayments(options = {}) {
        range = {...range, page: 1, bucket: null, ...options};
        return show(() => read("get_payment_projection", {company: company.get_value(), to_date: range.to || null, paid_from: range.from || null,
            supplier: range.supplier || null, bucket: range.bucket, page: range.page}), showPayments);
    }

    function showPayments(data) {
        const money = (value, right = true) => right && value !== null && value !== undefined ? grouped(value) : __("Not available to your role");
        const {lines, totals, rights} = data;
        const host = panel("Expected purchasing payments");
        const filters = node("div class='led-toolbar'", host);
        const to = input(filters, "Payments until", "date", data.to_date), from = input(filters, "Paid since", "date", data.paid_from);
        const supplier = input(filters, "Supplier", "text", range.supplier || "");
        button(filters, "Apply", () => openPayments({to: to.val(), from: from.val(), supplier: supplier.val().trim()}));
        node("p class='led-meta text-muted'", host, __("{0}, tax included. This is expected purchasing payment, not a bank balance.", [data.currency]));
        table(host, ["Category", "Amount#", "Meaning"], [
            [__("Projected, checked today"), money(lines.projected_verified, rights.projected), __("Approved, fits the release rules, not ordered yet")],
            [__("Projected, check needed"), money(lines.projected_pending, rights.projected), __("Approved, last checked before today")],
            [__("Projected, advisory only"), money(lines.projected_advisory, rights.projected), rights.projected && Number(lines.projected_advisory_pending)
                ? __("Does not fit the release rules; {0} of it was last checked before today", [grouped(lines.projected_advisory_pending)]) : __("Does not fit the release rules")],
            [__("Committed"), money(lines.committed, rights.committed), data.incomplete_committed
                ? __("Incomplete. See orders with advances under Unresolved.") : __("Ordered, not invoiced, less advance on the order")],
            [__("Payable"), money(lines.payable, rights.payable), __("Open balance of supplier invoices")],
            [__("Paid since {0}", [day(data.paid_from)]), money(data.paid, rights.paid), data.incomplete_paid
                ? __("Incomplete. See payments with deductions under Unresolved.") : __("Already spent; excluded from future payments.")],
        ]);
        if (totals.everything === null) notice(host, rights.projected && rights.committed && rights.payable
            ? __("A combined total is unavailable while amounts are incomplete.")
            : __("A combined total needs access to projected, committed and payable amounts."));
        else table(host, ["Total of future payments", "Amount#"], [["Everything", totals.everything], ["Without amounts that need a check", totals.without_pending],
            ["Without advisory-only amounts", totals.without_advisory], ["Without both", totals.without_both]].map(([label, value]) => [__(label), grouped(value)]));
        Object.entries(data.before_tax).filter(([, value]) => Number(value)).forEach(([key, value]) =>
            notice(host, __("{0} before tax is not in the totals because its tax is not determined ({1}).", [grouped(value), __(key)]), true));
        if (data.foreign_currency.length) notice(host, __("{0} documents in another currency are not included.", [data.foreign_currency.length]), true);

        const weeks = panel("By week");
        const bucketName = key => ({overdue: __("Before today"), later: __("After {0}", [day(data.to_date)]), undetermined: __("Date not determined")}[key] || __("Week of {0}", [day(key)]));
        if (!data.weeks.length) notice(weeks, __("No expected payment in this scope."));
        else table(weeks, ["Period", "Projected#", "Committed#", "Payable#", ...(totals.everything === null ? [] : ["Total#"])], data.weeks.map(row =>
            [cell => node("button type='button' class='btn btn-link btn-sm p-0'", cell, bucketName(row.bucket)).on("click", () => openPayments({bucket: row.bucket})),
                money(row.projected, rights.projected), money(row.committed, rights.committed), money(row.payable, rights.payable), ...(totals.everything === null ? [] : [grouped(row.total)])]));
        const entries = details(weeks, range.bucket ? `${bucketName(range.bucket)}` : "Payments in detail");
        if (range.bucket) { entries.prop("open", true); button(entries, "Show all periods", () => openPayments()); }
        table(entries, ["Date", "Date basis", "Category", "Supplier", "Document", "Amount#", "Note"], data.entries.map(row => [day(row.date), __(row.basis),
            __({projected: "Projected", committed: "Committed", payable: "Payable"}[row.category]), row.supplier, cell => row.document
                ? node("button type='button' class='btn btn-link btn-sm p-0'", cell, row.document).on("click", () => row.category === "projected" ? open("comparison", row.document)
                    : frappe.set_route("Form", row.document_type, row.document)) : cell.text(row.item || "–"),
            grouped(row.amount), [row.part, row.note, row.taxed ? "" : "Before tax", row.releasable ? "" : "Advisory only"].filter(Boolean).map(text => __(text)).join(" · ")]));
        ledPlanningUI.pager(entries, data.page, data.page_size, data.entry_count, next => openPayments({bucket: range.bucket, page: next}));

        if (data.review.length) table(panel("Needs review, not counted"), ["Proposal", "Supplier", "Item", "Amount#", "Reason"], data.review.map(row =>
            [row.document || "–", row.supplier, row.item, grouped(row.amount), __(row.reason)]));
        if (data.unresolved.length) table(panel("Unresolved, not counted"), ["Document", "Supplier", "Amount#", "Reason"], data.unresolved.map(row =>
            [row.document, row.supplier, grouped(row.amount), __(row.reason)]));
        if (data.advances.length) table(details(body, "Advances on orders"), ["Order", "Supplier", "Planned#", "Paid#", "Still on the order#", "Moved to invoices#", "Still expected#"],
            data.advances.map(row => [row.order, row.supplier, ...["planned", "cash_paid", "on_order", "on_invoices", "expected"].map(key => grouped(row[key]))]));
        if (data.unallocated?.length) table(details(body, "Payments without an order or invoice"), ["Payment", "Date", "Supplier", "Amount#", "Reason"],
            data.unallocated.map(row => [row.entry, day(row.date), row.supplier, grouped(row.amount), __(row.reason)]));
        if (data.other_settlements?.length) table(details(body, "Balance changes that are not payments"), ["Invoice", "Source", "Document", "Amount#"],
            data.other_settlements.map(row => [row.invoice || "–", __(row.voucher_type), row.voucher, grouped(row.amount)]));
        if (data.reconciliation?.length) table(details(body, "Planned against actual"), ["Documents", "Result", "Planned value#", "Price difference#", "Tax difference#", "Quantity difference#", "Unresolved#"],
            data.reconciliation.map(row => [[...row.proposals, ...row.documents].join(", "), __(row.status), ...["original", "price_variance", "tax_variance", "quantity_variance", "unresolved"].map(key => grouped(row[key]))]));
    }

    // Start ---------------------------------------------------------------
    views.forEach(([key, label]) => {
        buttons[key] = node("button type='button' class='btn' role='tab'", tabs, __(label)).on("click", () => open(key));
    });
    const ready = asset.then(async () => {
        revision = ledPlanningUI.revision();
        let current;
        company = ledPlanningUI.control(fields, () => {
            if (company && company.get_value() !== current) { current = company.get_value(); open(view || views[0][0]); }
        }, "company", "Company", "Link", {options: "Company", reqd: 1});
        current = frappe.defaults.get_user_default("Company");
        await company.set_value(current);
        page.set_primary_action(__("Refresh"), () => open(view));
    });
    $(wrapper).on("show", () => ready.then(() => {
        const [, name] = frappe.get_route();
        if (name?.startsWith("LED-PP-") && proposals) return open("comparison", name);
        if (name && planning) return open("requirements", name);
        if (!view) return open(views[0][0]);
    }));
};
