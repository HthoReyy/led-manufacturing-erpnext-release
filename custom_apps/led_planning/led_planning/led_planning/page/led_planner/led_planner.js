// One plan, five questions: how much will we sell, make, buy, how is production going, and what does a lot cost?
frappe.pages["led-planner"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __("LED Planner"), single_column: true});
    const planner = new LEDPlanner(page);
    $(wrapper).on("show", () => planner.open());
};

const LED_STEPS = [
    ["overview", "Overview"], ["forecast", "1. Sales Forecast"], ["production", "2. Production"], ["purchasing", "3. Materials and Suppliers"],
    ["control", "4. Production Control"], ["cost", "5. Lot Cost"],
];
const LED_RESPONSES = {none: "Do nothing", alternate: "Use the other machine", overtime: "Work overtime", both: "Other machine and overtime"};
const LED_CAUSES = {price: "Material price", usage: "Material quantity", loss: "Lost units", operation: "Labour and machine time", overtime: "Overtime and added costs"};
const LED_PATTERNS = {
    Smooth: "Orders come almost every day in similar sizes.", Erratic: "Orders come almost every day, but their size varies a lot.",
    Intermittent: "Many days have no order; orders are of similar size.", Lumpy: "Many days have no order, and orders vary a lot in size, as for projects.",
    Unknown: "Fewer than 20 days with orders in the last year: too few to say.",
};

class LEDPlanner {
    constructor(page) {
        this.page = page;
        this.root = $("<div class='led-planner'>").appendTo(page.main);
        this.selector = page.add_field({fieldname: "plan", label: __("Plan"), fieldtype: "Link", options: "LED Plan", change: () => {
            const value = this.selector.get_value();
            if (value && value !== this.name) frappe.set_route("led-planner", value, this.step || "overview");
        }});
    }

    // Data ------------------------------------------------------------------

    call(method, args = {}, message) {
        return frappe.call({method: "led_planning.api." + method, args, freeze: Boolean(message), freeze_message: message}).then(r => r.message);
    }

    async open() {
        const [, name, step] = frappe.get_route();
        const turn = this.turn = (this.turn || 0) + 1;
        if (!name) {
            const plans = await this.call("plans");
            if (turn !== this.turn) return;
            if (!plans.length) return this.welcome();
            const today = frappe.datetime.get_today();
            const current = plans.find(p => p.docstatus === 1 && !p.closed && p.from_date <= today && p.to_date >= today);
            return frappe.set_route("led-planner", (current || plans[0]).name, "overview");
        }
        this.step = LED_STEPS.some(([key]) => key === step) ? step : "overview";
        if (this.name !== name || !this.data) {
            this.root.empty().append(this.el("p", "text-muted", __("Loading plan…")));
            const data = await this.call("view", {name});
            if (turn !== this.turn) return;
            this.set(name, data);
        }
        this.render();
    }

    set(name, data) {
        this.name = name;
        this.data = data;
        this.product = data.items.some(i => i.item_code === this.product) ? this.product : data.items[0]?.item_code;
        if (this.selector.get_value() !== name) this.selector.set_value(name);
    }

    async reload() {
        this.set(this.name, await this.call("view", {name: this.name}));
        this.render();
    }

    async act(method, args, message, done) {
        const result = await this.call(method, {name: this.name, ...args}, message);
        await this.reload();
        if (done) frappe.show_alert({message: typeof done === "function" ? done(result) : done, indicator: "green"});
        return result;
    }

    // Elements --------------------------------------------------------------

    el(tag, cls, text) {
        const node = $(`<${tag}>`);
        if (cls) node.addClass(cls);
        if (text != null) node.text(text);
        return node;
    }

    number(value, digits = 0) {
        return value == null ? "–" : Number(value).toLocaleString(frappe.boot.lang === "vi" ? "vi-VN" : "en-US", {maximumFractionDigits: digits}).replace("-", "−");
    }

    money(value) {
        return value == null ? "–" : `${this.number(value)} ${this.data.currency === "VND" ? "₫" : this.data.currency}`;
    }

    date(value) {
        return value ? frappe.datetime.str_to_user(value) : "–";
    }

