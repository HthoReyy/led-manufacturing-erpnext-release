/** Production Cost: what one product should cost, what a Work Order has cost so far, and why they differ. Reads only. */
frappe.pages["production-cost"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("Production Cost"), single_column: true});
    const root = $("<div class='led-planning-ui led-experience'>").appendTo(page.main);
    const fields = $("<div class='led-fields'>").appendTo(root);
    const body = $("<div aria-live='polite'>").appendTo(root);
    const api = "led_planning.adapters.production_cost.";
    const assets = frappe.require(["led_planning_ui", "led_production_ui"].map(name => `/assets/led_planning/js/${name}.js`));
    const tabs = [["standard", "Standard cost"], ["batch", "Production batch"], ["difference", "Differences"], ["sources", "Data sources"]];
    let ui, ready = false, quiet = false, ticket = 0, tab = "standard", data = null, listPage = 1;

    const company = control("company", "Company", "Link", {options: "Company", reqd: 1, change: () => changed("company")});
    const item = control("item", "Product", "Link", {options: "Item", change: () => changed("item"), get_query: () => ({filters: {is_stock_item: 1, has_variants: 0}})});
    const order = control("work_order", "Work Order", "Link", {options: "Work Order", change: () => changed("order"), get_query: () => ({filters: {docstatus: 1,
        ...(company.get_value() ? {company: company.get_value()} : {}), ...(item.get_value() ? {production_item: item.get_value()} : {})}})});
    const baseline = control("baseline", "Cost baseline", "Select", {options: "", change: () => changed("baseline")});

    page.set_primary_action(__("Refresh"), () => load());
    $(wrapper).off(".ledProductionCost").on("show.ledProductionCost", () => { if (ready) open(); }).on("hide.ledProductionCost", () => { ticket++; });
    const preferred = frappe.defaults.get_default("company");
    Promise.all([assets, preferred ? company.set_value(preferred) : null]).catch(() => {}).then(() => {
        ui = window.ledProductionUI;
        if (!ui) return body.text(__("The page controls could not load. Refresh Desk to retry."));
        ready = true;
        open();
    });

    function control(fieldname, label, fieldtype, properties) {
        return frappe.ui.form.make_control({parent: $("<div>").appendTo(fields), render_input: true, df: {fieldname, label: __(label), fieldtype, ...properties}});
    }

    /** Fill several fields as one change. */
    async function fill(values) {
        quiet = true;
        try {
            for (const [field, value] of values) if ((field.get_value() || "") !== (value || "")) await field.set_value(value || "");
        } finally { quiet = false; }
    }

    /** production-cost | production-cost / WORK ORDER. The route decides which order is open. */
    const routed = () => frappe.get_route()[0] === "production-cost" && frappe.get_route()[1] || "";

    async function open() {
        const name = routed();
        if (name !== (order.get_value() || "")) {
            // Desk checks a Link against its filters, so the product of the order before must go first.
            await fill([...(name ? [[company, ""], [item, ""]] : []), [order, name], [baseline, ""]]);
            tab = name ? "batch" : "standard";
        }
        load();
    }

    async function changed(which) {
        if (!ready || quiet) return;
        if (which === "company") await fill([[item, ""], [order, ""], [baseline, ""]]);
        if (which === "item") await fill([[order, ""], [baseline, ""]]);
        if (which === "order") await fill([[baseline, ""]]);
        listPage = 1;
        const name = order.get_value() || "";
        if (which !== "baseline") tab = name ? "batch" : "standard";
        if (name !== routed()) return frappe.set_route(...["production-cost", name].filter(Boolean));
        load();
    }

    async function load() {
        const mine = ++ticket;
        data = null;
        body.empty();
        const name = routed(), product = item.get_value();
        if (!name && !(company.get_value() && product)) {
            await choices([]);
            return ui.notice(body, __("Select a product to see its standard cost, or a Work Order to see what a batch has cost."));
        }
        ui.notice(body, __("Loading…"));
        try {
            const chosen = baseline.get_value() || undefined;
            const found = await frappe.xcall(api + (name ? "get_cost" : "get_standard"), name ? {work_order: name, baseline: chosen}
                : {company: company.get_value(), item: product, baseline: chosen}, "GET");
            if (mine !== ticket) return;
            if (name) await fill([[company, found.order.company], [item, found.order.item], [order, name]]);
            await choices(found.baselines, found.baseline?.approved ? found.baseline.name : "");
            if (mine !== ticket) return;
            data = found;
            draw();
        } catch (error) {
            if (mine !== ticket) return;
            body.empty();
            ui.notice(body, __(error?.message) || __("This cost could not be loaded. Check your access and try again."), true);
        }
    }

    async function choices(rows, selected) {
        const options = rows.map(row => ({value: row.name, label: `v${row.version} · ${__("from {0}", [ui.day(row.valid_from)])}`
            + (row.has_assumption ? " · " + __("with assumptions") : "") + (row.same_bom ? "" : " · " + __("other BOM"))}));
        baseline.df.options = [{value: "", label: rows.length ? "" : __("No approved baseline")}, ...options];
        baseline.refresh();
        await fill([[baseline, selected || ""]]);
    }

    // Figures ---------------------------------------------------------------------

    const missing = () => __("Not enough data");
    const round = (value, digits) => String(Number(Number(value).toFixed(digits)));
    const money = value => value === null || value === undefined ? missing() : ui.qty(round(value, 2)).replace("-", "−");
    const signed = value => value === null || value === undefined ? missing() : (Number(round(value, 2)) > 0 ? "+" : "") + money(value);
    const amount = (value, uom) => value === null || value === undefined ? "–" : ui.qty(round(value, 4), uom);
    const minutes = value => value === null || value === undefined ? missing() : __("{0} min", [ui.qty(round(value, 2))]);
    const strong = value => cell => ui.node("strong", cell, value);
    const named = (code, name, extra) => cell => {
        ui.node("div", cell, name || code);
        if (name && name !== code) ui.node("div class='small text-muted'", cell, code);
        if (extra) ui.node("div class='small text-muted'", cell, extra);
    };
    const open_record = (doctype, name, text) => cell => {
        ui.record(cell, doctype, name, __("Not available to you"));
        if (text) ui.node("div class='small text-muted'", cell, text);
    };

    function draw() {
        body.empty();
        if (data.order) summary();
        else standardSummary();
        const bar = ui.node("div class='led-tabs' role='tablist'", body);
        const shown = data.order ? tabs : tabs.filter(([key]) => ["standard", "batch"].includes(key));
        if (!shown.some(([key]) => key === tab)) tab = "standard";
        const panel = ui.node("div role='tabpanel'", body);
        const buttons = shown.map(([key, label]) => {
            const one = ui.node("button type='button' class='btn' role='tab'", bar, __(label)).attr("data-tab", key);
            return one.on("click", () => { tab = key; paint(); });
        });
        const paint = () => {
            buttons.forEach((one, index) => one.attr("aria-selected", shown[index][0] === tab ? "true" : "false"));
            panel.empty();
            ({standard: drawStandard, batch: data.order ? drawBatch : drawOrders, difference: drawDifference, sources: drawSources})[tab](panel);
        };
        paint();
    }

    function standardSummary() {
        const std = data.standard;
        ui.node("p class='led-meta text-muted'", body, __("{0} · amounts in {1} per {2} · calculated at {3}", [data.item_name || data.item, data.currency, std?.uom || "–", ui.time(data.read_at)]));
        if (!std) return ui.notice(body, __(data.baseline.reason) || missing(), true);
        approval();
        ui.tiles(body, [["Standard cost of one unit", money(std.total)], ["Material", money(std.composition.material)],
            ["Operation work", money(work(std.composition))], ["Lot size", ui.qty(std.lot, std.uom)]]);
    }

    const work = parts => ["combined", "labour", "machine", "overhead"].reduce((sum, key) => sum + Number(parts[key]), 0);

    function approval() {
        const source = data.baseline;
        if (!source.approved) ui.notice(body, __(source.reason) || __("No approved baseline. These figures are calculated from the BOM of today and are not compared with any batch."), true);
    }

    function summary() {
        const {order: wo, recorded, process, comparison} = data;
        const line = ui.node("div class='led-toolbar'", body);
        ui.node("h3 class='m-0'", line, wo.item_name || wo.item);
        ui.record(line, "Work Order", wo.name);
        ui.chip(line, data.state);
        ui.node("p class='led-meta text-muted'", body, __("Amounts in {0} · quantities in {1} · calculated at {2}", [data.currency, wo.uom, ui.time(data.read_at)]));
        approval();
        const good = Number(recorded.good);
        ui.tiles(body, [
            ["Good output / planned", `${ui.qty(recorded.good)} / ${ui.qty(wo.qty, wo.uom)}`],
            ["Standard cost of one unit", comparison ? money(comparison.standard_unit) : data.baseline.approved ? money(data.standard.total) : missing()],
            ["Recorded value of one good unit", good ? money(recorded.unit) : missing()],
            ["Difference of one unit", !comparison ? missing() : data.conclusive ? signed(Number(recorded.unit) - Number(comparison.standard_unit)) : __("Not conclusive yet")],
            ["Recorded value of the good output", money(recorded.value)],
            ["Still in production, estimate", Number(process.units) || Number(process.value) ? money(process.value) : "0"]]);
        if (comparison && !data.conclusive) ui.notice(body, __("Do not read this batch as cheaper or dearer than the standard yet. The reasons are in the list below."), true);
        const rows = data.issues.filter(issue => issue.level !== "info");
        if (!rows.length) return;
        const box = ui.node("details class='led-panel' open=''", body);
        ui.node("summary", box, __("What is missing or assumed ({0})", [rows.length]));
        const list = ui.node("ul class='mb-0'", box);
        [...rows].sort((x, y) => (y.level === "missing") - (x.level === "missing")).forEach(issue => {
            const entry = ui.node("li", list);
            ui.chip(entry, issue.level === "missing" ? "Not enough data" : issue.code.startsWith("assumed") ? "Assumption" : "Note");
            ui.node("span", entry, " " + explain(issue));
        });
    }

    function explain(issue) {
        const names = () => (issue.items || []).join(", ");
        const texts = {
            open_order: () => __("The Work Order is not finished: {0} of {1} are in stock. The cost can still change.", [ui.qty(issue.good), ui.qty(issue.planned)]),
            time_missing: () => Number(issue.planned_cost) ? __("No recorded time for {0}. ERPNext used the planned cost {1} instead.", [issue.operation, money(issue.planned_cost)])
                : __("No recorded time for {0}. ERPNext added no cost for it, so the recorded value is too low.", [issue.operation]),
            time_without_output: () => __("{0} has recorded time but no completed quantity, so its cost cannot be assigned to units.", [issue.operation]),
            time_not_absorbed: () => __("{0}: {1} of the recorded time is not in the value of the finished goods.", [issue.operation, money(issue.value)]),
            draft_time: () => __("{0} has {1} on a Job Card that is not submitted. It is not counted.", [issue.operation, minutes(issue.minutes)]),
            planned_work: () => __("{0} of the operating cost is a planned amount without an operation.", [money(issue.value)]),
            corrective_work: () => __("Corrective Job Cards cost {0}. ERPNext keeps this outside the finished goods.", [money(issue.value)]),
            disassembled: () => __("{0} units were disassembled. This page does not compare such a batch.", [ui.qty(issue.qty)]),
            separate_use: () => __("Material worth {0} was consumed by a separate entry and is not in the value of the finished goods.", [money(issue.value)]),
            material_left: () => __("{0} of {1} were issued but neither used nor returned.", [amount(issue.qty, issue.uom), issue.item]),
            repost: () => __("ERPNext still has {0} stock revaluations waiting. Recorded values can change.", [issue.count]),
            quantity_differs: () => __("The Work Order shows {0} produced but the stock ledger shows {1}.", [ui.qty(issue.order), ui.qty(issue.ledger)]),
            no_baseline: () => __("No approved cost baseline exists for this product, so differences are not calculated."),
            combined_rate: () => __("ERPNext holds one hour rate for labour and utilities. Direct labour and machine depreciation cannot be separated."),
            assumed_split: () => __("The division of the hour rate is an assumption: {0}", [issue.note]),
            overhead_missing: () => __("No document or rule covers general production overhead. It is not included."),
            assumed_overhead: () => __("The overhead rule is an assumption: {0}", [issue.note]),
            price_outlier: () => __("The stock value of {0} is more than 50% away from the standard price. Check the opening stock value before you draw a conclusion.", [names()]),
            shared_store: () => __("{0} was issued to this order at one value and consumed at another, because the production store is shared and ERPNext uses the oldest stock first. Effect: {1}.", [names(), signed(issue.value)]),
            shared_process: () => __("The same materials of {0} other Work Orders are or were in this production store. ERPNext does not say which pieces belong to which order, so the value still in production is an estimate.", [issue.count]),
            inside_unknown: () => __("The stock ledger does not prove which Work Orders made the sub-assemblies, so the work inside them is not known."),
            outside_material: () => __("{0} was used but is not in the standard.", [issue.item]),
            abnormal_loss: () => __("{0} units were lost above the normal rate.", [ui.qty(issue.qty)]),
            unexplained: () => __("{0} of the difference cannot be explained from the documents.", [signed(issue.value)]),
            other_bom: () => __("The selected baseline uses another BOM than this order ({0}).", [issue.bom]),
            later_baseline: () => __("The baseline starts on {0}, after this order started on {1}.", [ui.day(issue.valid_from), ui.day(issue.start)]),
            cancelled: () => __("{0} cancelled documents are ignored.", [issue.count]),
            old_sub_rate: () => __("The BOM still holds {1} for {0}; its own BOM gives {2}. The baseline uses its own BOM.", [issue.item, money(issue.stored), money(issue.now)]),
            price_changed: () => __("The price list showed {2} for {0} when the baseline was prepared; the BOM holds {1}.", [issue.item, money(issue.stored), money(issue.now)]),
            no_price: () => __("{0} has no price in the BOM.", [issue.item]),
            no_rate: () => __("{0} has no time or no hour rate in the BOM.", [issue.operation]),
        };
        return (texts[issue.code] || (() => issue.code))();
    }

    // Standard --------------------------------------------------------------------

    const kinds = [["material", "Material", "Document"], ["combined", "Labour and utilities, not separated", "Document"], ["labour", "Direct labour"],
        ["machine", "Machine time and depreciation"], ["overhead", "Overhead inside the hour rate"]];

    function drawStandard(panel) {
        const std = data.standard;
        if (!std) return ui.notice(panel, __(data.baseline.reason) || missing(), true);
        const source = data.baseline;
        if (source.approved) {
            const line = ui.node("p", panel);
            ui.record(line, "LED Standard Cost Baseline", source.name);
            ui.node("span class='text-muted'", line, " " + __("version {0}, valid from {1}, lot size {2}, prepared by {3}, approved by {4}",
                [source.version, ui.day(source.valid_from), ui.qty(std.lot, std.uom), source.prepared_by, source.approved_by]));
        }
        ui.node("h4", panel, __("What one unit should cost"));
        const share = value => Number(std.total) ? round(100 * Number(value) / Number(std.total), 1) + "%" : "–";
        ui.table(panel, ["Cost", "One unit#", "Part of the total#", "Where it comes from"], [
            ...kinds.filter(([key]) => key === "material" || Number(std.composition[key])).map(([key, label]) => [__(label), money(std.composition[key]), share(std.composition[key]),
                key === "material" ? __("BOM quantity × BOM price, all levels") : key === "combined" ? __("BOM time × hour rate of the workstation")
                    : __("{0}: {1}", [__(std.split_source), std.split_note])]),
            ...(Number(std.composition.combined) ? [[__("Direct labour, machine depreciation"), missing(), "–", __("ERPNext holds one combined rate")]] : []),
            [strong(__("Standard cost")), strong(money(std.total)), "100%", ""],
            [__("General overhead, outside the total"), std.overhead ? money(std.overhead.amount) : missing(), "–",
                std.overhead ? __("{0} × {1}. {2}: {3}", [money(std.overhead.rate), __(std.overhead.basis), __(std.overhead.source), std.overhead.note]) : __("No document and no rule")]]);
        const inside = std.operations.filter(op => !op.own).reduce((sum, op) => sum + Number(op.amount), 0);
        if (inside) ui.node("p class='text-muted small'", panel, __("Material and work of all levels. {0} of the work belongs to sub-assemblies: in a batch it is inside the value of the sub-assembly, not in the work of the order.", [money(inside)]));
        ui.node("h4", panel, __("Materials of this BOM"));
        ui.table(panel, ["Material", "For one unit#", "Price#", "Amount#", "Source"], std.direct.map(row => [named(row.item, row.item_name), amount(row.qty, row.uom), money(row.rate), money(row.amount),
            cell => {
                if (row.bom) { ui.record(cell, "BOM", row.bom); ui.node("div class='small text-muted'", cell, __("sub-assembly: its own material and work")); }
                else ui.node("span", cell, row.price ? __("{0}, price from {1}", [[row.price.list, row.price.supplier].filter(Boolean).join(" · "), ui.day(row.price.valid_from)]) : __("rate stored in the BOM"));
            }]));
        ui.node("h4", panel, __("Operation work"));
        ui.table(panel, ["Operation step", "For one unit#", "Hour rate#", "Amount#", "Source"], std.operations.map(op => [named(op.operation, null, op.own ? op.workstation : __("{0} · inside sub-assembly {1}", [op.workstation, op.item])),
            minutes(op.minutes), money(op.rate), money(op.amount), open_record("BOM", op.bom)]), "This BOM has no operations.");
        const more = ui.node("details class='mt-3'", panel);
        ui.node("summary", more, __("Raw material of all levels"));
        ui.table(more, ["Material", "For one unit#", "Price#", "Amount#"], std.exploded.map(row => [named(row.item, row.item_name), amount(row.qty, row.uom), money(row.rate), money(row.amount)]));
        std.warnings.forEach(warning => ui.notice(panel, explain(warning)));
    }

    function drawOrders(panel) {
        const host = ui.node("div", panel);
        const mine = ticket;
        ui.notice(host, __("Loading…"));
        frappe.xcall(api + "get_orders", {company: data.company, item: data.item, page: listPage}, "GET").then(found => {
            if (mine !== ticket) return;
            host.empty();
            ui.table(host, ["Work Order", "Status", "Good output / planned#", "Planned start", "Finished", "Cost"], found.rows.map(row => [open_record("Work Order", row.name), __(row.status),
                `${ui.qty(row.produced)} / ${ui.qty(row.qty, row.uom)}`, ui.day(row.planned_start_date), ui.day(row.status === "Completed" ? row.actual_end_date : null),
                cell => ui.button(cell, "Explain Cost", () => frappe.set_route("production-cost", row.name)).attr("aria-label", __("Explain the cost of {0}", [row.name]))]),
            "No submitted Work Order of this product is available to you.");
            if (listPage > 1 || found.more) {
                const bar = ui.node("div class='led-toolbar'", host);
                ui.button(bar, "Previous", () => { listPage--; panel.empty(); drawOrders(panel); }).prop("disabled", listPage === 1);
                ui.button(bar, "Next", () => { listPage++; panel.empty(); drawOrders(panel); }).prop("disabled", !found.more);
            }
        }).catch(() => { if (mine === ticket) { host.empty(); ui.notice(host, __("Work Orders could not be loaded."), true); } });
    }

    // Batch -----------------------------------------------------------------------

    const nature = state => cell => ui.chip(cell, state);

    function drawBatch(panel) {
        const {recorded, process, comparison, order: wo} = data, good = Number(recorded.good);
        const each = value => good ? money(Number(value) / good) : missing();
        ui.node("h4", panel, good ? __("Value of the {0} good units in stock", [ui.qty(recorded.good, wo.uom)]) : __("No good unit is in stock yet"));
        const rows = [[__("Material and sub-assemblies used"), money(recorded.material), each(recorded.material), nature("Recorded"), __("Stock Ledger of the Manufacture entries")],
            [__("Operation work, estimated from recorded time"), money(recorded.work), each(recorded.work), nature("Estimated"), __("Job Card time × hour rate, as ERPNext added it")]];
        if (Number(recorded.other)) rows.push([__("Other costs on the entries"), money(recorded.other), each(recorded.other), nature("Recorded"), __("Additional costs and by-products")]);
        rows.push([__("Rounding or not explained"), signed(recorded.residual), "", "", ""],
            [strong(__("Value of finished goods")), strong(money(recorded.value)), strong(good ? money(recorded.unit) : missing()), nature("Recorded"), __("Stock Ledger of the finished product")]);
        ui.table(panel, ["Cost", "Good output#", "One good unit#", "Kind of figure", "Source"], rows);

        ui.node("h4", panel, __("Not in this value"));
        const rule = comparison?.allocation;
        ui.table(panel, ["Cost", "Amount#", "Kind of figure", "Explanation"], [
            [__("General production overhead"), rule ? money(rule.applied) : missing(), nature(rule ? rule.source === "Assumption" ? "Assumption" : "Allocated" : "Not enough data"),
                rule ? __("Allocated by the rule of the baseline. ERPNext has not posted it.") : __("No document and no rule")],
            [__("Storage after production"), missing(), nature("Not enough data"), __("Not a cost of making the product. It needs warehouse cost records.")],
            [__("Selling cost"), missing(), nature("Not enough data"), __("Not a cost of making the product.")],
            [__("Abnormal loss"), comparison && Number(comparison.abnormal_units) ? money(comparison.variances.abnormal_loss) : wo.process_loss === "0" ? __("None recorded") : missing(),
                nature(Number(wo.process_loss) ? "Estimated" : "Recorded"), __("Process loss on the Work Order: {0}", [ui.qty(wo.process_loss, wo.uom)])]]);

        if (comparison) {
            ui.node("h4", panel, __("Material used for the good output"));
            ui.table(panel, ["Material", "Used#", "Value used, per unit of material#", "Amount#", "Last order price#", "Last receipt value#"], comparison.materials.map(row => [
                cell => {
                    named(row.item, row.item_name)(cell);
                    if (!(row.item in data.makers)) return;
                    const line = ui.node("div class='small text-muted'", cell, __(data.makers[row.item] ? "sub-assembly, made by" : "sub-assembly, its Work Order is not known") + " ");
                    (data.makers[row.item] || []).forEach(name => ui.record(line, "Work Order", name));
                },
                amount(row.used_qty, row.uom), row.used_rate === null ? "–" : money(row.used_rate), money(row.used_value), reference(row.item, "ordered"), reference(row.item, "received")]));
            ui.node("p class='text-muted small'", panel, __("Order price and receipt value are references. Stock is shared, so ERPNext does not say which receipt this order used. A sub-assembly is one line: the material of its own Work Order is not added again."));
        }
        ui.node("h4", panel, __("Operations of this order"));
        ui.table(panel, ["Operation step", "Time recorded#", "Units completed#", "Cost of the time#", "For the good output#", "Still in production#", "Added by ERPNext#"], data.operations.map(op => [
            named(op.operation, null, op.workstation), Number(op.minutes) ? minutes(op.minutes) : missing(), amount(op.completed), Number(op.minutes) ? money(op.cost) : missing(),
            money(op.output_cost), money(op.waiting_cost), money(op.absorbed)]), "This order has no operations.");
        ui.node("p class='text-muted small'", panel, __("This is an estimate from recorded time and a fixed hour rate. It is not payroll or depreciation."));

        ui.node("h4", panel, __("Still in production"));
        if (!Number(process.units) && !process.materials.length) return ui.notice(panel, __("Nothing of this order is left in production."));
        ui.table(panel, ["What", "Amount#", "Kind of figure", "Explanation"], [
            [__("Units not finished"), ui.qty(process.units, wo.uom), nature("Recorded"), __("Planned − good output − loss")],
            [__("Material issued and not used"), money(process.material_value), nature("Estimated"), __("Remaining quantity at the value it was issued")],
            [__("Operations done for unfinished units"), money(process.work_value), nature("Estimated"), __("Recorded time beyond the good output")],
            ...(Number(process.unassigned_work) ? [[__("Time without a completed quantity"), money(process.unassigned_work), nature("Estimated"), ""]] : []),
            ...(Number(process.separate_use) ? [[__("Material consumed by separate entries"), money(process.separate_use), nature("Recorded"), ""]] : []),
            [strong(__("Not assigned to any finished unit")), strong(money(process.value)), nature("Estimated"), ""],
            ...(Math.abs(Number(process.ledger_value) - Number(process.material_value)) < 0.005 ? [] : [[__("For comparison: issued − used in the stock ledger"), money(process.ledger_value), nature("Recorded"),
                __("It differs because stock of another order was used first. Neither figure is the final cost of the open units.")]])]);
        ui.table(panel, ["Material", "Issued to the order#", "Returned#", "Used#", "Left#", "Value#"], process.materials.map(row => [row.item, amount(row.issued), amount(row.returned), amount(row.used), amount(row.qty, row.uom), money(row.value)]), "No material is left.");
    }

    const reference = (code, key) => cell => {
        const found = data.prices[code]?.[key];
        if (!found) return cell.text("–");
        ui.node("div", cell, money(found.rate));
        ui.record(cell, found.doctype, found.name);
    };

    // Differences -----------------------------------------------------------------

    const reasons = [
        ["price", "Material price", "The value at which stock was issued to this order, against the standard price. For a sub-assembly this includes its own work."],
        ["shared_store", "Shared production store", "Stock of other orders was consumed first. It is not a purchase price effect of this order."],
        ["usage", "Material quantity", "More or less material than the standard allows for the good output."],
        ["abnormal_loss", "Abnormal loss", "Material in units lost above the normal rate."],
        ["outside", "Not in the standard", "Material or operations that the baseline does not hold."],
        ["time", "Operation time", "More or less recorded time than the standard allows."],
        ["rate", "Hour rate", "A different hour rate on the Job Cards."],
        ["timing", "Time of other units", "Time that ERPNext added to these units earlier or later than their share."],
        ["not_timed", "Operations without recorded time", "ERPNext used a planned cost, or nothing."],
        ["other", "Other costs and by-products", "Additional costs on the entries, less by-products."]];

    function drawDifference(panel) {
        const found = data.comparison;
        if (!found) return ui.notice(panel, Number(data.recorded.good) ? __("There is nothing to compare: {0}", [data.baseline.approved ? missing() : __("no approved baseline.")])
            : __("No good unit is in stock yet, so there is nothing to compare."), true);
        const good = Number(data.recorded.good), total = Number(found.difference);
        const ranked = reasons.map(([key, label]) => [Number(found.variances[key]), __(label)]).filter(([value]) => Math.abs(value) >= 0.005).sort((x, y) => Math.abs(y[0]) - Math.abs(x[0]));
        const compared = ([label, row]) => [label, money(row.standard), money(row.recorded), signed(row.difference)];
        const total_row = [strong(__("Total")), strong(money(found.standard)), strong(money(data.recorded.value)), strong(signed(found.difference))];
        const views = ["Cost", "Standard cost#", "Recorded or estimated#", "Difference from standard#"];
        ui.notice(panel, !ranked.length ? __("The recorded value equals the standard.") : __("For {0} good units the recorded value is {1} {2} the standard. The largest reason: {3} ({4}).",
            [ui.qty(data.recorded.good), money(Math.abs(total)), total < 0 ? __("below") : __("above"), ranked[0][1], signed(ranked[0][0])]));
        ui.node("h4", panel, __("What this Work Order recorded"));
        ui.table(panel, views, [[__("Material and sub-assemblies used"), found.groups.material], [__("Operation work of this order"), found.groups.work],
            ...(Number(found.groups.other.recorded) ? [[__("Other costs and by-products"), found.groups.other]] : [])].map(compared)
            .concat(Math.abs(Number(found.unexplained)) < 0.005 ? [] : [[__("Not explained"), "–", money(found.unexplained), signed(found.unexplained)]], [total_row]));
        ui.node("h4", panel, __("Why it differs"));
        const each = value => money(Number(value) / good);
        ui.table(panel, ["Reason", "Good output#", "One good unit#", "Explanation"], [
            [strong(__("Standard for the good output")), strong(money(found.standard)), strong(money(found.standard_unit)), ""],
            ...reasons.filter(([key]) => Math.abs(Number(found.variances[key])) >= 0.005 || ["price", "usage", "time"].includes(key))
                .map(([key, label, text]) => [__(label), signed(found.variances[key]), signed(Number(found.variances[key]) / good), __(text)]),
            [__("Not explained"), signed(found.unexplained), signed(Number(found.unexplained) / good), __("What the documents do not explain")],
            [strong(__("Recorded value of the good output")), strong(money(data.recorded.value)), strong(each(data.recorded.value)), ""]]);

        if (found.levels) {
            ui.node("h4", panel, __("The same total through all levels"));
            const rest = Number(found.groups.other.recorded) + Number(found.unexplained);
            ui.table(panel, views, [[__("Purchased material of all levels"), found.levels.material], [__("Work inside sub-assemblies"), found.levels.inside], [__("Operation work of this order"), found.levels.work]].map(compared)
                .concat(Math.abs(rest) < 0.005 ? [] : [[__("Other or not explained"), "–", money(rest), signed(rest)]], [total_row]));
            ui.node("p class='text-muted small'", panel, __("Work inside sub-assemblies is moved out of their stock value here. It is not added to the total."));
        }

        ui.node("h4", panel, __("Share of allocated cost"));
        const parts = kinds.filter(([key]) => key !== "material" && (Number(found.kinds[key].standard) || Number(found.kinds[key].recorded)));
        const rule = found.allocation;
        ui.table(panel, ["Cost", "Standard cost#", "Recorded or estimated#", "Difference from standard#", "Kind of figure"], [
            ...parts.map(([key, label]) => [__(label), money(found.kinds[key].standard), money(found.kinds[key].recorded), signed(Number(found.kinds[key].recorded) - Number(found.kinds[key].standard)),
                nature(key !== "combined" && data.standard.split_source === "Assumption" ? "Assumption" : "Estimated")]),
            [__("General overhead, outside the total"), rule ? money(rule.standard) : missing(), rule ? money(rule.applied) : missing(), rule ? signed(rule.difference) : missing(),
                nature(rule ? rule.source === "Assumption" ? "Assumption" : "Allocated" : "Not enough data")]]);

        ui.node("h4", panel, __("Material by material"));
        ui.table(panel, ["Material", "Standard quantity#", "Used#", "Standard price#", "Issued at#", "Used at#", "Price#", "Shared store#", "Quantity#", "Total#"],
            [...found.materials].sort((x, y) => Math.abs(Number(y.difference)) - Math.abs(Number(x.difference))).map(row => [named(row.item, row.item_name),
                amount(row.standard_qty, row.uom), amount(row.used_qty, row.uom), row.standard_rate === null ? "–" : money(row.standard_rate), row.issue_rate === null ? "–" : money(row.issue_rate),
                row.used_rate === null ? "–" : money(row.used_rate), signed(row.price), signed(row.shared_store), signed(Number(row.usage) + Number(row.abnormal_loss) + Number(row.outside)), signed(row.difference)]));
        ui.node("h4", panel, __("Operation by operation"));
        ui.table(panel, ["Operation step", "Standard time#", "Time for the good output#", "Standard rate#", "Rate used#", "Time#", "Rate#", "Added by ERPNext − standard#"], found.operations.map(row => [
            named(row.operation, null, row.workstation), minutes(row.standard_minutes), minutes(row.minutes), money(row.standard_rate), money(row.rate_used), signed(row.time), signed(row.rate),
            signed(Number(row.absorbed) - Number(row.standard_value || 0))]), "This order has no operations.");
        ui.node("p class='text-muted small'", panel, __("ERPNext stores no reason for a longer time or a higher quantity. Ask the people who own the documents on the Data sources tab."));
    }

    // Sources ---------------------------------------------------------------------

    function drawSources(panel) {
        const proves = {standard: "Quantity, price and time of the standard", quantity: "Planned and produced quantity", issued: "Material issued to production", returned: "Material returned from production",
            made: "Material used and finished goods received", used: "Material used", undone: "Disassembly", other: "Other stock movement", time: "Operation time", draft_time: "Operation time, not submitted"};
        const says = row => row.proves === "made" ? __("in {0}, out {1}, operations and other {2}", [money(row.value_in), money(row.value_out), money(row.added)])
            : row.proves === "time" || row.proves === "draft_time" ? __("{0} × {1} per hour = {2}", [minutes(row.minutes), money(row.rate), money(row.value)])
            : row.value_out !== undefined ? money(row.value_out) : "–";
        const rows = data.documents.map(row => [__(row.doctype), open_record(row.doctype, row.name, row.operation), __(proves[row.proves]), row.date ? ui.day(row.date) : "–",
            row.qty === undefined ? "–" : amount(row.qty), says(row)]);
        if (data.baseline.approved) rows.unshift([__("Cost baseline"), open_record("LED Standard Cost Baseline", data.baseline.name), __("The standard used for this comparison"), ui.day(data.baseline.valid_from), "–", money(data.standard.total)]);
        ui.table(panel, ["Document", "Name", "What it proves", "Date", "Quantity#", "Value"], rows);
        const notes = data.issues.filter(issue => issue.level === "info");
        if (notes.length) {
            ui.node("h4", panel, __("Notes"));
            const list = ui.node("ul", panel);
            notes.forEach(issue => ui.node("li", list, explain(issue)));
        }
        ui.node("h4", panel, __("How the figures are calculated"));
        const list = ui.node("ul", panel);
        ["Recorded: the value in the ERPNext stock ledger. Cancelled documents do not count.", "Estimated: recorded Job Card time × hour rate, or a remaining quantity × the value it was issued at.",
            "Material price = (value issued − standard price) × quantity used. Material quantity = (used − standard) × standard price.",
            "A new price on an extra quantity counts once, in the material price.",
            "Operation time = (recorded − standard minutes) × standard rate. Only time for the good output is compared.",
            "Every reason plus the part that is not explained equals the whole difference.", "This page reads only. It changes no document, stock value or ledger."].forEach(text => ui.node("li", list, __(text)));
    }
};
