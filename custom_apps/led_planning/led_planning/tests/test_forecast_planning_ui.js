"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const base = path.resolve(__dirname, "../led_planning");
const evaluate = "forecast-evaluation", generate = "generate-forecast";
const profileItem = {status: "recommended", winner: "weekday_mean", metric: "mae", score: "2", common_periods: 2, pairs: 6,
    tie_break: "method_id", excluded_methods: {ppc_wls: "METHOD_FAILED"}};
const settings = {delta: 0.05, review_days: 7, lead_days: 7};
const evaluation = {
    name: "comparison", range_start: "2026-07-01", range_end: "2026-08-01", valid_period_count: 2, excluded_periods: [],
    provenance: {company: "Company", items: ["Item-A"], settings, methods: ["weekday_mean", "ols"], horizon: 10,
        algorithm: "operational-forecast-v2", period_mode: "fixed", gap_days: 7, lead_profiles: [[8, 3]], observed_through: "2026-08-01"},
    recommendation: {policy: "forecast-recommendation-v1", items: {"Item-A": profileItem}},
    stock_uom_by_item: {"Item-A": "Units"}, item_metrics: {weekday_mean: {"Item-A": {count: 6, mae: 2}}},
    periods: [{origin: "2026-06-23", start: "2026-07-01", end: "2026-07-03"}]
};
const preview = {
    preview_token: "review-token", requested_days: 3, coverage_start: "2026-12-02", calibration_dates: [],
    provenance: {origin: "2026-12-01", from: "2026-12-09", to: "2026-12-11", horizon: 10, method: "weekday_mean"},
    compatible_evaluations: [evaluation.name], stock_uom_by_item: {"Item-A": "Units"},
    summaries: {"Item-A": {total: "6", average: "2"}}, rows: [{item_code: "Item-A", forecast_date: "2026-12-09", forecast_qty: "2"}]
};
const history = {coverage_start: "2026-01-01", coverage_end: "2026-12-01", business_date: "2026-12-07"};
const settle = () => new Promise(resolve => setImmediate(resolve));
const deferred = () => {
    let resolve;
    const promise = new Promise(callback => { resolve = callback; });
    return {promise, resolve};
};

