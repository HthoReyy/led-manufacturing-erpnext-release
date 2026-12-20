"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const read = name => readFileSync(path.resolve(__dirname, "..", name), "utf8");
const library = read("public/js/led_production_ui.js"), source = read("led_planning/page/production_cost/production_cost.js"), form = read("public/js/work_order.js");
const settle = async () => { for (let i = 0; i < 20; i++) await new Promise(resolve => setImmediate(resolve)); };

/** The small Desk and jQuery surface of this page. Any markup from data fails the test. */
async function desk(replies, start = ["production-cost"]) {
    const calls = [], navigation = [], controls = {};
    let current = start;
    class Element {
        constructor(markup) {
            this.tag = /^<(\w+)/.exec(markup)?.[1];
            this.attrs = Object.fromEntries([...markup.matchAll(/([\w-]+)='([^']*)'/g)].map(match => [match[1], match[2]]));
            Object.assign(this, {children: [], handlers: {}, label: ""});
        }
        appendTo(parent) { parent.children.push(this); return this; }
        empty() { this.children = []; this.label = ""; return this; }
        text(value) { this.label = String(value); return this; }
        html(value) { throw new Error("Unsafe markup: " + value); }
        attr(name, value) { this.attrs[name] = value; return this; }
        prop(name, value) { return this.attr(name, value); }
        on(event, handler) { event.split(" ").forEach(one => { this.handlers[one.split(".")[0]] = handler; }); return this; }
        off() { return this; }
        fire(event) { return this.handlers[event]?.call(this, {currentTarget: this}); }
    }
    const main = new Element("<main>"), wrapper = new Element("<wrapper>");
    const nodes = (parent = main) => [parent, ...parent.children.flatMap(child => nodes(child))];
    const $ = value => value instanceof Element ? value : new Element(value);
    const frappe = {
        pages: {"production-cost": {}}, require: () => Promise.resolve(), defaults: {get_default: () => "Company"}, datetime: {str_to_user: value => value},
        get_route: () => current, set_route: (...args) => { navigation.push(args); current = args.flat(); return wrapper.fire("show"); },
        ui: {make_app_page: () => ({main, set_primary_action() {}}), form: {make_control: ({df}) => {
            let value = "";
            return controls[df.fieldname] = {df, refresh() {}, get_value: () => value, set_value: async next => {
                // Desk clears a Link whose record does not match the filters of the field.
                const product = df.get_query?.().filters.production_item;
                value = product && replies.products?.[next] && replies.products[next] !== product ? "" : next;
                await df.change?.();
            }};
        }}},
        async xcall(method, args, type) {
            const name = method.split(".").at(-1);
            calls.push({name, args, type});
            const value = typeof replies[name] === "function" ? replies[name](args) : replies[name];
            if (value instanceof Error) throw value;
            return value;
        },
    };
    const window = {ledPlanningUI: {pager() {}}};
    const context = vm.createContext({frappe, $, window, __: (message, values = []) => message?.replace(/\{(\d+)\}/g, (match, index) => values[index] ?? match)});
    vm.runInContext(library, context);
    vm.runInContext(source, context);
    frappe.pages["production-cost"].on_page_load(wrapper);
    await settle();
    const view = {calls, navigation, controls, text: () => nodes().map(item => item.label).filter(Boolean).join(" | "),
        route: async (...next) => { frappe.set_route(...next); await settle(); },
        button: label => nodes().find(item => item.tag === "button" && item.label === label),
        tile: label => nodes().find(item => item.attrs.class?.includes("led-kpi") && item.children[0]?.label === label)?.children[1].label,
        async click(label) { assert.ok(view.button(label), `No button ${label}: ${view.text()}`); await view.button(label).fire("click"); await settle(); }};
    return view;
}

const standard = {total: "200", uom: "Nos", lot: "10", currency: "VND", composition: {material: "180", combined: "20", labour: "0", machine: "0", overhead: "0"}, overhead: null, warnings: [],
    direct: [{item: "RM", item_name: "<b>Housing</b>", uom: "Nos", qty: "1", rate: "180", amount: "180", bom: null, price: null}],
    exploded: [], operations: [{operation: "Assembly", workstation: "Bench", item: "FG", bom: "BOM-FG", own: true, minutes: "1", rate: "1200", amount: "20"}]};
const baseline = {name: "LED-SCB-1", version: 1, bom: "BOM-FG", valid_from: "2026-12-20", approved: true, prepared_by: "a", approved_by: "b"};
const plain = {company: "Company", item: "FG", item_name: "Lamp", currency: "VND", read_at: "2026-12-20 10:00:00", baseline, baselines: [{...baseline, same_bom: true}], standard};

const order = (changes = {}) => ({order: {name: "WO-1", company: "Company", item: "FG", item_name: "Lamp", uom: "Nos", status: "In Process", qty: "10", produced: "4", process_loss: "0", bom: "BOM-FG"},
    read_at: "2026-12-20 10:00:00", currency: "VND", baseline, baselines: [{...baseline, same_bom: true}], standard, state: "Interim",
    conclusive: false, recorded: {good: "4", value: "900", unit: "225", material: "810", work: "90", other: "0", residual: "0", issued: "1800", returned: "0", separate_use: "0", work_recorded: "225"},
    process: {units: "6", materials: [{item: "RM", uom: "Nos", issued: "10", returned: "0", used: "4", qty: "6", rate: "180", value: "1080"}], material_value: "1080", work_value: "135", unassigned_work: "0", separate_use: "0", value: "1215", ledger_value: "990"},
    operations: [{name: "r1", operation: "Assembly", workstation: "Bench", minutes: "11.25", cost: "225", completed: "10", output_cost: "90", waiting_cost: "135", absorbed: "90"}],
    issues: [{code: "open_order", level: "warning", planned: "10", good: "4"}, {code: "overhead_missing", level: "missing"}, {code: "cancelled", level: "info", count: 1}],
    comparison: {standard: "800", standard_unit: "200", difference: "100", unexplained: "0", abnormal_units: "0", allocation: null,
        groups: {material: {standard: "720", recorded: "810", difference: "90"}, work: {standard: "80", recorded: "90", difference: "10"}, other: {standard: "0", recorded: "0", difference: "0"}}, levels: null,
        variances: {price: "20", shared_store: "0", usage: "70", abnormal_loss: "0", outside: "0", time: "10", rate: "0", timing: "0", not_timed: "0", other: "0"},
        kinds: {combined: {standard: "80", recorded: "90"}, labour: {standard: "0", recorded: "0"}, machine: {standard: "0", recorded: "0"}, overhead: {standard: "0", recorded: "0"}},
        materials: [{item: "RM", item_name: "Housing", uom: "Nos", used_qty: "4.4", used_value: "810", used_rate: "184.09", issue_rate: "184.09", standard_qty: "4", standard_rate: "180", standard_value: "720",
            price: "20", shared_store: "0", usage: "70", abnormal_loss: "0", outside: "0", difference: "90"}],
        operations: [{operation: "Assembly", workstation: "Bench", standard_minutes: "4", standard_rate: "1200", standard_value: "80", minutes: "4.5", rate_used: "1200", absorbed: "90", time: "10", rate: "0"}]},
    documents: [{doctype: "Stock Entry", name: "STE-1", proves: "made", date: "2026-12-20", qty: "4", value_in: "900", value_out: "810", added: "90"}], prices: {RM: {}}, makers: {}, ...changes});

test("a product shows its standard, its sources and no invented overhead", async () => {
    const view = await desk({get_standard: plain});
    assert.equal(view.calls.length, 0);
    await view.controls.item.set_value("FG");
    await settle();
    assert.deepEqual([view.calls[0].name, view.calls[0].type], ["get_standard", "GET"]);
    assert.equal(view.tile("Standard cost of one unit"), "200");
    assert.match(view.text(), /General overhead, outside the total \| Not enough data/);
    assert.match(view.text(), /Direct labour, machine depreciation \| Not enough data/);
    assert.match(view.text(), /<b>Housing<\/b>/, "Data is shown as text");
    assert.equal(view.button("Differences"), undefined, "Without an order there is nothing to compare");
});

test("an order in progress keeps the cost of unfinished units apart", async () => {
    const view = await desk({get_cost: order()}, ["production-cost", "WO-1"]);
    assert.deepEqual(view.calls.map(call => [call.name, call.args.work_order, call.type]), [["get_cost", "WO-1", "GET"]]);
    assert.equal(view.tile("Good output / planned"), "4 / 10 Nos");
    assert.equal(view.tile("Recorded value of one good unit"), "225");
    assert.equal(view.tile("Difference of one unit"), "Not conclusive yet");
    assert.match(view.text(), /Do not read this batch as cheaper or dearer than the standard yet/);
    assert.match(view.text(), /issued − used in the stock ledger \| 990 \| Recorded/);
    assert.equal(view.tile("Still in production, estimate"), "1,215");
    assert.match(view.text(), /Interim/);
    assert.match(view.text(), /What is missing or assumed \(2\)/);
    assert.match(view.text(), /Operation work, estimated from recorded time \| 90 \| 22\.5 \| Estimated/);
    assert.match(view.text(), /Storage after production \| Not enough data/);
});

test("the differences name each reason and the part that is not explained", async () => {
    const view = await desk({get_cost: order()}, ["production-cost", "WO-1"]);
    await view.click("Differences");
    assert.match(view.text(), /the recorded value is 100 above the standard\. The largest reason: Material quantity \(\+70\)/);
    for (const row of ["Material price \\| \\+20", "Material quantity \\| \\+70", "Operation time \\| \\+10", "Not explained \\| 0"]) assert.match(view.text(), new RegExp(row));
    await view.click("Data sources");
    assert.match(view.text(), /in 900, out 810, operations and other 90/);
    assert.match(view.text(), /1 cancelled documents are ignored/);
    await view.click("STE-1");
    assert.deepEqual(view.navigation.at(-1), ["Form", "Stock Entry", "STE-1"]);
});

test("a finished batch shows its difference, and one basis for the summary and the reasons", async () => {
    const done = order({conclusive: true, state: "Recorded, with gaps", makers: {RM: ["WO-7"]}});
    done.comparison.levels = {material: {standard: "700", recorded: "785", difference: "85"}, inside: {standard: "20", recorded: "25", difference: "5"}, work: {standard: "80", recorded: "90", difference: "10"}};
    const view = await desk({get_cost: done}, ["production-cost", "WO-1"]);
    assert.equal(view.tile("Difference of one unit"), "+25");
    assert.doesNotMatch(view.text(), /Do not read this batch/);
    assert.match(view.text(), /sub-assembly, made by {2}\| WO-7/);
    await view.click("Differences");
    assert.match(view.text(), /Material and sub-assemblies used \| 720 \| 810 \| \+90 \| Operation work of this order \| 80 \| 90 \| \+10 \| Total \| 800 \| 900 \| \+100/);
    assert.match(view.text(), /Purchased material of all levels \| 700 \| 785 \| \+85 \| Work inside sub-assemblies \| 20 \| 25 \| \+5 .* Total \| 800 \| 900 \| \+100/);
});

test("a sub-assembly without a proven origin shows no invented work or order", async () => {
    const open = order({makers: {RM: null}});
    open.comparison.levels = {material: {standard: "700", recorded: null, difference: null}, inside: {standard: "20", recorded: null, difference: null}, work: {standard: "80", recorded: "90", difference: "10"}};
    const view = await desk({get_cost: open}, ["production-cost", "WO-1"]);
    assert.match(view.text(), /sub-assembly, its Work Order is not known/);
    await view.click("Differences");
    assert.match(view.text(), /Work inside sub-assemblies \| 20 \| Not enough data \| Not enough data/);
});

test("missing figures are named, never shown as zero", async () => {
    const bare = order({state: "No output yet", comparison: null, recorded: {...order().recorded, good: "0", value: "0", unit: null, material: "0", work: "0"},
        operations: [{name: "r1", operation: "Assembly", workstation: "Bench", minutes: "0", cost: "0", completed: "0", output_cost: null, waiting_cost: null, absorbed: "0"}]});
    const view = await desk({get_cost: bare}, ["production-cost", "WO-1"]);
    assert.equal(view.tile("Recorded value of one good unit"), "Not enough data");
    assert.equal(view.tile("Difference of one unit"), "Not enough data");
    assert.match(view.text(), /Bench \| Not enough data \| 0 \| Not enough data \| Not enough data \| Not enough data/);
    await view.click("Differences");
    assert.match(view.text(), /nothing to compare/);
});

test("going from the order of one product to the order of another opens the second order", async () => {
    const second = order();
    second.order = {...second.order, name: "WO-2", item: "OTHER", item_name: "Second lamp"};
    const view = await desk({products: {"WO-1": "FG", "WO-2": "OTHER"}, get_cost: ({work_order}) => work_order === "WO-2" ? second : order()}, ["production-cost", "WO-1"]);
    await view.route("production-cost", "WO-2");
    assert.deepEqual([view.controls.work_order.get_value(), view.controls.item.get_value()], ["WO-2", "OTHER"]);
    assert.match(view.text(), /Second lamp/);
    await view.controls.item.set_value("");
    await settle();
    assert.equal(view.controls.work_order.get_value(), "");
    assert.match(view.text(), /Select a product/);
    assert.doesNotMatch(view.text(), /225/);
});

test("a refusal shows the message and no earlier figure", async () => {
    let refuse = false;
    const view = await desk({get_cost: () => refuse ? new Error("This production cost is not available to you.") : order()}, ["production-cost", "WO-1"]);
    assert.match(view.text(), /225/);
    refuse = true;
    await view.controls.work_order.set_value("WO-2");
    await settle();
    assert.match(view.text(), /not available to you/);
    assert.doesNotMatch(view.text(), /225|1,215/);
});

test("the page has no action that writes", () => {
    assert.doesNotMatch(source, /"POST"|frappe\.call|frappe\.db\.|prepare_baseline|approve_baseline|discard_baseline|\.save\(|submit\(/);
    assert.deepEqual([...source.matchAll(/xcall\(api \+ ([^,]+(?:,)?)/g)].length, 2);
    assert.equal([...source.matchAll(/"GET"\)/g)].length, 2);
});

test("the Work Order button appears for a submitted order and a cost viewer only", () => {
    const shown = (docstatus, ...roles) => {
        const buttons = [];
        let events;
        const frappe = {user: {has_role: role => roles.includes(role)}, set_route() {}, ui: {form: {on: (_doctype, value) => { events = value; }}}};
        vm.runInContext(form, vm.createContext({frappe, __: text => text}));
        events.refresh({doc: {docstatus, name: "WO-1"}, add_custom_button: label => buttons.push(label)});
        return buttons;
    };
    assert.deepEqual(shown(1, "LED Production Manager"), ["Production Cost"]);
    assert.deepEqual(shown(1, "LED Auditor"), ["Production Cost"]);
    assert.deepEqual(shown(0, "LED Production Manager"), []);
    for (const role of ["LED Production Planner", "LED Warehouse Officer", "LED Shop Floor Operator", "LED Purchasing Officer"]) assert.deepEqual(shown(1, role), []);
});
