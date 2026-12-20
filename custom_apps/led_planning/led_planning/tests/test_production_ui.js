"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const read = name => readFileSync(path.resolve(__dirname, "..", name), "utf8");
const library = ["led_production_ui", "led_production_replan", "led_production_exceptions"].map(name => read(`public/js/${name}.js`));
const control = read("led_planning/page/production_control/production_control.js");
const settle = async () => { for (let i = 0; i < 12; i++) await new Promise(resolve => setImmediate(resolve)); };
const PLANNER = "LED Production Planner", MANAGER = "LED Production Manager", BUYER = "LED Purchasing Officer", FLOOR = "LED Shop Floor Operator";

/** The small Desk and jQuery surface used by the three views. */
function desk(roles, replies = {}, start = ["production-control"]) {
    const calls = [], navigation = [], handoffs = [], messages = [];
    let current = start, prompt;
    class Element {
        constructor(markup) {
            this.tag = /^<(\w+)/.exec(markup)?.[1];
            this.attrs = Object.fromEntries([...markup.matchAll(/([\w-]+)='([^']*)'/g)].map(match => [match[1], match[2]]));
            this.children = [];
            this.handlers = {};
            this.label = "";
        }
        appendTo(parent) { for (const old of [this.parent]) if (old) old.children = old.children.filter(c => c !== this); this.parent = parent; parent.children.push(this); return this; }
        append(value) { [value].flat().forEach(item => item.appendTo(this)); return this; }
        empty() { this.children = []; this.label = ""; return this; }
        text(value) { this.label = String(value); return this; }
        html(value) { throw new Error("Unsafe markup: " + value); }
        attr(name, value) { this.attrs[name] = value; return this; }
        prop(name, value) { this.attrs[name] = value; return this; }
        addClass() { return this; }
        toggleClass() { return this; }
        toggle(shown) { this.hidden = !shown; return this; }
        val(value) {
            if (arguments.length) { this.value = value; return this; }
            return this.value ?? this.children.find(child => child.tag === "option")?.value ?? "";
        }
        on(event, handler) { this.handlers[event.split(".")[0]] = handler; return this; }
        off() { return this; }
        one(event, handler) { return this.on(event, handler); }
        fire(event) { return this.handlers[event]?.call(this, {currentTarget: this}); }
    }
    const main = new Element("<main>"), wrapper = new Element("<wrapper>");
    const nodes = (parent = main) => parent.hidden ? [] : [parent, ...parent.children.flatMap(child => nodes(child))];
    const $ = value => value instanceof Element ? value : new Element(value);
    const reply = async (method, args, type) => {
        const name = method.split(".").at(-1);
        calls.push({name, args, type});
        const value = typeof replies[name] === "function" ? replies[name](args) : replies[name];
        if (value instanceof Error) throw value;
        return value;
    };
    const frappe = {
        pages: {"production-control": {}}, require: () => Promise.resolve(), user: {has_role: role => roles.includes(role)}, session: {user: "user@example.invalid"},
        defaults: {get_default: () => "Company"}, datetime: {str_to_user: value => value, get_today: () => "2026-12-20"},
        utils: {escape_html: value => value}, get_route: () => current, set_route: (...args) => navigation.push(args), msgprint: value => messages.push(value),
        prompt: (_fields, done) => { prompt = done; },
        ui: {make_app_page: () => ({main, set_primary_action() {}}), form: {make_control: () => {
            let value = "";
            return {get_value: () => value, set_value: async next => { value = next; }};
        }}},
        xcall: reply, call: ({method, args}) => reply(method, args).then(message => ({message})),
    };
    const ui = {go: (...args) => handoffs.push(args), pager() {},
        revision() { let stamp = 0; return {next: () => ++stamp, current: ticket => ticket === stamp}; }};
    const window = {ledPlanningUI: ui};
    const context = vm.createContext({frappe, $, window, ledPlanningUI: ui, __: (message, values = []) => message.replace(/\{(\d+)\}/g, (match, index) => values[index] ?? match)});
    library.forEach(source => vm.runInContext(source, context));
    const api = {calls, navigation, handoffs, messages, main, window, nodes, settle,
        text: () => nodes().map(item => item.label).filter(Boolean).join(" | "),
        button: label => nodes().find(item => item.tag === "button" && (item.label === label || item.attrs["aria-label"] === label)),
        async click(label) { assert.ok(api.button(label), `No button ${label}: ${api.text()}`); await api.button(label).fire("click"); await settle(); },
        tile: label => nodes().find(item => item.attrs.class?.includes("led-kpi") && item.children[0]?.label === label),
        field: label => nodes().find(item => item.attrs["aria-label"] === label),
        prompt: async values => { prompt(values); await settle(); }, last: name => calls.filter(call => call.name === name).at(-1),
        async page() { vm.runInContext(control, context); frappe.pages["production-control"].on_page_load(wrapper); await settle(); return api; },
        async route(...next) { current = next; wrapper.fire("show"); await settle(); },
        async list() { const list = window.ledProductionExceptions(main); await list.load("Company"); await settle(); return list; }};
    return api;
}

const material = {item: "SINK", warehouse: "Stores", uom: "Nos", required: "320", in_wip: "0", stock: "500", reserved: "0", from_stock: "100", short_now: "220",
    uncovered: "0", held_earlier: [{name: "WO-A", qty: "400"}], incoming: [{doctype: "Purchase Order", name: "PO-1", date: "2026-12-23", qty: "220"}], overdue: []};
const order = (name, extra) => ({name, item: "LAMP", uom: "Nos", status: "Not Started", started: false, material_state: "Ready", schedule_state: "On Time", reason: null,
    can_start_now: true, can_make_now: "400", qty: "400", produced: "0", remaining: "400", planned_end: "2026-12-23", ready_date: null, customer_date: null,
    sales_order: null, production_plan: null, missing: [], materials: [], job_cards: [], ...extra});
const orders = [order("WO-A", {}), order("WO-B", {material_state: "Awaiting Receipt", schedule_state: "Late", can_start_now: false, can_make_now: "100", remaining: "320",
    qty: "320", ready_date: "2026-12-23", missing: [{item: "SINK", qty: "220", uom: "Nos", no_date: false}], materials: [material]}),
    order("WO-C", {material_state: "Needs Review", schedule_state: "Not Assessed", can_start_now: false, can_make_now: null, reason: "Stock Entries do not match"})];
const operations = {production_control: {as_of_date: "2026-12-20", read_at: "2026-12-20 08:00:00", work_orders: orders, priority_plan: null, summary: {}}, capacity_by_day: {rows: []}};

test("production control says what is missing, whether an order can run and that nothing is reserved", async () => {
    const page = await desk([PLANNER], operations).page();
    const text = page.text();
    assert.match(text, /No stock is reserved in ERPNext/);
    assert.match(text, /Missing 220 Nos of SINK/);
    assert.match(text, /Only part of it \| 100 of 320 Nos/);
    assert.match(text, /Yes, all of it/);
    assert.match(text, /Check the data first/);
    assert.equal(page.tile("Can run now").children[1].label, "1");
    await page.click("Materials of WO-B");
    assert.match(page.text(), /400 goes first to WO-A/);
    assert.match(page.text(), /It is not a reservation/);
    await page.click("PO-1");
    assert.deepEqual(page.navigation.at(-1), ["Form", "Purchase Order", "PO-1"]);
});

test("a tile filters the list and Show All returns", async () => {
    const page = await desk([PLANNER], operations).page();
    await page.tile("Late or at risk").fire("click");
    assert.ok(page.button("WO-B") && !page.button("WO-A"));
    await page.click("Show All");
    assert.ok(page.button("WO-A"));
});

test("routes of the exception list open one order or one day", async () => {
    const page = await desk([PLANNER], operations).page();
    await page.route("production-control", "order", "WO-B");
    assert.ok(page.button("WO-B") && !page.button("WO-C"));
    assert.match(page.text(), /Materials of WO-B/);
    await page.route("production-control", "day", "2026-12-24");
    assert.equal(page.last("capacity_by_day").args.from_date, "2026-12-24");
    assert.equal(page.last("capacity_by_day").args.to_date, "2026-12-24");
});

test("only a Planner or Manager is offered the plans; Shop Floor is not", async () => {
    assert.ok((await desk([PLANNER], operations).page()).button("Plan Again"));
    const manager = await desk([MANAGER], operations).page();
    assert.ok(manager.button("Review Plans") && !manager.button("Plan Again"));
    const floor = await desk([FLOOR], operations).page();
    assert.ok(!floor.button("Review Plans") && !floor.button("Plan Again"));
    await floor.route("production-control", "replan");
    assert.equal(floor.last("get_plan"), undefined);
});

test("the workload names a Job Card whose own date differs", async () => {
    const row = {date: "2026-12-21", workstation: "Bench", planned_hours: 4, actual_hours: 0, available_hours: 8, utilization_pct: 50, state: "Scheduled",
        job_cards: [{name: "JC-1", work_order: "WO-B", operation: "Test", status: "Open", card_date: "2026-12-25"}]};
    const page = await desk([PLANNER], {...operations, capacity_by_day: {rows: [row]}}).page();
    assert.match(page.text(), /card shows 2026-12-25/);
    assert.match(page.text(), /ERPNext does not move their Job Cards/);
});

test("a failed read shows no numbers", async () => {
    const page = await desk([PLANNER], {...operations, production_control: new Error("down")}).page();
    assert.match(page.text(), /could not be loaded/);
    assert.equal(page.tile("Can run now"), undefined);
});

const side = (end, late, state = "Ready", missing = []) => ({start: "2026-12-20", end, late_days: late, material_state: state, can_make_now: "1", ready_date: null, missing});
const planRow = (name, rank) => ({name, rank, old_rank: rank, item: "LAMP", qty: "10", uom: "Nos", hours: "1", native_start: "2026-12-20", native_end: "2026-12-21", customer_date: null,
    due: "2026-12-21", before: side("2026-12-30", 6), after: side("2026-12-21", 0)});
const figures = (late_orders, late_days) => ({late_orders, late_days, short_lines: 1, unscheduled: 0});
const calculated = names => ({company: "Company", workstation: "Bench", digest: "digest-" + names.join(""), rows: names.map((name, i) => planRow(name, i + 1)), unchanged: [],
    affected: [], before: figures(1, 6), after: figures(0, 0)});
const planning = {...operations, get_plan: {plans: [], stations: ["Bench"], workstation: "Bench", plan: calculated(["WO-A", "WO-B"]), can_plan: true, can_decide: false},
    preview: args => calculated(JSON.parse(args.sequence || '["WO-A","WO-B"]'))};
const saved = (state, actions, extra = {}) => ({name: "PLAN-1", company: "Company", state, workstation: "Bench", planning_date: "2026-12-20", is_today: true, reason_type: "Supply",
    reason: "Late supplier", decision_reason: "", modified: "m1", result: calculated(["WO-B", "WO-A"]), history: [], progress: null,
    actions: {edit: false, submit: false, withdraw: false, decide: false, cancel: false, ...actions}, ...extra});

test("a changed order must be calculated before it can be saved, with the digest that was shown", async () => {
    const page = await desk([PLANNER], {...planning, save_draft: saved("Draft", {submit: true})}, ["production-control", "replan"]).page();
    await page.click("Move WO-B up");
    assert.equal(page.button("Save Draft").attrs.disabled, true);
    assert.match(page.text(), /Calculate first/);
    await page.click("Calculate Plan");
    await page.click("Save Draft");
    assert.equal(page.last("save_draft"), undefined);
    assert.equal(page.messages.length, 1);
    page.field("What changed?").val("Supply");
    page.field("Explanation").val("Late supplier");
    await page.click("Save Draft");
    assert.equal(page.last("save_draft").args.sequence, '["WO-B","WO-A"]');
    assert.equal(page.last("save_draft").args.digest, "digest-WO-BWO-A");
    assert.ok(page.button("Submit for Approval"));
});

test("changing a Draft shows figures of the order in the Draft, not of the current order", async () => {
    const page = await desk([PLANNER], {...planning, get_replan: saved("Draft", {edit: true})}, ["production-control", "replan", "PLAN-1"]).page();
    await page.click("Change Plan");
    assert.equal(page.last("preview").args.sequence, '["WO-B","WO-A"]');
    assert.equal(page.button("Save Draft").attrs.disabled, false);
    await page.click("Save Draft");
    assert.equal(page.last("save_draft").args.name, "PLAN-1");
    assert.equal(page.last("save_draft").args.sequence, '["WO-B","WO-A"]');
});

test("a changed forecast goes to planning and saves nothing here", async () => {
    const page = await desk([PLANNER], planning, ["production-control", "replan"]).page();
    page.field("What changed?").val("Forecast").fire("change");
    assert.equal(page.button("Save Draft"), undefined);
    await page.click("Open MM Planning");
    assert.equal(page.handoffs[0][0], "demand-forecast-explorer");
    assert.equal(page.last("save_draft"), undefined);
});

test("the manager decides only what the server offers, and only on the day of calculation", async () => {
    const pending = saved("Pending Approval", {decide: true});
    const page = await desk([MANAGER], {...planning, get_replan: pending, decide: saved("Approved", {}, {progress: {carried_out: false, read_at: "2026-12-20 09:00:00",
        rows: [{name: "WO-B", state: "Not changed", target_start: "2026-12-20", target_end: "2026-12-21", native_start: null, native_end: null}]}})},
    ["production-control", "replan", "PLAN-1"]).page();
    await page.click("Approve");
    await page.prompt({reason: ""});
    assert.equal(page.last("decide").args.decision, "Approved");
    assert.equal(page.last("decide").args.modified, "m1");
    assert.match(page.text(), /did not change any Work Order/);
    const old = await desk([MANAGER], {...planning, get_replan: {...pending, is_today: false}}, ["production-control", "replan", "PLAN-1"]).page();
    assert.equal(old.button("Approve").attrs.disabled, true);
    assert.ok(old.button("Reject"));
    const planner = await desk([PLANNER], {...planning, get_replan: saved("Pending Approval", {withdraw: true})}, ["production-control", "replan", "PLAN-1"]).page();
    assert.ok(!planner.button("Approve") && planner.button("Withdraw"));
});

const problem = (rule, extra) => ({key: rule, rule, source_doctype: "Work Order", source_name: "WO-B", source_row: "", date: "2026-12-23", severity: "Urgent",
    owner_role: PLANNER, orders: ["WO-B"], record: null, actions: {take: false, note: false}, ...extra});
const view = (rows, extra = {}) => ({state: "ready", read_at: "2026-12-20 08:00:00", last_checked: null, tiles: {can_start: 1, short: 1, late: 1, sales_orders: null},
    rules: ["Material shortage", "Late order", "Late purchase"], by_rule: {"Material shortage": 1, "Late order": 0, "Late purchase": 0}, can_check: false, can_plan: false, rows,
    count: rows.length, page: 1, page_size: 50, ...extra});
const shortage = problem("Material shortage", {missing: [{item: "SINK", qty: "220", uom: "Nos"}], expected: null, actions: {take: true, note: false}});

test("the list explains the problem, takes it and has no button that closes it", async () => {
    const page = desk([PLANNER], {get_view: view([shortage], {can_check: true}), check_now: {found: 1, reopened: 0, resolved: 0, open: 1}, take: {}});
    await page.list();
    assert.equal(page.calls.filter(call => call.name === "check_now").length, 1);
    assert.match(page.text(), /Missing 220 Nos of SINK · no delivery date/);
    assert.ok(!page.button("Resolve") && !page.button("Close"));
    assert.equal(page.tile("Customer orders at risk"), undefined);
    await page.click("Take");
    assert.equal(page.last("take").args.key, "Material shortage");
    assert.equal(page.calls.filter(call => call.name === "check_now").length, 1);
    await page.click("View Materials");
    assert.deepEqual(page.navigation.at(-1), ["production-control", "order", "WO-B"]);
});

test("a late order says which date it misses", async () => {
    const late = problem("Late order", {state: "At Risk", remaining: "400", uom: "Nos", expected: "2026-12-29", planned_end: "2026-12-23", customer_date: "2027-01-01"});
    const page = desk([FLOOR], {get_view: view([late])});
    await page.list();
    assert.match(page.text(), /At Risk: 400 Nos still open · expected 2026-12-29 · planned end 2026-12-23 · customer date 2027-01-01/);
});

test("a source that cannot be read is not shown as zero and starts no check", async () => {
    const page = desk([MANAGER], {get_view: view([], {state: "unavailable", tiles: null, by_rule: null, count: null, can_check: true})});
    await page.list();
    assert.match(page.text(), /nothing was closed/);
    assert.equal(page.tile("Orders that can run now").children[1].label, "Not available");
    assert.doesNotMatch(page.text(), /No open problem/);
    assert.equal(page.last("check_now"), undefined);
});

test("Purchasing opens native records only, and other roles get no list", async () => {
    const purchase = problem("Late purchase", {source_doctype: "Purchase Order", source_name: "PO-1", item: "SINK", qty: "220", uom: "Nos", expected: "2026-12-29", overdue: false});
    const page = desk([BUYER], {get_view: view([purchase])});
    await page.list();
    assert.match(page.text(), /220 Nos of SINK needed by 2026-12-23 · expected 2026-12-29/);
    assert.equal(page.tile("Orders that can run now").handlers.click, undefined);
    assert.equal(page.last("check_now"), undefined);
    await page.click("Open Purchase Order");
    assert.deepEqual(page.navigation.at(-1), ["Form", "Purchase Order", "PO-1"]);
    const other = desk(["LED Demand Planner"], {});
    await other.list();
    assert.equal(other.calls.length, 0);
});

const origin = (state, rows = []) => ({work_order: "WO-B", sales_order: "SO-1", production_plan: null, state, rows});
const planned = {item: "SINK", qty: "320", uom: "Nos", required_date: "2026-12-27", demand_date: "2026-12-28", demand_qty: "320", forecast_replaced: "13", run: "RUN-1",
    planned_on: "2026-12-20", forecast_version: "FC-1", proposal: null, material_request: "MR-1",
    orders: [{name: "PO-1", qty: "320", received: "200", date: "2026-12-23", receipts: ["PR-1", null]}]};

test("the planning origin links every stored record and does not claim that stock belongs to the order", async () => {
    const page = await desk([PLANNER], {...operations, get_origin: origin("Planned", [planned])}).page();
    await page.click("Materials of WO-B");
    await page.click("Planning Origin");
    assert.deepEqual([page.last("get_origin").args.work_order, page.last("get_origin").type], ["WO-B", "GET"]);
    for (const name of ["FC-1", "RUN-1", "MR-1", "PO-1", "PR-1"]) assert.ok(page.button(name), name);
    assert.match(page.text(), /Customer order · /);
    assert.match(page.text(), /replaced 13 of the forecast for 2026-12-28/);
    assert.match(page.text(), /received 200 of 320/);
    assert.match(page.text(), /Not available to you/);
    assert.match(page.text(), /Received stock is shared/);
});

test("an order without a traceable purchase says so, and Shop Floor is not offered the origin", async () => {
    for (const [state, words] of [["No customer order", /no Sales Order/], ["No released purchase", /comes from stock or other purchases/], ["Hidden", /not available to you/]]) {
        const page = await desk([MANAGER], {...operations, get_origin: origin(state)}).page();
        await page.click("Materials of WO-B");
        await page.click("Planning Origin");
        assert.match(page.text(), words);
    }
    const floor = await desk([FLOOR], operations).page();
    await floor.click("Materials of WO-B");
    assert.equal(floor.button("Planning Origin"), undefined);
});

test("only a cost viewer gets the production cost link of an order", async () => {
    const page = await desk([MANAGER], operations).page();
    await page.click("Materials of WO-B");
    await page.click("Production Cost");
    assert.deepEqual(page.navigation.at(-1), ["production-cost", "WO-B"]);
    for (const role of [PLANNER, FLOOR]) {
        const other = await desk([role], operations).page();
        await other.click("Materials of WO-B");
        assert.equal(other.button("Production Cost"), undefined, role);
    }
});