/** Supply the small Frappe Desk and jQuery surface exercised by these pages. */
function desk(route, fixture = {}) {
    const fields = new Map(), actions = {}, calls = [], navigation = [], formHooks = {};
    let current = [route], context = fixture.context;
    class Element {
        constructor(tag) {
            this[0] = this;
            this.tag = tag;
            this.children = [];
            this.handlers = {};
            this.attrs = {};
            this.isConnected = true;
        }
        appendTo(parent) { parent.append(this); return this; }
        append(value) { this.children.push(value); return this; }
        prependTo(parent) { parent.children.unshift(this); return this; }
        empty() { this.children = []; this.label = ""; return this; }
        text(value) { this.empty(); this.label = String(value); return this; }
        attr(name, value) { this.attrs[name] = value; return this; }
        prop(name, value) { return arguments.length === 1 ? this.attrs[name] : this.attr(name, value); }
        val(value) {
            if (arguments.length) { this.value = value; return this; }
            return this.value ?? this.children.find(child => child.tag === "option")?.value ?? "";
        }
        on(event, selector, callback) { this.handlers[event] = callback || selector; return this; }
        off() { this.handlers = {}; return this; }
        trigger(event) { return this.handlers[event]?.() ?? this; }
        toggle(value) { this.hidden = !value; return this; }
        hide() { return this.toggle(false); }
        is() { return !this.hidden; }
        toggleClass() { return this; }
        addClass() { return this; }
        add() { return this; }
        find() { return new Element("result"); }
        remove() { return this; }
    }
    const root = new Element("main"), wrapper = new Element("wrapper");
    const $ = value => value instanceof Element ? value : new Element(/^<([\w]+)/.exec(value)?.[1] || "node");
    function nodes(parent = root) {
        return [parent, ...parent.children.flatMap(child => child instanceof Element ? nodes(child) : [])];
    }
    const ui = {
        go(destination, scope) { navigation.push([destination, scope]); },
        take(destination) { if (destination !== route) return {}; const value = context; context = null; return value || {}; },
        pager(_parent, page, size, count, action) { actions.pager = {page, size, count, action}; },
        safeMultiSelect() {},
    };
    const frappe = {
        require: () => Promise.resolve(), pages: {[evaluate]: {}, [generate]: {}},
        defaults: {get_user_default: () => "Company"},
        user: {has_role: () => true}, session: {user: "planner"}, model: {can_create: () => true},
        utils: {escape_html: value => value},
        get_route: () => current, set_route: (...args) => { current = args; navigation.push(args); },
        ui: {
            make_app_page: () => ({main: root, set_primary_action: (_label, fn) => { actions.primary = fn; },
                set_secondary_action: (_label, fn) => { actions.secondary = fn; },
                clear_secondary_action: () => { delete actions.secondary; }}),
            form: {
                make_control: args => {
                    let value = args.doc[args.df.fieldname];
                    const input = new Element("input");
                    const field = {df: args.df, $input: input, get_value: () => value,
                        set_input: next => { value = next; }, set_value: next => { value = next; }};
                    fields.set(args.df.fieldname, field);
                    return field;
                },
                on: (name, hooks) => { formHooks[name] = hooks; }
            }
        },
        xcall: async (method, args) => {
            calls.push({method, args});
            if (fixture.api) {
                const response = fixture.api(method, args);
                if (response !== undefined) return response;
            }
            if (method === "frappe.client.get_list") {
                return args.doctype === "Company" ? [{name: "Company"}] :
                    (args.filters.name?.[1] || ["Item-A"]).map(name => ({name}));
            }
            if (method.endsWith(".history_summary")) return history;
            if (method.endsWith(".preview")) return preview;
            if (method.endsWith(".get") || method.endsWith(".run")) return evaluation;
            if (method.endsWith(".get_series")) return {rows: [{forecast_date: "2026-07-01", forecast_qty: "2", actual: "0", method: "weekday_mean", phase: "direct"}],
                stock_uom: "Units", page: args.page, page_size: 90, total: 180};
            if (method.endsWith(".save")) return {version: "version-1"};
            throw Error("Unexpected method " + method);
        }
    };
    const js = vm.createContext({frappe, $, window: {ledPlanningUI: ui},
        document: {createTextNode: String}, __: (message, values = []) =>
            message.replace(/\{(\d+)\}/g, (match, index) => values[index] ?? match)});
    const filename = route === "version" ? "doctype/led_forecast_version/led_forecast_version.js" :
        `page/${route.replaceAll("-", "_")}/${route.replaceAll("-", "_")}.js`;
    vm.runInContext(readFileSync(path.join(base, filename), "utf8"), js, {filename});
    frappe.pages[route]?.on_page_load(wrapper);
    return {fields, actions, calls, navigation, root, wrapper, formHooks,
        show: () => route === generate ? wrapper.showGeneration() : wrapper.showEvaluation(),
        set(name, value) { const field = fields.get(name); field.set_input(value); field.df.change(); },
        last(method) { return calls.filter(call => call.method.endsWith("." + method)).at(-1)?.args; },
        text: () => nodes().map(node => node.label).filter(Boolean).join(" "),
        button: label => nodes().find(node => node.tag === "button" && node.label === label),
        Element};
}