    weekday(value) {
        return __(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][moment(value).day()]);
    }

    link(doctype, name, label) {
        return $("<a>").attr("href", frappe.utils.get_form_link(doctype, name)).text(label || name);
    }

    badge(text, kind = "neutral") {
        const icon = {good: "✓", warn: "!", bad: "✕", neutral: "•"}[kind];
        return this.el("span", `led-badge led-${kind}`).append(this.el("span", null, icon).attr("aria-hidden", "true"), " ", document.createTextNode(text));
    }

    section(title, hint) {
        const box = this.el("section", "led-section").appendTo(this.body);
        const head = this.el("div", "led-section-head").appendTo(box);
        const words = this.el("div").append(this.el("h4", null, title)).appendTo(head);
        if (hint) words.append(this.el("p", "text-muted", hint));
        box.tools = this.el("div", "led-tools").appendTo(head);
        return box;
    }

    button(parent, label, action, primary) {
        return this.el("button", `btn btn-sm ${primary ? "btn-primary" : "btn-default"}`, label).attr("type", "button").on("click", action).appendTo(parent);
    }

    orders_note(tools, plan, rows, open, done, denied) {
        // Says why there is no button to create orders: not approved yet, closed, everything has its order, or no right to create them.
        const text = plan.docstatus === 0 ? __("Orders can be created after approval.") : plan.docstatus !== 1 || !rows ? "" : !open ? done : plan.closed ? __("The plan is closed. It can only be viewed.") : denied;
        if (text) tools.append(this.el("span", "text-muted", text));
    }

    tiles(rows, parent = this.body) {
        const grid = this.el("div", "led-tiles").appendTo(parent);
        rows.forEach(([label, value, note, kind]) => this.el("div", `led-tile ${kind ? "led-tile-" + kind : ""}`)
            .append(this.el("div", "led-tile-label", label), this.el("div", "led-tile-value", value), note ? this.el("div", "text-muted", note) : null).appendTo(grid));
    }

    /** WAPE of the 14-day demand (the paper's measure), then by day and by week. Plans before Feature 012 have only the last two. */
    error_tile(label, protection, daily, weekly) {
        const percent = value => `${this.number(value, 1)}%`;
        if (protection) return [label, percent(protection), __("demand of 14 days; by day {0}, by week {1}; last 84 known days", [percent(daily), percent(weekly)])];
        return [label, daily ? percent(daily) : "–", weekly ? __("by day; {0}% by week, last 84 known days", [this.number(weekly, 1)]) : __("on the last 84 known days")];
    }

    /** How the safety stock was found: equation (5) of the paper, the rule of Feature 011, or days of sales. */
    safety_text(basis, plan, item) {
        const n = (value, digits = 1) => this.number(value, digits);
        if (basis.method === "Service level" && basis.tau) {
            const group = basis.products > 1 ? __("{0} products with the pattern {1}", [basis.products, __(basis.pattern)]) : __("only this product has the pattern {0}", [__(basis.pattern)]);
            const box = this.el("div", "text-muted");
            this.el("p", null, __("Safety stock for a service level of {0}%: the demand of 14 days minus its forecast, at {1} earlier forecast dates. The {0}% quantile of this product is {2}; of the group ({3}) it is {4}.",
                [n(basis.tau * 100), basis.origins, n(basis.own), group, n(basis.group)])).appendTo(box);
            this.el("p", null, __("Safety stock = max(0; {0} × {1} + {2} × {3}) = {4}, rounded up. The weight {0} = 12 / (12 + 24) follows equation (5) of the PPC-WLS paper.",
                [n(basis.weight, 2), n(basis.own), n(1 - basis.weight, 2), n(basis.group), this.number(item.safety_stock)])).appendTo(box);
            if (basis.qty === 0 && basis.own < 0) this.el("p", null, __("The forecast was above the demand at almost every date, so it already holds a reserve.")).appendTo(box);
            return box;
        }
        if (basis.method === "Service level") return this.el("p", "text-muted", __("Safety stock for a service level of {0}%: z {1} × {2} (error of the demand over {3} days, measured on the last 84 known days) = {4}.",
            [n(plan.service_level), this.number(basis.z, 3), n(basis.sigma), basis.window, this.number(item.safety_stock)]));
        return this.el("p", "text-muted", __("Safety stock: {0} days of average sales = {1}.", [basis.days ?? plan.safety_days, this.number(item.safety_stock)]));
    }

    /** columns: [label, cell, numeric]. A cell gives text, a node, or a list of nodes. */
    table(parent, columns, rows, empty, options = {}) {
        if (!rows.length) return this.el("p", "text-muted", empty).appendTo(parent);
        const table = this.el("table", "table led-table").appendTo(this.el("div", "led-scroll").appendTo(parent));
        const head = $("<tr>").appendTo($("<thead>").appendTo(table));
        columns.forEach(([label, , numeric]) => this.el("th", numeric ? "text-right" : "", label).appendTo(head));
        const body = $("<tbody>").appendTo(table);
        const fill = (from, count = 40) => rows.slice(from, from + count).forEach(row => {
            const line = $("<tr>").appendTo(body);
            if (options.mark?.(row)) line.addClass("led-marked");
            columns.forEach(([, cell, numeric]) => {
                const value = cell(row);
                const box = $("<td>").toggleClass("text-right", Boolean(numeric)).appendTo(line);
                value instanceof $ || value instanceof Node || Array.isArray(value) ? box.append(value) : box.text(value ?? "–");
            });
        });
        const first = rows.length > 20 ? 15 : 20;
        fill(0, first);
        if (rows.length > first) {
            let shown = first;
            const more = this.button(parent, __("Show More"), () => {
                fill(shown);
                shown += 40;
                if (shown >= rows.length) more.remove();
            });
        }
        return table;
    }

    products(parent) {
        const row = this.el("div", "led-choices").attr("role", "group").attr("aria-label", __("Product")).appendTo(parent);
        this.data.items.forEach(item => this.button(row, item.item_name || item.item_code, () => {
            this.product = item.item_code;
            this.render();
        }).attr("aria-pressed", item.item_code === this.product));
    }

    color(item) {
        return `var(--led-series-${this.data.items.findIndex(i => i.item_code === item) % 3 + 1})`;
    }

    /** Lines or bars over dates, with a crosshair that reads every series. series: {name, color, values, bars, dashed} */
    chart(parent, dates, series, unit) {
        if (series.length > 1) {
            const legend = this.el("div", "led-legend").appendTo(parent);
            series.forEach(s => this.el("span").append($("<i>").css({background: s.color}).toggleClass("led-dash", Boolean(s.dashed)), document.createTextNode(s.name)).appendTo(legend));
        }
        const box = this.el("div", "led-chart").appendTo(parent);
        const width = Math.max(480, box.width() || 900), height = 220, left = 44, right = 12, top = 10, bottom = 24;
        const values = series.flatMap(s => s.values).filter(v => v != null);
        const raw = Math.max(1, ...values), power = 10 ** Math.floor(Math.log10(raw / 4)), step = [1, 2, 2.5, 5, 10].map(k => k * power).find(k => k * 4 >= raw) || raw / 4;
        const low = Math.min(0, Math.floor(Math.min(...values) / step) * step), high = Math.ceil(raw / step) * step;
        const x = i => left + (i + .5) * (width - left - right) / dates.length, y = v => top + (high - v) / (high - low) * (height - top - bottom);
        const make = (tag, attributes) => {
            const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
            Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
            return node;
        };
        const svg = make("svg", {viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": series.map(s => s.name).join(", ")});
        for (let v = low; v <= high + step / 2; v += step) {
            svg.append(make("line", {x1: left, x2: width - right, y1: y(v), y2: y(v), class: "led-grid"}));
            const label = make("text", {x: left - 6, y: y(v) + 4, "text-anchor": "end"});
            label.textContent = this.number(v, 1);
            svg.append(label);
        }
        const every = Math.ceil(dates.length / 8);
        dates.forEach((date, i) => {
            if (i % every || i > dates.length - every / 2) return;
            const label = make("text", {x: x(i), y: height - 6, "text-anchor": "middle"});
            label.textContent = moment(date).format("DD/MM");
            svg.append(label);
        });
        series.forEach(s => {
            if (s.bars) {
                const size = Math.max(1.5, Math.min(24, (width - left - right) / dates.length - 2));
                s.values.forEach((v, i) => v && svg.append(make("rect", {x: x(i) - size / 2, y: y(v), width: size, height: Math.max(0, y(0) - y(v)), rx: Math.min(3, size / 3), style: `fill:${s.color}`})));
                return;
            }
            let path = "", pen = false;
            s.values.forEach((v, i) => {
                if (v != null) path += `${pen ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`;
                pen = v != null;
            });
            svg.append(make("path", {d: path, class: "led-line", style: `stroke:${s.color}`, "stroke-dasharray": s.dashed ? "5 4" : ""}));
        });
        const cursor = make("line", {y1: top, y2: height - bottom, class: "led-cursor", visibility: "hidden"});
        svg.append(cursor);
        const tip = this.el("div", "led-tip").hide();
        box.append(svg, tip);
        $(svg).on("pointermove", event => {
            const area = svg.getBoundingClientRect();
            const i = Math.max(0, Math.min(dates.length - 1, Math.floor(((event.clientX - area.left) * width / area.width - left) / (width - left - right) * dates.length)));
            cursor.setAttribute("x1", x(i));
            cursor.setAttribute("x2", x(i));
            cursor.setAttribute("visibility", "visible");
            tip.empty().append(this.el("div", "text-muted", this.date(dates[i])));
            series.forEach(s => s.values[i] != null && tip.append(this.el("div").append($("<i>").css("background", s.color), this.el("b", null, `${this.number(s.values[i], 1)} ${unit}`), document.createTextNode(" " + s.name))));
            tip.show().css({left: Math.min(x(i) / width * area.width + 12, area.width - tip.outerWidth() - 4), top: 8});
        }).on("pointerleave", () => {
            tip.hide();
            cursor.setAttribute("visibility", "hidden");
        });
    }

    // Page ------------------------------------------------------------------

    welcome() {
        this.root.empty().append(this.el("h3", null, __("Plan the next quarter")), this.el("p", "text-muted", __("The plan answers how much you will sell each day, what to make, what to buy and from whom, and what a lot costs.")));
        this.page.set_primary_action(__("New Plan"), () => this.create());
    }

    render() {
        const {plan, can} = this.data;
        this.root.empty();
        this.page.set_title(plan.plan_name);
        const state = plan.closed ? ["Closed", "gray"] : [["Draft", "orange"], ["Approved", "green"], ["Cancelled", "red"]][plan.docstatus];
        this.page.set_indicator(__(state[0]), state[1]);
        this.page.clear_primary_action();
        this.page.clear_secondary_action();
        this.page.clear_menu();
        this.page.add_menu_item(__("Open Plan Document"), () => frappe.set_route("Form", "LED Plan", plan.name));
        if (can.approve) this.page.set_primary_action(__("Approve Plan"), () => frappe.confirm(
            __("Approve {0}? The numbers are then fixed, and draft orders can be created.", [plan.plan_name]), () => this.act("approve", {}, __("Approving…"), __("The plan is approved."))));
        if (can.write) this.page.set_secondary_action(__("Calculate Again"), () => this.act("calculate", {}, __("Calculating the plan…"), __("The plan is up to date.")));
        if (frappe.model.can_create("LED Plan")) this.page.add_menu_item(__("New Plan"), () => this.create());
        const tabs = this.el("nav", "led-steps").attr("aria-label", __("Planning steps")).appendTo(this.root);
        LED_STEPS.forEach(([key, label]) => this.el("button", "led-step", __(label)).attr({type: "button", "aria-current": key === this.step ? "step" : null})
            .on("click", () => frappe.set_route("led-planner", this.name, key)).appendTo(tabs));
        this.body = this.el("div").appendTo(this.root);
        if (!plan.calculated_on) this.el("p", "text-muted", __("This plan has no result yet. Choose Calculate Again.")).appendTo(this.body);
        else this[`show_${this.step}`]();
    }

    create() {
        this.call("new_plan_defaults").then(defaults => {
            const warehouse = (fieldname, label) => ({fieldname, label, fieldtype: "Link", options: "Warehouse", reqd: 1,
                get_query: () => ({filters: {company: dialog.get_value("company"), is_group: 0}})});
            const dialog = new frappe.ui.Dialog({
                title: __("New Plan"), size: "large",
                fields: [
                    {fieldname: "plan_name", label: __("Plan Name"), fieldtype: "Data", reqd: 1, default: defaults.plan_name},
                    {fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", reqd: 1, default: defaults.company},
                    {fieldname: "forecast_method", label: __("Forecast Method"), fieldtype: "Select", options: "PPC-WLS\nSeasonal Naive", reqd: 1, default: defaults.forecast_method},
                    {fieldtype: "Column Break"},
                    {fieldname: "plan_date", label: __("Planning Date"), fieldtype: "Date", reqd: 1, default: defaults.plan_date, description: __("Only sales before this day are used.")},
                    {fieldname: "from_date", label: __("Sales From"), fieldtype: "Date", reqd: 1, default: defaults.from_date},
                    {fieldname: "to_date", label: __("Sales To"), fieldtype: "Date", reqd: 1, default: defaults.to_date},
                    {fieldtype: "Section Break", label: __("Warehouses"), collapsible: defaults.fg_warehouse ? 1 : 0},
                    warehouse("material_warehouse", __("Material Warehouse")), {fieldtype: "Column Break"}, warehouse("wip_warehouse", __("Work in Progress Warehouse")), {fieldtype: "Column Break"},
                    warehouse("fg_warehouse", __("Finished Goods Warehouse")),
                ],
                primary_action_label: __("Create and Calculate"),
                primary_action: async values => {
                    const name = await this.call("create_plan", {values}, __("Calculating the plan…"));
                    dialog.hide();
                    frappe.set_route("led-planner", name, "overview");
                },
            });
            dialog.show();
            // The warehouse fields check their company, so they are filled after it.
            dialog.set_value("company", defaults.company).then(() => ["material_warehouse", "wip_warehouse", "fg_warehouse"].forEach(key => defaults[key] && dialog.set_value(key, defaults[key])));
        });
    }

    // Steps -----------------------------------------------------------------

    show_overview() {
        const {plan, items, lots, materials} = this.data;
        const days = moment(plan.to_date).diff(plan.from_date, "days") + 1;
        this.tiles([
            [__("Expected sales"), this.number(plan.total_forecast), __("{0} per day for {1} days", [this.number(plan.total_forecast / days, 1), days])],
            [__("To produce"), this.number(plan.total_production), __("{0} lots", [lots.length])],
            [__("Materials to buy"), this.money(plan.purchase_amount), __("{0} suppliers", [new Set(materials.map(m => m.supplier).filter(Boolean)).size])],
            [__("Standard production cost"), this.money(plan.standard_cost), plan.total_production ? __("{0} per unit", [this.money(plan.standard_cost / plan.total_production)]) : ""],
        ]);
        const buys = materials.filter(m => m.order_date), first = (rows, key) => rows.map(r => r[key]).sort()[0], last = (rows, key) => rows.map(r => r[key]).sort().at(-1);
        const time = this.section(__("Timeline"), __("Materials arrive and are inspected before production. Lots are finished and inspected before their sales week."));
        const line = this.el("ol", "led-timeline").appendTo(time);
        [["Plan", plan.plan_date, plan.plan_date], ["Order materials", first(buys, "order_date"), last(buys, "order_date")], ["Receive and inspect", first(buys, "receipt_date"), last(buys, "receipt_date")],
            ["Produce", first(lots, "start_date"), last(lots, "end_date")], ["Sell", plan.from_date, plan.to_date]].forEach(([label, from, to]) =>
            this.el("li").append(this.el("b", null, __(label)), this.el("div", null, from ? (from === to ? this.date(from) : `${this.date(from)} – ${this.date(to)}`) : __("Nothing to do"))).appendTo(line));

        const notes = [];
        const late = materials.filter(m => m.late_days > 0), missing = materials.filter(m => m.reason === "No supplier"), rushed = lots.filter(l => l.start_date <= plan.plan_date);
        if (late.length) notes.push(["warn", __("{0} material deliveries arrive after they are needed.", [late.length]), "purchasing"]);
        if (missing.length) notes.push(["bad", __("{0} materials have no supplier price.", [missing.length]), "purchasing"]);
        if (rushed.length) notes.push(["warn", __("{0} lots should start on or before the planning date. Plan earlier or reduce inspection days.", [rushed.length]), "production"]);
        items.filter(i => i.fallback_blocks).forEach(i => notes.push(["warn", __("{0}: the PPC-WLS optimisation failed for {1} blocks and the daily forecast was used.", [i.item_name, i.fallback_blocks]), "forecast"]));
        const short = JSON.parse(plan.capacity_short || "{}");
        Object.entries(short).forEach(([machine, hours]) => notes.push(["bad", __("{0} lacks {1} regular hours that no earlier day can take. Plan overtime or another machine.", [machine, this.number(hours, 1)]), "production"]));
        if (plan.moved_qty) notes.push(["neutral", __("{0} units are made earlier than their week because the machines are full then.", [this.number(plan.moved_qty)]), "production"]);
        items.filter(i => JSON.parse(i.safety_basis || "{}").fallback).forEach(i => notes.push(["warn", __("{0}: no measured forecast error, so the safety stock uses days of sales.", [i.item_name]), "production"]));
        const box = this.section(__("Needs attention")), list = this.el("div").appendTo(box), body = this.body;
        const show = () => {
            list.empty();
            if (!notes.length) list.append(this.badge(__("Every material and lot fits the plan."), "good"));
            notes.forEach(([kind, text, step]) => this.el("p").append(this.badge(text, kind), " ", $("<a>").attr("href", "#").text(__("Show")).on("click", e => {
                e.preventDefault();
                frappe.set_route("led-planner", this.name, step);
            })).appendTo(list));
        };
        list.append(this.el("span", "text-muted", __("Checking machine hours…")));
        this.call("production_overview", {name: this.name}).then(({summary}) => {
            if (summary.late_lots) notes.push([summary.missed_lots ? "bad" : "warn", __("{0} lots finish later than planned with regular hours, up to {1} days. Compare the other machine and overtime.", [summary.late_lots, summary.max_delay]), "control"]);
            if (body === this.body) show();
        }, show);

        this.table(this.section(__("Products")), [
            [__("Product"), i => i.item_name], [__("Sales per day"), i => this.number(i.daily_average, 1), 1], [__("Sales in the period"), i => this.number(i.forecast_qty), 1],
            [__("Demand pattern"), i => __(i.demand_pattern || "Unknown")],
            [__("Opening stock"), i => this.number(i.opening_stock), 1], [__("Safety stock"), i => this.number(i.safety_stock), 1], [__("To produce"), i => this.el("b", null, this.number(i.production_qty)), 1],
            [__("Unit standard cost"), i => this.money(i.std_total), 1],
        ], items, "");
    }

    show_forecast() {
        const {plan, items, days, history} = this.data;
        const item = items.find(i => i.item_code === this.product);
        this.products(this.body);
        this.tiles([
            [__("Sales per day"), this.number(item.daily_average, 1), __("average of the period")],
            [__("Sales in the period"), this.number(item.forecast_qty), `${this.date(plan.from_date)} – ${this.date(plan.to_date)}`],
            this.error_tile(__("Error of PPC-WLS"), item.wape_ppc_p, item.wape_ppc, item.wape_ppc_week),
            this.error_tile(__("Error of Seasonal Naive"), item.wape_naive_p, item.wape_naive, item.wape_naive_week),
        ]);
        const irregular = ["Intermittent", "Lumpy"].includes(item.demand_pattern);
        const kind = this.section(__("Demand pattern: {0}", [__(item.demand_pattern || "Unknown")]), __(LED_PATTERNS[item.demand_pattern || "Unknown"]));
        this.el("p", "text-muted", __("Average days between orders (ADI) {0}, variation of order size (CV²) {1}, over the last 365 days. Limits 1.32 and 0.49 (Syntetos, Boylan and Croston).",
            [this.number(item.adi, 2), this.number(item.cv2, 2)])).appendTo(kind);
        if (irregular) kind.append(this.badge(__("Single days cannot be forecast for this product. Plan with the weekly and period totals below."), "warn"));
        const rows = days.filter(d => d.item_code === item.item_code && d.date >= plan.from_date);
        const box = this.section(__("Daily sales"), __("History comes from Sales Orders until {0}. Forecast method: {1}.", [this.date(plan.history_until), __(plan.forecast_method)]));
        const known = history.map(h => h[item.item_code]);
        this.chart(box, [...history.map(h => h.date), ...rows.map(d => d.date)], [
            {name: __("Ordered"), color: "var(--led-muted)", values: [...known, ...rows.map(() => null)]},
            {name: __("Forecast"), color: this.color(item.item_code), values: [...known.map(() => null), ...rows.map(d => d.forecast_qty)]}], __("units"));
        if (history.length && moment(plan.from_date).diff(history.at(-1).date, "days") > 1)
            this.el("p", "text-muted", __("The chart leaves out the days between the last order and the start of the period.")).appendTo(box);
        const [ppc, naive] = item.wape_ppc_p && item.wape_naive_p ? [item.wape_ppc_p, item.wape_naive_p] : [item.wape_ppc, item.wape_naive];
        if (ppc && naive) {
            const better = ppc <= naive ? "PPC-WLS" : "Seasonal Naive";
            box.append(this.badge(item.wape_ppc_p ? __("On the last 84 known days {0} was closer for the demand of the next 14 days, which the order uses.", [better])
                : __("On the last 84 known days {0} was closer for this product.", [better]), better === plan.forecast_method ? "good" : "neutral"));
        }
        const weeks = [];
        rows.forEach((d, i) => {
            if (i % 7 === 0) weeks.push({from: d.date, to: d.date, qty: 0});
            weeks.at(-1).to = d.date;
            weeks.at(-1).qty += d.forecast_qty;
        });
        this.table(this.section(__("Forecast by week"), __("Production lots follow these weeks.")), [[__("Week"), w => `${this.date(w.from)} – ${this.date(w.to)}`], [__("Expected sales"), w => this.number(w.qty, 1), 1]], weeks, "");
        if (!irregular) this.table(this.section(__("Forecast by day")), [[__("Date"), d => `${this.weekday(d.date)} ${this.date(d.date)}`], [__("Expected sales"), d => this.number(d.forecast_qty, 1), 1]], rows, "");
        if (plan.docstatus === 1 && plan.from_date < frappe.datetime.get_today()) this.tracking();
    }

    tracking() {
        const box = this.section(__("This period so far"), __("Orders received since the period began against the forecast, and a new forecast of the rest. The approved plan does not change."));
        const result = this.el("div").attr("aria-live", "polite").appendTo(box);
        this.button(box.tools, __("Compare With Orders Received"), async () => {
            const data = await this.call("period_tracking", {name: this.name}, __("Forecasting the rest of the period…"));
            result.empty();
            if (!data) return result.append(this.el("p", "text-muted", __("No orders of this period yet.")));
            this.el("p", "text-muted", __("Day {0} of {1}, orders until {2}. Closing stock = opening + made + still to make − ordered − new forecast of the rest.", [data.days, data.period, this.date(data.until)])).appendTo(result);
            const signed = v => v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${this.number(Math.abs(v), 1)}%`;
            this.table(result, [
                [__("Product"), r => r.item_name], [__("Forecast so far"), r => this.number(r.forecast), 1], [__("Ordered so far"), r => this.number(r.actual), 1],
                [__("Difference"), r => Math.abs(r.deviation || 0) >= 10 ? this.badge(signed(r.deviation), "warn") : signed(r.deviation), 1],
                [__("Rest: planned / new forecast"), r => `${this.number(r.rest_planned)} / ${this.number(r.rest_forecast)}`, 1],
                [__("Closing stock: planned / now expected"), r => `${this.number(r.planned_closing)} / ${this.number(r.closing)}`, 1], [__("Safety stock"), r => this.number(r.safety_stock), 1],
                [__("Suggestion"), r => !r.change ? __("No change") : [this.badge(r.change > 0 ? __("Make {0} more", [this.number(r.change)]) : __("Make {0} less", [this.number(-r.change)]), r.change > 0 ? "warn" : "neutral"),
                    this.el("div", "small text-muted led-wrap", r.lots.length ? __("in lots not started: {0}", [r.lots.join(", ")]) : __("no lot left to change; use it in the next plan"))]],
            ], data.items, "");
            this.el("p", "text-muted", __("Change the quantity of a draft Work Order in ERPNext, or enter the expected closing stock as the opening stock of the next plan.")).appendTo(result);
        });
    }

    show_production() {
        const {plan, items, days, lots, can, work_orders} = this.data;
        const item = items.find(i => i.item_code === this.product);
        this.products(this.body);
        const sum = this.section(__("How much to produce"), __("Expected sales plus safety stock, less opening stock."));
        const formula = this.el("div", "led-formula").appendTo(sum);
        const part = (value, label) => this.el("div").append(this.el("b", null, value), this.el("span", "text-muted", label)).appendTo(formula);
        const sign = text => this.el("span", "led-sign", text).appendTo(formula);
        const basis = JSON.parse(item.safety_basis || "{}");
        part(this.number(item.forecast_qty), __("Expected sales")); sign("+"); part(this.number(item.safety_stock), __("Safety stock")); sign("−");
        part(this.number(item.opening_stock), ["Stock on hand", "Entered"].includes(item.opening_source) ? __(item.opening_source) : __("Closing stock of {0}", [item.opening_source])); sign("="); part(this.number(item.production_qty), __("To produce"));
        if (can.write) this.button(sum.tools, __("Change Opening Stock"), () => frappe.prompt([{fieldname: "quantity", label: __("Opening Stock"), fieldtype: "Data", default: item.opening_entered ? item.opening_stock : "",
            description: __("Leave empty to use the calculated stock.")}, {fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", description: __("Kept in the timeline of the plan, for example a stock count.")}],
            ({quantity, reason}) => this.act("set_opening_stock", {item_code: item.item_code, quantity, reason}, __("Calculating the plan…")), item.item_name, __("Save")));
        this.safety_text(basis, plan, item).appendTo(sum);
        if (can.write) this.button(sum.tools, __("Change Safety Stock Rule"), () => frappe.prompt([
            {fieldname: "method", label: __("Safety Stock Method"), fieldtype: "Select", options: [{value: "Service level", label: __("Service level")}, {value: "Days of sales", label: __("Days of sales")}], default: plan.safety_method || "Days of sales"},
            {fieldname: "service_level", label: __("Service Level"), fieldtype: "Percent", default: plan.service_level || 95, depends_on: "eval:doc.method=='Service level'", description: __("The chance that the stock covers the demand of the next 14 days. 95% is common.")},
            {fieldname: "days", label: __("Safety Stock (Days of Sales)"), fieldtype: "Int", default: plan.safety_days, depends_on: "eval:doc.method=='Days of sales'"},
        ], values => this.act("set_safety_rule", values, __("Calculating the plan…"), __("The plan is up to date.")), __("Safety stock of every product"), __("Calculate")));
        const rows = days.filter(d => d.item_code === item.item_code), sales = rows.filter(d => d.date >= plan.from_date);
        const making = rows.filter(d => d.date <= (lots.map(l => l.end_date).sort().at(-1) || plan.to_date));
        this.chart(this.section(__("To produce each day"), __("Working days only, up to the last production day.")), making.map(d => d.date), [{name: __("To produce"), color: this.color(item.item_code), values: making.map(d => d.production_qty), bars: 1}], __("units"));
        this.chart(this.section(__("Projected stock"), __("After each day of sales, if sales and production follow the plan.")), sales.map(d => d.date), [
            {name: __("Projected stock"), color: this.color(item.item_code), values: sales.map(d => d.projected_stock)},
            {name: __("Safety stock"), color: "var(--led-muted)", values: sales.map(() => item.safety_stock), dashed: 1}], __("units"));
        const box = this.section(__("Production lots"), __("One lot per product and sales week. When a machine has too much work on a day, part of a lot is made on earlier working days, as long as holding it ({0}% a year) costs less than overtime ({1}% more per hour).", [this.number(plan.holding_rate || 0), this.number(plan.overtime_premium || 0)]));
        const short = JSON.parse(plan.capacity_short || "{}");
        Object.entries(short).forEach(([machine, hours]) => box.append(this.badge(__("{0} lacks {1} regular hours.", [machine, this.number(hours, 1)]), "bad"), " "));
        const open = lots.filter(l => !this.live(work_orders[l.work_order]));
        if (can.produce && open.length) this.button(box.tools, __("Create {0} Draft Work Orders", [open.length]), () => this.act("create_work_orders", {}, __("Creating Work Orders…"),
            made => __("{0} draft Work Orders were created.", [made.length])), true);
        else this.orders_note(box.tools, plan, lots.length, open.length, __("Every lot has a Work Order."), __("Only planners and managers can create Work Orders."));
        this.table(box, [[__("Lot"), l => l.lot], [__("Quantity"), l => this.number(l.qty), 1], [__("Production"), l => `${this.date(l.start_date)} – ${this.date(l.end_date)}`], [__("For sale from"), l => this.date(l.sale_date)],
            [__("Made earlier"), l => l.moved_qty ? this.badge(__("{0} units, machines full", [this.number(l.moved_qty)]), "neutral") : "–"],
            [__("Work Order"), l => l.work_order ? [this.link("Work Order", l.work_order), " ", this.el("span", "text-muted", __(work_orders[l.work_order]?.status || "Deleted"))] : "–"]],
        lots.filter(l => l.item_code === item.item_code), __("The stock covers all sales. Nothing to produce."));
    }

    /** The order exists and is not cancelled or discarded. Otherwise the server creates it again, as in services/orders.py. */
    live(order) {
        return Boolean(order) && order.docstatus < 2;
    }

    show_purchasing() {
        const {plan, materials, can, purchase_orders} = this.data;
        const buys = materials.filter(m => m.order_qty);
        const suppliers = Object.values(buys.reduce((all, m) => {
            const row = all[m.supplier] = all[m.supplier] || {supplier: m.supplier, rows: 0, amount: 0, late: 0};
            row.rows++;
            row.amount += m.amount;
            row.late += m.late_days > 0;
            return all;
        }, {})).sort((a, b) => b.amount - a.amount);
        const open = buys.filter(m => !this.live(purchase_orders[m.purchase_order])), waiting = buys.filter(m => purchase_orders[m.purchase_order]?.docstatus !== 1);
        const next = waiting.map(m => m.order_date).sort()[0], amount = rows => this.money(rows.reduce((s, m) => s + m.amount, 0));
        this.tiles([
            [__("Materials to buy"), amount(buys), __("{0} deliveries from {1} suppliers", [buys.length, suppliers.length])],
            [__("Already ordered"), amount(buys.filter(m => !waiting.includes(m))), __("submitted Purchase Orders")],
            [__("Next order"), next ? this.date(next) : "–", next ? __("{0} to order on this day", [amount(waiting.filter(m => m.order_date === next))]) : __("Everything is ordered.")],
        ]);
        const top = this.section(__("Suppliers"), __("The lowest amount among suppliers that deliver in time and are on time at least {0}% of the time.", [this.number(plan.min_on_time)]));
        if (can.purchase && open.length) this.button(top.tools, __("Create Draft Purchase Orders"), () => this.act("create_purchase_orders", {}, __("Creating Purchase Orders…"),
            made => __("{0} draft Purchase Orders were created.", [made.length])), true);
        else this.orders_note(top.tools, plan, buys.length, open.length, __("Every delivery has a Purchase Order."), __("Only managers and buyers can create Purchase Orders."));
        this.table(top, [[__("Supplier"), s => this.link("Supplier", s.supplier)], [__("Deliveries"), s => s.rows, 1], [__("Amount"), s => this.money(s.amount), 1],
            [__("Delivery"), s => s.late ? this.badge(__("{0} late", [s.late]), "warn") : this.badge(__("In time"), "good")]], suppliers, __("Nothing to buy."));
        const totals = Object.values(materials.reduce((all, m) => {
            const row = all[m.item_code] = all[m.item_code] || {...m, gross_qty: 0, stock_qty: 0, order_qty: 0, amount: 0, names: new Set()};
            ["gross_qty", "stock_qty", "order_qty", "amount"].forEach(key => row[key] += m[key]);
            if (m.supplier) row.names.add(m.supplier);
            return all;
        }, {}));
        this.table(this.section(__("Total of each material"), __("For the whole period. Order quantities follow the packing unit.")), [
            [__("Material"), m => m.item_name], [__("Total need"), m => this.number(m.gross_qty), 1], [__("From stock"), m => this.number(m.stock_qty), 1], [__("Order quantity"), m => this.el("b", null, this.number(m.order_qty)), 1],
            [__("Amount"), m => this.money(m.amount), 1], [__("Supplier"), m => [...m.names].join(", ") || "–"],
        ], totals, __("Nothing to buy."));
        const box = this.section(__("Planned deliveries"), __("Each row is one delivery. Materials arrive {0} days before production for inspection.", [plan.incoming_inspection_days]));
        this.table(box, [
            [__("Material"), m => m.item_name], [__("Needed by"), m => this.date(m.required_by)],
            [__("Total need"), m => this.number(m.gross_qty), 1], [__("From stock"), m => this.number(m.stock_qty), 1], [__("Order quantity"), m => this.el("b", null, this.number(m.order_qty)), 1],
            [__("Safety stock"), m => m.safety_qty ? this.badge(__("+{0} to restore", [this.number(m.safety_qty)]), "neutral") : "–", 1],
            [__("Supplier"), m => m.supplier ? [this.el("div", null, m.supplier), this.el("div", "small text-muted", m.chosen_by_hand ? __("Chosen by hand") : __(m.reason))] : m.reason === "In stock" ? __("In stock") : this.badge(__(m.reason), "bad")],
            [__("Price"), m => !m.supplier ? "–" : m.rate < m.list_rate ? [this.el("div", null, this.money(m.rate)), this.el("div", "small text-muted", m.price_break
                ? __("bought up to the break of {0}", [this.number(m.price_break)]) : __("price break, list {0}", [this.money(m.list_rate)]))] : this.money(m.rate), 1], [__("Order Date"), m => this.date(m.order_date)],
            [__("Receipt Date"), m => m.late_days > 0 ? [this.date(m.receipt_date), " ", this.badge(__("{0} days late", [m.late_days]), "warn")] : this.date(m.receipt_date)],
            ["", m => m.purchase_order ? [this.link("Purchase Order", m.purchase_order), this.el("div", "small text-muted", __(purchase_orders[m.purchase_order]?.status || "Deleted"))]
                : m.net_qty ? this.button($("<div>"), __("Compare"), () => this.suppliers(m)) : ""],
        ], materials, __("Nothing to buy."));
    }

    async suppliers(material) {
        const options = await this.call("supplier_options", {name: this.name, row: material.name});
        const dialog = new frappe.ui.Dialog({title: __("Suppliers of {0}", [material.item_name]), size: "extra-large"});
        this.el("p", "text-muted", __("Need {0} by {1}.", [this.number(material.net_qty), this.date(material.required_by)])).appendTo(dialog.body);
        this.el("p", "text-muted", __("On-time delivery joins the rate entered on the supplier, counted as 10 deliveries, with the Purchase Receipts of the last 365 days. A price break is bought only when its amount plus holding the extra units ({0}% a year) is lower.", [this.number(this.data.plan.holding_rate || 0)])).appendTo(dialog.body);
        this.table($(dialog.body), [
            [__("Supplier"), o => [this.el("div", null, o.supplier_name), o.supplier === material.supplier ? this.badge(__("Chosen"), "good") : ""]],
            [__("Price"), o => o.rate < o.list_rate ? [this.el("div", null, this.money(o.rate)), this.el("div", "small text-muted", o.price_break ? __("bought up to the break of {0}", [this.number(o.price_break)]) : __("price break, list {0}", [this.money(o.list_rate)]))] : this.money(o.rate), 1],
            [__("Order quantity"), o => this.number(o.order_qty), 1], [__("Amount"), o => this.money(o.amount), 1], [__("Lead time"), o => __("{0} days", [o.lead_days]), 1],
            [__("On time"), o => [this.el("div", null, `${this.number(o.on_time, 1)}%`), this.el("div", "small text-muted", o.deliveries
                ? __("{0}% entered, {1} of {2} deliveries on time", [this.number(o.on_time_entered), o.on_time_kept, o.deliveries]) : __("entered, no delivery yet"))], 1],
            [__("Receipt Date"), o => this.date(o.receipt_date)], [__("Assessment"), o => this.badge(__(o.reason), !o.in_time ? "bad" : o.reliable ? "good" : "warn")],
            ["", o => this.data.can.write && o.supplier !== material.supplier ? this.button($("<div>"), __("Choose"), () => {
                dialog.hide();
                frappe.prompt([{fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", description: __("Kept in the timeline of the plan.")}],
                    ({reason}) => this.act("choose_supplier", {row: material.name, supplier: o.supplier, reason}, __("Saving…"), __("The supplier was changed.")), __("Choose {0}", [o.supplier_name]), __("Choose"));
            }) : ""],
        ], options, __("No supplier has a valid price for this material."));
        dialog.show();
    }

    async show_control() {
        const body = this.body, waiting = this.el("p", "text-muted", __("Reading Work Orders and machine hours…")).appendTo(body);
        const data = await this.call("production_overview", {name: this.name});
        if (body !== this.body) return;
        waiting.remove();
        const {summary, lots} = data, open = lots.filter(l => !l.done);
        this.tiles([
            [__("Lots finished"), `${lots.length - open.length} / ${lots.length}`, __("{0} units made", [this.number(lots.reduce((s, l) => s + l.made, 0))])],
            [__("Lots later than planned"), summary.late_lots, summary.late_lots ? __("up to {0} days", [summary.max_delay]) : __("on schedule"), summary.late_lots ? "warn" : "good"],
            [__("Lots that miss their sales week"), summary.missed_lots, summary.shortages.length ? __("stock runs out from {0}", [this.date(summary.shortages.map(s => s.from).sort()[0])]) : __("stock is enough"), summary.missed_lots ? "bad" : "good"],
            [__("Extra cost of overtime"), this.money(summary.extra_cost), __("{0} hours", [this.number(summary.overtime_hours, 1)])],
        ]);
        this.event_form(data);
        this.table(this.section(__("Recorded events")), [
            [__("Event"), e => __(e.kind)], [__("Machine"), e => e.workstation || __("Every machine")], [__("Days"), e => `${this.date(e.from_date)} – ${this.date(e.to_date)}`],
            [__("Response"), e => __(LED_RESPONSES[e.response])], [__("Extra cost"), e => this.money(e.extra_cost), 1], [__("Note"), e => e.note || ""],
            ["", e => this.data.can.control ? this.button($("<div>"), __("Remove"), () => frappe.confirm(__("Remove this event? The expected finish of the lots is calculated again."),
                async () => { await this.call("cancel_event", {event: e.name}, __("Calculating…")); this.reload(); })) : ""],
        ], data.events, __("No event is recorded. Production follows the plan."));
        const load = this.section(__("Machine load by week"), __("Used share of regular hours for all approved plans. 100% means no hours are free."));
        const heat = value => this.el("span", "led-heat", value == null ? "–" : `${value}%`).css(value == null ? {} : {background: `color-mix(in srgb, var(--led-series-1) ${Math.min(100, value) * .55}%, transparent)`});
        this.table(load, [[__("Machine"), m => m.machine], ...data.load.weeks.map((week, i) => [moment(week).format("DD/MM"), m => heat(m.cells[i]), 1])], data.load.machines, __("No open work."));
        this.table(this.section(__("Lots")), [
            [__("Lot"), l => l.lot], [__("Made"), l => `${this.number(l.made)} / ${this.number(l.qty)}`, 1], [__("Planned finish"), l => this.date(l.end_date)], [__("Expected finish"), l => this.date(l.finish)],
            [__("Status"), l => l.done ? this.badge(__("Finished"), "good") : l.late_for_sale ? this.badge(__("{0} days late, misses its sales week", [l.delay ?? "?"]), "bad")
                : l.delay ? this.badge(__("{0} days late, still in time for sale", [l.delay]), "warn") : this.badge(__("On schedule"), "good")],
            [__("Work Order"), l => l.work_order ? [this.link("Work Order", l.work_order), " ", this.el("span", "text-muted", __(l.order_status || ""))] : "–"],
        ], [...lots].sort((a, b) => a.done - b.done), "");
    }

    event_form(data) {
        const box = this.section(__("What if a machine stops?"), __("Enter an event to compare four responses. Nothing is saved until you apply one."));
        const form = this.el("div", "led-form").appendTo(box);
        const fields = {};
        const add = (fieldname, label, fieldtype, extra = {}) => {
            fields[fieldname] = frappe.ui.form.make_control({parent: this.el("div").appendTo(form), render_input: true, df: {fieldname, label, fieldtype, ...extra}});
            if (extra.default != null) fields[fieldname].set_value(extra.default);
        };
        const names = data.machines.map(m => m.name), kinds = ["Breakdown", "Maintenance", "Staff shortage", "Overtime"];
        const toggle = () => {
            const kind = fields.kind?.get_value();
            fields.loss?.$wrapper.parent().toggle(kind === "Staff shortage");
            fields.hours?.$wrapper.parent().toggle(kind === "Overtime");
        };
        add("kind", __("Event"), "Select", {options: kinds.map(k => ({value: k, label: __(k)})), default: "Breakdown", change: toggle});
        add("workstation", __("Machine"), "Select", {options: ["", ...names], default: names.find(n => n.startsWith("Final Assembly")) || names[0]});
        add("from_date", __("From"), "Date", {default: frappe.datetime.add_days(data.today, 1)});
        add("days", __("Number of Days"), "Int", {default: 7});
        add("loss", __("Capacity Lost (%)"), "Int", {default: 30});
        const legal = __("At most half of a regular working day, and 40 hours a month on each machine (Labour Code 2019, article 107).");
        add("hours", __("Hours per Day"), "Float", {default: 2, precision: 1, description: legal});
        add("overtime", __("Overtime Available (Hours per Day)"), "Float", {default: 2, precision: 1, description: legal});
        toggle();
        const values = () => {
            const get = key => fields[key].get_value();
            return {kind: get("kind"), workstation: get("workstation"), from_date: get("from_date"), to_date: get("from_date") && frappe.datetime.add_days(get("from_date"), Math.max(1, get("days") || 1) - 1),
                loss: get("kind") === "Staff shortage" ? get("loss") : 0, hours: get("kind") === "Overtime" ? get("hours") : 0};
        };
        const actions = this.el("div", "led-actions").appendTo(box), result = this.el("div").attr("aria-live", "polite").appendTo(box);
        this.button(actions, __("Compare Responses"), async () => {
            const event = values(), overtime = fields.overtime.get_value();
            this.responses(result, event, overtime, await this.call("compare_responses", {name: this.name, event, overtime}, __("Simulating…")));
        }, true);
        this.button(actions, __("Find the Best Maintenance Dates"), async () => {
            const event = values();
            const choices = await this.call("maintenance_dates", {name: this.name, workstation: event.workstation, days: fields.days.get_value()}, __("Simulating…"));
            result.empty().append(this.el("h5", null, __("Best first days to stop {0} for {1} days", [event.workstation, fields.days.get_value()])));
            this.table(result, [[__("From"), c => this.date(c.from_date)], [__("To"), c => this.date(c.to_date)], [__("Late lots"), c => c.late_lots, 1], [__("Miss their sales week"), c => c.missed_lots, 1], [__("Longest delay"), c => __("{0} days", [c.max_delay]), 1],
                ["", c => this.button($("<div>"), __("Use These Dates"), () => {
                    fields.kind.set_value("Maintenance");
                    fields.from_date.set_value(c.from_date);
                    result.empty().append(this.el("p", "text-muted", __("The dates are in the form. Compare the responses next.")));
                })]], choices, "");
        });
    }

    responses(parent, event, overtime, data) {
        parent.empty();
        const grid = this.el("div", "led-options").appendTo(parent);
        data.options.forEach(option => {
            const best = option.response === data.recommended;
            const card = this.el("div", `led-option ${best ? "led-best" : ""}`).appendTo(grid);
            card.append(this.el("h5", null, __(LED_RESPONSES[option.response])), best ? this.badge(__("Recommended"), "good") : null);
            const facts = $("<dl>").appendTo(card);
            [[__("Late lots"), option.late_lots], [__("Miss their sales week"), option.missed_lots], [__("Longest delay"), __("{0} days", [option.max_delay])],
                [__("Stock runs out"), option.shortages.length ? __("{0} units short", [this.number(option.shortages.reduce((s, r) => s + r.qty, 0))]) : __("No")],
                [__("Overtime"), __("{0} hours", [this.number(option.overtime_hours, 1)])], [__("Extra cost"), this.money(option.extra_cost)]].forEach(([label, value]) => facts.append(this.el("dt", null, label), this.el("dd", null, value)));
            if (this.data.can.control) this.button(card, __("Apply"), () => frappe.confirm(__("Record this event with the response “{0}”? Expected finish dates and draft Work Orders are updated.", [__(LED_RESPONSES[option.response])]),
                () => this.act("apply_response", {event, response: option.response, overtime}, __("Saving…"), __("The response was applied."))), best);
        });
        if (!this.data.can.control) this.el("p", "text-muted", this.data.plan.closed ? __("The plan is closed. It can only be viewed.") : this.data.plan.docstatus ? __("A production manager can apply a response.") : __("A response can be applied after the plan is approved.")).appendTo(parent);
        this.el("p", "text-muted", __("Recommended: the fewest lots that miss their sales week, then the shortest delay, then the lowest cost.")).appendTo(parent);
        const none = data.options[0];
        this.el("p", "text-muted", none.late_lots ? __("Without a response these lots finish late:") : __("This event does not delay any lot.")).appendTo(parent);
        if (none.late_lots) this.table(parent, [[__("Lot"), l => l.lot], [__("Planned finish"), l => this.date(l.planned)], [__("Expected finish"), l => this.date(l.finish)], [__("Delay"), l => l.delay == null ? "–" : __("{0} days", [l.delay]), 1],
            [__("Sales"), l => l.late_for_sale ? this.badge(__("Misses its sales week"), "bad") : this.badge(__("Still in time"), "neutral")]], none.lots, "");
    }

    async show_cost() {
        const body = this.body, waiting = this.el("p", "text-muted", __("Reading costs…")).appendTo(body);
        const lots = await this.call("lot_costs", {name: this.name});
        if (body !== this.body) return;
        waiting.remove();
        const made = lots.filter(l => l.recorded), total = (rows, key) => rows.reduce((s, r) => s + r[key], 0), difference = total(made, "difference");
        const share = made.length ? difference / total(made, "standard") * 100 : null, signed = v => (v > 0 ? "+" : v < 0 ? "−" : "") + this.number(Math.abs(v), 1);
        this.tiles([
            [__("Lots with recorded cost"), `${made.length} / ${lots.length}`, __("the others show the expected cost")],
            [__("Recorded cost"), this.money(total(made, "actual")), __("standard {0}", [this.money(total(made, "standard"))])],
            [__("Difference from standard"), share == null ? "–" : `${signed(share)}%`, this.money(difference), share >= 5 ? "bad" : share > 0 ? "warn" : ""],
            [__("Lots 5% or more above standard"), lots.filter(l => l.alert).length, null, lots.some(l => l.alert) ? "warn" : ""],
        ]);
        if (made.length) this.table(this.section(__("Why the recorded cost differs")), [[__("Cause"), c => c[1]], [__("Difference"), c => this.money(made.reduce((s, l) => s + l.causes[c[0]], 0)), 1]],
            Object.entries(LED_CAUSES).map(([k, v]) => [k, __(v)]), "");
        const box = this.section(__("Cost of each lot"), __("The standard was fixed when the plan was calculated. Recorded cost comes from Work Orders, Job Cards and stock entries."));
        this.table(box, [
            [__("Lot"), l => l.lot], [__("Quantity"), l => this.number(l.qty), 1], [__("Standard per unit"), l => this.money(l.unit_standard), 1], [__("Cost per unit"), l => this.money(l.unit_actual), 1],
            [__("Difference"), l => l.alert ? this.badge(`${signed(l.percent)}%`, "bad") : `${signed(l.percent || 0)}%`, 1],
            [__("Main cause"), l => [l.main_cause ? __(LED_CAUSES[l.main_cause]) : "–", l.lost ? this.el("div", "small text-muted", __("{0} units lost", [this.number(l.lost)])) : "",
                l.overtime_missing ? this.el("div").append(this.badge(__("Overtime {0} not recorded", [this.money(l.overtime_missing)]), "warn")) : ""]],
            [__("Source"), l => l.recorded ? l.complete ? __("Recorded") : __("Recorded so far") : __("Expected")], ["", l => this.button($("<div>"), __("Details"), () => this.cost_detail(l))],
        ], [...lots].sort((a, b) => b.alert - a.alert), "");
    }

    cost_detail(lot) {
        const dialog = new frappe.ui.Dialog({title: __("Cost of lot {0}", [lot.lot]), size: "extra-large"}), body = $(dialog.body);
        this.tiles([[__("Standard"), this.money(lot.standard)], [lot.recorded ? __("Recorded") : __("Expected"), this.money(lot.actual)], [__("Difference"), this.money(lot.difference), `${this.number(lot.percent, 1)}%`]], body);
        this.table(body, [[__("Cause"), c => __(LED_CAUSES[c])], [__("Difference"), c => this.money(lot.causes[c]), 1]], Object.keys(LED_CAUSES), "");
        this.table(body, [
            [__("Material"), m => m.item], [__("Standard quantity"), m => this.number(m.standard_qty), 1], [__("Quantity"), m => this.number(m.actual_qty), 1], [__("Standard price"), m => this.money(m.standard_rate), 1],
            [__("Price"), m => this.money(m.actual_rate), 1], [__("Due to price"), m => this.money(m.price), 1], [__("Due to quantity"), m => this.money(m.usage), 1],
        ], [...lot.materials].sort((a, b) => Math.abs(b.price + b.usage) - Math.abs(a.price + a.usage)), "");
        if (lot.lost) this.el("p", "text-muted", __("{0} units were lost in the process. Their materials and time are the cause “Lost units”; the other causes compare with the standard of all {1} units started.", [this.number(lot.lost), this.number(lot.qty + lot.lost)])).appendTo(body);
        if (lot.overtime_missing) this.el("p").append(this.badge(__("Overtime of {0} was applied after the Work Order was submitted. Add it as an additional cost on the Manufacture entry.", [this.money(lot.overtime_missing)]), "warn")).appendTo(body);
        if (lot.work_order) body.append(this.link("Work Order", lot.work_order, __("Open Work Order {0}", [lot.work_order])));
        dialog.show();
    }
}
