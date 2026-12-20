"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const route = "procurement-payment-planning";
const source = readFileSync(path.resolve(__dirname, "../led_planning/page/procurement_payment_planning/procurement_payment_planning.js"), "utf8");
const settle = async () => { for (let i = 0; i < 12; i++) await new Promise(resolve => setImmediate(resolve)); };
const PLANNER = "LED Production Planner", OFFICER = "LED Purchasing Officer", MANAGER = "LED Production Manager";

/** The small Desk and jQuery surface used by the page. */
function desk(roles, replies = {}, start = [route]) {
    const calls = [], navigation = [], alerts = [], actions = {};
    let current = start, shown, prompt;
    class Element {
        constructor(markup) {
            this[0] = this;
            this.tag = /^<([\w]+)/.exec(markup)?.[1];
            this.attrs = Object.fromEntries([...markup.matchAll(/([\w-]+)='([^']*)'/g)].map(match => [match[1], match[2]]));
            this.children = [];
            this.handlers = {};
            this.label = "";
        }
        appendTo(parent) { parent.children.push(this); return this; }
        prependTo(parent) { parent.children.unshift(this); return this; }
        append(value) { this.children.push(...[value].flat().filter(item => !this.children.includes(item))); return this; }
        empty() { this.children = []; this.label = ""; return this; }
        remove() { this.removed = true; return this; }
        text(value) { this.label = String(value); return this; }
        attr(name, value) { this.attrs[name] = value; return this; }
        prop(name, value) { this.attrs[name] = value; return this; }
        val(value) {
            if (arguments.length) { this.value = value; return this; }
            return this.value ?? this.children.find(child => child.tag === "option")?.value ?? "";
        }
        on(event, handler) { this.handlers[event] = handler; return this; }
        fire(event, context = {}) { return this.handlers[event]?.call(context); }
    }
    const main = new Element("<main>"), wrapper = new Element("<wrapper>");
    const nodes = (parent = main) => [parent, ...parent.children.filter(child => !child.removed).flatMap(child => nodes(child))];
    const $ = value => value instanceof Element ? value : new Element(value);
    const frappe = {
        pages: {[route]: {}}, require: () => Promise.resolve(), user: {has_role: role => roles.includes(role)},
        defaults: {get_user_default: () => "Company"}, datetime: {str_to_user: value => value, get_today: () => "2026-12-19"},
        get_route: () => current, set_route: (...args) => navigation.push(args), show_alert: value => alerts.push(value.message),
        prompt: (_fields, done) => { prompt = done; },
        ui: {make_app_page: () => ({main, set_primary_action: (_label, fn) => { actions.refresh = fn; }})},
        xcall: async (method, args, type) => {
            const name = method.split(".").at(-1);
            calls.push({name, args, type});
            const reply = replies[name];
            if (reply instanceof Error) throw reply;
            return typeof reply === "function" ? reply(args) : reply;
        },
    };
    const ui = {
        revision() { let stamp = 0; return {next: () => ++stamp, current: ticket => ticket === stamp}; },
        control: () => { let value = ""; return {get_value: () => value, set_value: async next => { value = next; }}; },
        pager: (...args) => { actions.pager = args; },
    };
    const context = vm.createContext({frappe, $, ledPlanningUI: ui, window: {ledPlanningUI: ui},
        __: (message, values = []) => message.replace(/\{(\d+)\}/g, (match, index) => values[index] ?? match)});
    vm.runInContext(source, context, {filename: route});
    frappe.pages[route].on_page_load(wrapper);
    return {calls, navigation, alerts, actions, nodes,
        async show() { wrapper.fire("show"); await settle(); },
        text: () => nodes().map(item => item.label).filter(Boolean).join(" | "),
        button: label => nodes().find(item => item.tag === "button" && item.label === label),
        async click(label) { assert.ok(this.button(label), `No button ${label}`); await this.button(label).fire("click"); await settle(); },
        field: label => nodes().find(item => item.attrs["aria-label"] === label),
        prompt: reason => prompt({reason}), last: name => calls.filter(call => call.name === name).at(-1)?.args};
}

const runs = [{name: "LED-MRP-1", title: "Plan", as_of_date: "2026-12-19"}];
const requirement = {run: "LED-MRP-1", planning_date: "2026-12-19", is_today: true, warehouse: "Stores", can_hand_over: true, items: [{
    item: "CHIP", item_name: "LED chip", uom: "Nos", required_qty: "1930", first_required_date: "2027-01-04", last_required_date: "2027-02-08",
    available_stock: "300", confirmed_receipts: "500", open_requests: "0", excluded: [{}], proposals: [],
    rows: [{required_date: "2027-01-04", qty: "102", release_date: "2026-12-26", finished_item: "LAMP", past: false, warnings: []}]}]};

const alternative = (key, supplier, extra = {}) => ({key, supplier, eligible: true, blocks: [], notices: [], needs_choice: false, uom: "Nos", selected: key === "1",
    deliveries: [{order_date: "2026-12-21", receipt_date: "2026-12-30", latest_order_date: "2026-12-26", purchase_qty: "2000", qty: "2000"}],
    delivery_fit: "Feasible", release_fit: "Advisory only", release_limits: ["70 above the requirement has no requirement row."], reasons: [], shortages: [],
    open_qty: "0", open_from: null, ordered_qty: "2000", excess_qty: "70", delay_days: 5, evidence: {lead: {days: 9, source: "Item Price"}, minimum: null,
        packing: null, terms: null}, history: null, ...extra});
const pricing = {1: {net_amount: "4800000", gross_amount: "5280000", price: {unit_price: "2400", uom: "Nos", source_type: "Item Price", source_name: "IP-1"}, options: [{}]},
    2: {net_amount: "10750000", gross_amount: null, price: null, options: [{}]}};
const ranking = {recommended: "1", recommended_releasable: null, reasons: {1: "Lowest goods cost among the alternatives that deliver in time.", 2: "Not recommended: Short 102."}, warnings: []};
const none = {refresh: false, edit: false, submit: false, withdraw: false, decide: false, decide_blocked: false, cancel: false, revise: false};
const proposal = (changes = {}, actions = {}) => ({name: "LED-PP-1", item_code: "CHIP", state: "Pending Approval", revision: 1, required_qty: "1930", stock_uom: "Nos",
    first_required_date: "2027-01-04", last_required_date: "2027-02-08", freshness: "Current", checked_today: true, checked_at: "2026-12-19", modified: "stamp",
    alternatives: [alternative("1", "Supplier A"), alternative("2", "Supplier B", {delivery_fit: "Not feasible",
        shortages: [{from: "2027-01-04", to: "2027-01-10", qty: "102"}]})],
    pricing, decision: {ranking, selected: "1", reason: "", planned_advance: null}, requirement: {rows: requirement.items[0].rows, excluded: []}, history: [],
    linkage: {status: "None", documents: [], not_requested: "1930", requested: "0", on_order: "0", received: "0"}, overlapping: [], ...changes, actions: {...none, ...actions}});

test("a planner hands over selected Items and reads that nothing is ordered", async () => {
    const ui = desk([PLANNER], {find_runs: runs, get_requirements: requirement, hand_over: [{name: "LED-PP-1"}], get_proposal: proposal({state: "Draft"}),
        get_release_availability: {available: false}});
    await ui.show();
    assert.match(ui.text(), /1,930/);
    assert.match(ui.text(), /1 rows need review in MM Planning/);
    assert.equal(ui.button("Hand over to Purchasing").attrs.disabled, true);
    ui.field("Select CHIP").fire("change", {checked: true});
    assert.equal(ui.button("Hand over to Purchasing").attrs.disabled, false);
    await ui.click("Hand over to Purchasing");
    assert.deepEqual(JSON.parse(JSON.stringify(ui.last("hand_over"))), {run: "LED-MRP-1", items: ["CHIP"], first: null, last: null, forecast: null});
    assert.match(ui.alerts[0], /can take a few minutes/);
    assert.match(ui.alerts[1], /Nothing has been ordered/);
    assert.match(ui.text(), /Draft. Nothing has been ordered/);
});

test("competing approved forecasts need an explicit choice", async () => {
    const conflict = {...requirement, forecast_version: "LED-FC-1", items: [{...requirement.items[0], other_forecasts: 2}, {...requirement.items[0], item: "PCB", other_forecasts: 0}]};
    const ui = desk([PLANNER], {find_runs: runs, get_requirements: conflict, hand_over: [{name: "LED-PP-1"}], get_proposal: proposal({state: "Draft"}), get_release_availability: {available: false}});
    await ui.show();
    ui.field("Select PCB").fire("change", {checked: true});
    assert.equal(ui.button("Hand over to Purchasing").attrs.disabled, false);
    assert.doesNotMatch(ui.text(), /More than one approved forecast/);
    ui.field("Select CHIP").fire("change", {checked: true});
    assert.match(ui.text(), /More than one approved forecast covers the selected demand. This plan uses LED-FC-1/);
    assert.equal(ui.button("Hand over to Purchasing").attrs.disabled, true);
    ui.field("Use LED-FC-1 for this purchase").fire("change", {checked: true});
    assert.equal(ui.button("Hand over to Purchasing").attrs.disabled, false);
    await ui.click("Hand over to Purchasing");
    assert.equal(ui.last("hand_over").forecast, "LED-FC-1");
});

test("reads use GET and changes use POST", async () => {
    const ui = desk([PLANNER], {find_runs: runs, get_requirements: requirement, hand_over: []});
    await ui.show();
    assert.ok(ui.calls.every(call => call.type === "GET"));
});

test("a run from MM Planning opens directly", async () => {
    const ui = desk([PLANNER], {find_runs: [{name: "LED-MRP-9", as_of_date: "2026-12-19"}, ...runs], get_requirements: requirement}, [route, "LED-MRP-1"]);
    await ui.show();
    assert.equal(ui.last("get_requirements").run, "LED-MRP-1");
    assert.equal(ui.last("find_runs"), undefined);
});

test("a proposal behind a newer approved forecast says why it must be planned again", async () => {
    const reason = "A newer approved forecast covers this period. Calculate a new material plan.";
    const ui = desk([MANAGER], {get_proposal: proposal({state: "Approved", freshness: "Changed", checked_today: false, freshness_reason: reason}),
        get_release_availability: {available: false}}, [route, "LED-PP-1"]);
    await ui.show();
    assert.ok(ui.text().includes(reason) && /Changed/.test(ui.text()));
});

test("the comparison shows the recommendation, five checks and reasons", async () => {
    const ui = desk([MANAGER], {get_proposal: proposal(), get_release_availability: {available: false}}, [route, "LED-PP-1"]);
    await ui.show();
    const text = ui.text();
    for (const part of [/Recommended · Selected/, /4,800,000/, /5,280,000/, /Tax not determined/, /102 short from 2027-01-04 to 2027-01-10/, /5 days/,
        /Supplier can be used/, /Delivers in time/, /Fits the release rules/, /Remaining shortage/, /Release available now/, /70 above the requirement/]) assert.match(text, part);
    assert.doesNotMatch(text, /Approve(?!d)/);
});

test("a planner without price access sees no price column", async () => {
    const open = proposal();
    delete open.pricing;
    delete open.decision;
    const ui = desk([PLANNER], {get_proposal: open, get_release_availability: {available: false}}, [route, "LED-PP-1"]);
    await ui.show();
    assert.doesNotMatch(ui.text(), /Goods cost|4,800,000|No supplier can be recommended/);
    assert.match(ui.text(), /Supplier A/);
});

test("a manager must name the proposals that are replaced; a preparer cannot decide", async () => {
    const ui = desk([MANAGER], {get_proposal: proposal({overlapping: ["LED-PP-0"]}, {decide: true}), get_release_availability: {available: false}, decide: {}}, [route, "LED-PP-1"]);
    await ui.show();
    ui.nodes().find(item => item.attrs.type === "checkbox").fire("change", {checked: true});
    ui.field("Comment").val("Agreed");
    await ui.click("Approve");
    assert.deepEqual(JSON.parse(JSON.stringify(ui.last("decide"))), {proposal: "LED-PP-1", modified: "stamp", decision: "Approved", reason: "Agreed", replace: ["LED-PP-0"]});
    const own = desk([MANAGER], {get_proposal: proposal({}, {decide_blocked: true}), get_release_availability: {available: false}}, [route, "LED-PP-1"]);
    await own.show();
    assert.equal(own.button("Approve"), undefined);
    assert.match(own.text(), /Another manager must decide/);
});

test("the officer compares, saves and may submit only a requirement checked today", async () => {
    const draft = changes => proposal({state: "Draft", specs: [{key: "1", supplier: "Supplier A", deliveries: [{order_date: "2026-12-21", qty: "2000"}]}], ...changes}, {edit: true, submit: true});
    const replies = {get_proposal: draft(), get_supplier_sources: {suppliers: ["Supplier A"]}, get_release_availability: {available: false},
        preview_alternatives: {alternatives: draft().alternatives, pricing, ranking}, save_alternatives: "LED-PP-1"};
    const ui = desk([OFFICER], replies, [route, "LED-PP-1"]);
    await ui.show();
    assert.notEqual(ui.button("Submit for approval").attrs.disabled, true);
    await ui.click("Compare");
    assert.deepEqual(JSON.parse(JSON.stringify(ui.last("preview_alternatives").alternatives)), [{key: "1", supplier: "Supplier A", deliveries: [{order_date: "2026-12-21", qty: "2000"}]}]);
    ui.field("Planned advance %").val("30");
    ui.field("Reason for the advance").val("Deposit");
    await ui.click("Save comparison");
    const saved = ui.last("save_alternatives");
    assert.equal(saved.selected, "1");
    assert.deepEqual(JSON.parse(JSON.stringify(saved.planned_advance)), {percent: "30", reason: "Deposit"});
    const old = desk([OFFICER], {...replies, get_proposal: draft({checked_today: false})}, [route, "LED-PP-1"]);
    await old.show();
    assert.equal(old.button("Submit for approval").attrs.disabled, true);
    assert.match(old.text(), /must check the requirement today/);
});

const projection = (changes = {}) => ({currency: "VND", to_date: "2027-03-19", paid_from: "2026-11-19", rights: {projected: true, committed: true, payable: true, paid: true},
    lines: {projected_verified: "0", projected_pending: "21021000", projected_advisory: "5280000", projected_advisory_pending: "0", committed: "1320000", payable: "3003000"},
    totals: {everything: "30624000", without_pending: "9603000", without_advisory: "25344000", without_both: "4323000"}, paid: "7158000",
    before_tax: {projected: "0"}, weeks: [{bucket: "2027-02-01", projected: "14714700", committed: "0", payable: "0", total: "14714700"}], entries: [], entry_count: 0, page: 1,
    page_size: 50, review: [], unresolved: [{document: "PO-1", supplier: "A", amount: "140000", reason: "The advance is above the value not yet invoiced."}], advances: [],
    unallocated: [], other_settlements: [], reconciliation: [], foreign_currency: [], ...changes});

test("payments show separate lines, four totals and unresolved money", async () => {
    const ui = desk(["Accounts User"], {get_payment_projection: projection()});
    await ui.show();
    const text = ui.text();
    for (const part of [/21,021,000/, /5,280,000/, /1,320,000/, /3,003,000/, /30,624,000/, /9,603,000/, /25,344,000/, /4,323,000/, /excluded from future payments/, /Unresolved, not counted/])
        assert.match(text, part);
    assert.equal(ui.button("Purchase Requirements"), undefined);
    assert.equal(ui.button("Supplier Comparison"), undefined);
    assert.deepEqual([...new Set(ui.calls.map(call => call.name))], ["get_payment_projection"]);
});

test("a withheld category is named, not shown as zero, and no total appears", async () => {
    const rights = {projected: true, committed: false, payable: true, paid: true};
    const ui = desk(["Accounts User"], {get_payment_projection: projection({rights, lines: {...projection().lines, committed: null},
        totals: {everything: null, without_pending: null, without_advisory: null, without_both: null}})});
    await ui.show();
    assert.match(ui.text(), /Not available to your role/);
    assert.match(ui.text(), /combined total needs access/);
    assert.doesNotMatch(ui.text(), /30,624,000/);
    assert.equal(ui.text().includes("14,714,700"), true);
    assert.equal(ui.nodes().some(item => item.label === "Total"), false);
});

test("a refused read shows the reason and keeps no earlier figure", async () => {
    const ui = desk(["Accounts User"], {get_payment_projection: Object.assign(new Error("Choose a supplier or a shorter period."))});
    await ui.show();
    assert.match(ui.text(), /Choose a supplier or a shorter period/);
});

test("a slow answer of an earlier view is dropped", async () => {
    let finish;
    const ui = desk([PLANNER, "Accounts User"], {find_runs: () => new Promise(resolve => { finish = resolve; }), get_payment_projection: projection()});
    await ui.show();
    await ui.click("Payment Projection");
    finish(runs);
    await settle();
    assert.match(ui.text(), /30,624,000/);
    assert.equal(ui.calls.some(call => call.name === "get_requirements"), false);
});