test("recommendation explains zero demand, tie and exclusions, then hands off the chosen model", async () => {
    const ui = desk(evaluate, {context: {company: "Company", items: ["Item-A"], mode: "profile",
        planning_date: "2026-12-01", forecast_from: "2026-12-09", forecast_to: "2026-12-11",
        date_from: "2026-07-01", date_to: "2026-08-01"}});
    await ui.show();
    await ui.actions.primary();
    await settle();
    assert.equal(ui.last("run").period_mode, "profile");
    assert.equal(ui.last("run").target_days, 3);
    assert.equal(ui.last("run").gap_days, 7);
    assert.match(ui.text(), /Recommended model: Weekday Mean/);
    assert.match(ui.text(), /Best among evaluated eligible models/);
    assert.match(ui.text(), /WAPE is undefined/);
    assert.match(ui.text(), /stable method order/);
    assert.match(ui.text(), /Excluded from the recommendation: PPC-WLS/);
    assert.equal(ui.last("get_series").page, 0);
    await ui.actions.pager.action(2);
    assert.equal(ui.last("get_series").page, 1);
    await ui.button("Review recommended model").trigger("click");
    assert.equal(ui.navigation[0][0], generate);
    assert.equal(ui.navigation[0][1].method, "weekday_mean");
    assert.equal(ui.navigation[0][1].from_date, "2026-12-09");
});

test("recommendation renders the score margin to the next eligible model", async () => {
    const winner = {...profileItem, metric: "wape", score: "3.00", tie_break: null,
        eligible_methods: ["weekday_mean", "ols", "wls"],
        scores: {weekday_mean: {wape: "3.00"}, ols: {wape: "4.25"}, wls: {wape: "5.50"}}};
    const ui = desk(evaluate, {context: {company: "Company", items: ["Item-A"], mode: "profile",
        planning_date: "2026-12-01", forecast_from: "2026-12-09", forecast_to: "2026-12-11",
        date_from: "2026-07-01", date_to: "2026-08-01"},
        api: method => method.endsWith(".run")
            ? {...evaluation, recommendation: {items: {"Item-A": winner}}} : undefined});
    await ui.show();
    await ui.actions.primary();
    assert.match(ui.text(), /Next eligible model: 1.25 percentage points higher/);
});

test("empty evaluation removes prior advice and explains insufficient common periods", async () => {
    const ui = desk(evaluate, {
        context: {company: "Company", items: ["Item-A"], mode: "profile", planning_date: "2026-12-01",
            forecast_from: "2026-12-09", forecast_to: "2026-12-11", date_from: "2026-07-01", date_to: "2026-08-01"},
        api: method => method.endsWith(".run") ? {...evaluation, valid_period_count: 0, provenance: null,
            recommendation: {items: {"Item-A": {status: "insufficient_evidence", reason: "INSUFFICIENT_COMMON_PERIODS"}}}} : undefined,
    });
    await ui.show();
    await ui.actions.primary();
    assert.match(ui.text(), /At least two common periods/);
    assert.equal(ui.button("Review recommended model"), undefined);
});

test("compatible model requires explicit selection and preview keeps requested/full coverage distinct", async () => {
    const ui = desk(generate, {context: {company: "Company", items: ["Item-A"], method: "weekday_mean",
        evaluation: evaluation.name, from_date: "2026-12-09", to_date: "2026-12-11", settings}});
    await ui.show();
    await settle();
    assert.match(ui.text(), /Historical advice only/);
    assert.equal(ui.button("Use recommended model"), undefined);
    await ui.actions.primary();
    assert.equal(ui.last("preview").selection_mode, "manual");
    assert.equal(ui.last("preview").optional_evaluation, undefined);
    assert.match(ui.text(), /Requested period: 3 days · Full coverage: 10 days/);
    await ui.button("Use recommended model").trigger("click");
    assert.equal(ui.last("preview").selection_mode, "recommended");
    assert.equal(ui.last("preview").optional_evaluation, evaluation.name);
    await ui.actions.secondary();
    assert.equal(ui.last("save").preview_token, "review-token");
    assert.equal(ui.navigation.at(-1)[2], "version-1");
});

test("an item subset cannot attach historical advice or use a multi-item recommendation", async () => {
    const ui = desk(generate, {
        context: {company: "Company", items: ["Item-A"], method: "weekday_mean", evaluation: evaluation.name,
            from_date: "2026-12-09", to_date: "2026-12-11"},
        api: method => method.endsWith(".get") ? {...evaluation, provenance: {...evaluation.provenance, items: ["Item-A", "Item-B"]},
            recommendation: {items: {"Item-A": profileItem, "Item-B": {...profileItem, winner: "ols"}}}} : undefined
    });
    await ui.show();
    await ui.actions.primary();
    assert.match(ui.text(), /evaluation covers a different item selection/);
    assert.equal(ui.button("Use recommended model"), undefined);
    ui.button("Run compatible evaluation").trigger("click");
    assert.equal(ui.navigation.at(-1)[0], evaluate);
    assert.equal(ui.navigation.at(-1)[1].mode, "profile");
    assert.equal(ui.navigation.at(-1)[1].forecast_from, "2026-12-09");
    await ui.button("Continue with manual selection").trigger("click");
    assert.equal(ui.last("preview").optional_evaluation, undefined);
});

test("date edits reject invalid ranges and discard an in-flight preview", async () => {
    const pending = deferred();
    const ui = desk(generate, {
        context: {company: "Company", items: ["Item-A"]},
        api: method => method.endsWith(".preview") ? pending.promise : undefined
    });
    await ui.show();
    await settle();
    assert.equal(ui.fields.get("from_date").get_value(), "2026-12-08");
    assert.equal(ui.fields.get("to_date").get_value(), "2027-01-04");
    ui.set("from_date", "2026-12-01");
    await ui.actions.primary();
    assert.match(ui.text(), /From Date must be after the business date/);
    assert.equal(ui.last("preview"), undefined);
    ui.set("from_date", "2026-12-09");
    ui.set("to_date", "2026-12-11");
    const request = ui.actions.primary();
    assert.equal(ui.last("preview").to_date, "2026-12-11");
    ui.set("to_date", "2026-12-12");
    pending.resolve(preview);
    await request;
    assert.equal(ui.actions.secondary, undefined);
    assert.doesNotMatch(ui.text(), /Full coverage: 10 days \(/);
});

test("Version renders permitted choice and ignores older decision requests after refresh", async () => {
    const pending = deferred();
    let requests = 0;
    const ui = desk("version", {api: method => {
        if (method.endsWith(".decision")) return ++requests === 1 ? pending.promise :
            {status: "available", method: "weekday_mean", mode: "manual", evaluation: "permitted"};
        return undefined;
    }});
    const buttons = [];
    const frm = {
        doc: {name: "version-1", modified: "first", status: "Draft", forecast_origin: "2026-12-01",
            company: "Company", method: "weekday_mean", forecast_json: JSON.stringify(preview.rows),
            provenance_json: JSON.stringify(preview.provenance)},
        page: {wrapper: ui.wrapper}, $wrapper: ui.wrapper, fields_dict: {}, is_new: () => false, has_perm: () => true,
        dashboard: {parent: ui.root, show() {}, add_section(panel) { ui.root.empty().append(panel); }},
        add_custom_button(label, action) { buttons.push({label, action}); }
    };
    const refresh = ui.formHooks["LED Forecast Version"].refresh;
    refresh(frm);
    frm.doc.modified = "second";
    refresh(frm);
    await settle();
    pending.resolve({status: "available", method: "ols", mode: "recommended", evaluation: "older"});
    await settle();
    assert.match(ui.text(), /Requested days 3/);
    assert.match(ui.text(), /Manual selection: Weekday Mean/);
    assert.doesNotMatch(ui.text(), /Recommended model selected/);
    const evaluationLinks = buttons.filter(button => button.label === "Open Evaluation");
    assert.equal(evaluationLinks.length, 1);
    evaluationLinks[0].action();
    assert.equal(ui.navigation.at(-1)[1], "permitted");
});
